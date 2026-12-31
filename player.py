"""The player: solves a puzzle as three personas. It never changes and never sees the answers.

One turn: code looks up what the persona "recalls" for every open clue, the model picks one
word and guesses, and separate code judges the guess. The part that builds the prompt is only
ever given clues, lengths and visible letters.
"""
import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

import ollama
from settings import ROOT, load_config

TRANSCRIPTS = ROOT / "transcripts"

PERSONAS = {
    "sports_fan": {"topic": "sports", "limit": 3, "reads": "sports"},
    "entertainment_fan": {"topic": "entertainment", "limit": 4, "reads": "entertainment"},
    "current_affairs_fan": {"topic": "current_affairs", "limit": 6, "reads": "current affairs"},
}

SYSTEM = """You are solving a small crossword about one day's news. That day you read every {reads} \
article in full, and only the headlines of everything else.

Each open clue is shown with its length and its pattern: known letters, and _ for an unknown \
letter. Under it is what you remember from your reading that might relate to it. Memories can be \
irrelevant.

Choose the ONE open clue you are most confident about and answer it. Use only what you remember, \
the visible letters and ordinary vocabulary. The answer is a single word that fits the length and \
the pattern. You get one try per clue. If you do not know any of them, choose one and leave the \
guess empty.

Reply as JSON: {{"word": the clue's id, "guess": your answer in capital letters, or ""}}"""

DOES_NOT_FIT = 'That does not fit: {id} needs {length} letters matching {pattern}. ' \
               'Answer {id} once more, or leave the guess empty.'


# ---------- reading and recall ----------

STOPWORDS = set("a an and are as at be been but by for from had has have he her his in into is it its of on "
                "or our out she so than that the their them they this to was we were what when which who "
                "whose will with you your".split())


def plain(text):
    """Accents off, curly quotes straight: Nestlé -> Nestle."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'"))
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def tokens(text):
    return re.findall(r"[a-z0-9]+", re.sub(r"'s\b", "", plain(text).lower()))


def search_terms(text):
    """Words worth searching for, with a plural s removed so 'banks' finds 'bank'."""
    return [t[:-1] if len(t) > 3 and t.endswith("s") and not t.endswith("ss") else t
            for t in tokens(text) if t not in STOPWORDS]


class Index:
    """BM25 keyword search over a list of texts."""

    def __init__(self, texts, k1=1.2, b=0.75):
        self.k1, self.b = k1, b
        self.counts = [Counter(search_terms(t)) for t in texts]
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / max(len(texts), 1) or 1
        found_in = Counter(term for c in self.counts for term in c)
        n = len(texts)
        self.idf = {t: math.log(1 + (n - df + 0.5) / (df + 0.5)) for t, df in found_in.items()}

    def top(self, query, k):
        """Positions of the k best texts, best first. Texts sharing no word are left out."""
        terms = set(search_terms(query))
        scored = []
        for i, c in enumerate(self.counts):
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
            score = sum(self.idf[t] * c[t] * (self.k1 + 1) / (c[t] + norm) for t in terms if t in c)
            if score > 0:
                scored.append((-score, i))
        return [i for _, i in sorted(scored)[:k]]


def split_passages(body, max_words):
    """Whole sentences grouped into passages of at most max_words (a long sentence is cut)."""
    passages, current = [], []
    for sentence in re.split(r"(?<=[.!?”\"])\s+", body):
        words = sentence.split()
        while words:
            room = max_words - len(current)
            if len(words) > room and current:
                passages.append(" ".join(current))
                current = []
                continue
            current += words[:room]
            words = words[room:]
    if current:
        passages.append(" ".join(current))
    return passages


class Reading:
    """Everything a persona may read: every headline, plus full text in its own topic only."""

    def __init__(self, persona, articles, cfg):
        self.cfg = cfg
        self.headlines = [a["headline"] for a in articles]
        self.passages = [f"{a['headline']}: {part}" for a in articles
                         if a["topic"] == PERSONAS[persona]["topic"]
                         for part in split_passages(a["body"], cfg["passage_words"])]
        self._headline_index = Index(self.headlines)
        self._passage_index = Index(self.passages)

    def recall(self, clue):
        """What comes to mind for a clue. Uses the clue text only."""
        return {"headlines": [self.headlines[i] for i in
                              self._headline_index.top(clue, self.cfg["headlines_per_clue"])],
                "passages": [self.passages[i] for i in
                             self._passage_index.top(clue, self.cfg["passages_per_clue"])]}


NOTHING = {"headlines": [], "passages": []}


# ---------- the prompt (never receives answers) ----------

def build_messages(persona, open_clues, recalled):
    """open_clues: id, direction, length, pattern, clue. recalled: clue id -> Reading.recall()."""
    lines = ["OPEN CLUES"]
    for c in open_clues:
        lines.append(f"\n{c['id']} ({c['direction']}, {c['length']} letters, {c['pattern']}): {c['clue']}")
        memory = recalled[c["id"]]
        if not memory["headlines"] and not memory["passages"]:
            lines.append("  You remember nothing about this.")
        lines += [f"  Headline: {h}" for h in memory["headlines"]]
        lines += [f"  Article: {p}" for p in memory["passages"]]
    return [{"role": "system", "content": SYSTEM.format(reads=PERSONAS[persona]["reads"])},
            {"role": "user", "content": "\n".join(lines)}]


def reply_schema(ids):
    return {"type": "object", "additionalProperties": False, "required": ["word", "guess"],
            "properties": {"word": {"type": "string", "enum": ids}, "guess": {"type": "string"}}}


# ---------- the game (code only) ----------

def tidy(guess):
    return re.sub(r"[^A-Z]", "", plain(guess).upper())


def fits(guess, pattern):
    return len(guess) == len(pattern) and all(p in ("_", g) for g, p in zip(guess, pattern))


def judge(answers, word_id, guess):
    return guess == answers[word_id]


class Board:
    """Holds the answers and the score. Only open_clues() is ever shown to the model."""

    def __init__(self, words, limit):
        self.limit = limit
        self.answers = {w["id"]: w["answer"] for w in words}
        self.clues = {w["id"]: {"id": w["id"], "direction": w["direction"], "clue": w["clue"]} for w in words}
        self.cells = {}
        for w in words:
            dr, dc = (0, 1) if w["direction"] == "across" else (1, 0)
            self.cells[w["id"]] = [(w["row"] + dr * i, w["col"] + dc * i) for i in range(len(w["answer"]))]
        self.letters, self.attempts = {}, []
        self.solved, self.streak = 0, 0

    def pattern(self, word_id):
        return "".join(self.letters.get(cell, "_") for cell in self.cells[word_id])

    def open_clues(self):
        tried = {a["word"] for a in self.attempts}
        return [{**c, "length": len(self.cells[i]), "pattern": self.pattern(i)}
                for i, c in self.clues.items() if i not in tried]

    def attempt(self, word_id, guess):
        """The one scored try at a word. Returns True if it was right."""
        correct = judge(self.answers, word_id, guess)
        self.attempts.append({"word": word_id, "guess": guess})
        if correct:
            self.letters.update(zip(self.cells[word_id], guess))
            self.solved, self.streak = self.solved + 1, 0
        else:
            self.streak += 1
        return correct

    @property
    def gave_up(self):
        return self.streak >= self.limit

    @property
    def over(self):
        return self.gave_up or len(self.attempts) == len(self.answers)


def call_seed(news_date, persona, step, repeat, retry):
    """Fixed by the game position only, so creator versions cannot affect the player's luck."""
    text = f"{news_date}|{persona}|{step}|{repeat}|{retry}"
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16) % 2**31


def take_turn(persona, open_clues, recalled, ask, seed_for):
    """The model picks a word and guesses. If the guess cannot fit, it may correct it once."""
    messages = build_messages(persona, open_clues, recalled)
    first = ask(messages, reply_schema([c["id"] for c in open_clues]), seed_for(0))
    word_id, guess = first["data"]["word"], tidy(first["data"]["guess"])
    chosen = next(c for c in open_clues if c["id"] == word_id)
    turn = {"messages": messages, "reply": first, "word": word_id, "guess": guess}
    if guess and not fits(guess, chosen["pattern"]):
        messages = messages + [{"role": "assistant", "content": json.dumps(first["data"])},
                               {"role": "user", "content": DOES_NOT_FIT.format(**chosen)}]
        second = ask(messages, reply_schema([word_id]), seed_for(1))
        turn.update(rejected_guess=guess, second_messages=messages, second_reply=second,
                    guess=tidy(second["data"]["guess"]))
    return turn


def play(persona, words, news_date, reading, ask, repeat=0):
    """One game. Returns (play in the assignment's format, full transcript)."""
    board, turns = Board(words, PERSONAS[persona]["limit"]), []
    memory = {i: reading.recall(c["clue"]) for i, c in board.clues.items()}
    while not board.over:
        step = len(board.attempts) + 1
        turn = take_turn(persona, board.open_clues(), memory, ask,
                         lambda retry: call_seed(news_date, persona, step, repeat, retry))
        turn["correct"] = board.attempt(turn["word"], turn["guess"])
        turns.append(turn)
    result = {"persona": persona, "attempts": board.attempts, "gave_up": board.gave_up,
              "words_solved": board.solved}
    return result, {"play": result, "repeat": repeat, "turns": turns}


# ---------- wiring ----------

def player_hash(cfg, model_digest, source=None):
    """Changes if the model file, any setting, the prompt or the player's code changes."""
    if source is None:
        source = "".join((Path(__file__).parent / f).read_text(encoding="utf-8") for f in ("player.py", "ollama.py"))
    text = json.dumps([cfg, model_digest, source], sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Player:
    def __init__(self):
        self.cfg = load_config()["player"]
        self.digest = ollama.digest(self.cfg)
        self.hash = player_hash(self.cfg, self.digest)

    def ask(self, messages, schema, seed):
        return ollama.chat_json(self.cfg, self.digest, messages, schema, seed)

    def play_puzzle(self, puzzle, articles, repeat=0):
        """All three personas play the same puzzle. Transcripts are saved; plays are returned."""
        plays = []
        for persona in PERSONAS:
            result, transcript = play(persona, puzzle["words"], puzzle["news_date"],
                                      Reading(persona, articles, self.cfg), self.ask, repeat)
            TRANSCRIPTS.mkdir(exist_ok=True)
            path = TRANSCRIPTS / f"{puzzle['puzzle_id']}-{persona}-r{repeat}.json"
            path.write_text(json.dumps({**transcript, "player_hash": self.hash}, indent=1, ensure_ascii=False),
                            encoding="utf-8")
            plays.append(result)
        return plays
