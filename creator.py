"""The creator: turns one day's news into a crossword.

python creator.py --days 2026-12-08 --label a [--dry-run]

read articles -> candidates (LLM) -> filters (code) -> quality check (second LLM) -> best layout (code)
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import grid
import news
import rates
from check_puzzle import check
from llm import LLM, BudgetReached
from player import plain, tokens  # text helpers only: accents, quotes, splitting into words
from settings import ROOT, load_config

MAIN_TOPICS = ("sports", "entertainment", "current_affairs")
PUZZLES, REPORTS = ROOT / "puzzles", ROOT / "reports"

CREATOR_PROMPT = """You write clues for a small daily news crossword. A person who follows the news should \
smile when they work one out.

You get numbered articles from one day: the headline, then the opening text. Write {count} candidates \
from as many different articles as you can, at most 2 from one article.

ANSWERS
- One single word of 3 to 9 letters, A to Z only, that appears as a word in the article shown.
- Something a person who follows the news could know: a surname, place, team, title, or a key noun of \
the story. Never an obscure name mentioned in passing.
- A surname on its own is allowed. A first name is not, and neither is half of any other name or title: \
not PEAKS for a show called Twin Peaks, not SUPREME for the Supreme Court.
- In the first {from_headlines} candidates the answer is a word from a headline (found_in: headline). In the \
other {from_text} it is a word that is in the opening text but in none of the headlines (found_in: text).
- Never use the same answer twice.

CLUES
- A clue describes the answer without naming it. THE CLUE MUST NEVER CONTAIN ITS OWN ANSWER, part of it, or \
another form of it. Do not retell the headline with the answer left in.
- At most 14 words. Everything it says must be stated in the article, and it must credit the right person \
with what was said or done. Do not add a job, position, nationality or date from memory.
- Every clue must include at least one specific detail from the story, such as a named person, team, \
event, place, title or number, so that it points to one answer. Never use the answer itself as that detail.
- It must make sense to someone who has not seen the article.
- Avoid answers or clues that only make sense in one country's slang.
- Never say "today", "this year", "this article" or "the headline".
- Match the answer's grammar: a clue for a plural is plural, a clue for a surname describes the person.
- Be specific, lively and natural. Avoid flat definitions.
- Never build a clue on death, violence, abuse, illness or serious injury.

CLUE STYLES: use each for a third of the candidates. The examples are for an invented story, "Harbour \
bridge reopens after £4m repair", with the answer BRIDGE.
- direct: states the news fact plainly. "Harbour crossing that reopened after a £4m repair"
- medium: rewords the fact so the solver must work out what is meant. "After £4m of work, harbour drivers \
can get across on it again"
- oblique: comes at the answer sideways, through wordplay or another meaning of the word, and still \
points to the news. "Card game, or what harbour drivers got back for £4m"
- wrong for any style, because it names the answer: "Bridge reopens to harbour drivers"

FOR EACH CANDIDATE GIVE
- article: the article's number
- sentence: the one sentence (or headline) from that article that best supports the clue. Copy it character \
for character: no rewording, no joining of sentences, no "..."
- found_in, answer, clue, style

LESSONS FROM EARLIER PUZZLES
{lessons}

Reply as JSON."""

QUALITY_PROMPT = """You are the strict editor of a daily news crossword. You get news articles (headline and \
opening text). Under each are clues based on it, each with an id, its answer and the sentence it came from. \
Solvers see only the clue and the number of letters.

Fail a clue if any of these is true:
1. The article does not support what the clue says, including any job, role or position it gives someone.
2. It says the wrong person or group did, said or claimed something, even if the topic is right.
3. Another answer of the same length would fit the clue about as well.
4. The answer is a first name, or only half of a name or title that is not a surname (PEAKS for Twin Peaks). \
A surname on its own is fine.
5. The clue makes no sense without seeing the article, or relies on words like "today" or "this article".
6. The clue is dull, clumsy or ungrammatical, or gives the answer away.
7. The clue or its answer makes a game out of death, violence, abuse, illness or serious injury.
8. It has no specific detail that separates its answer from similar people, places or things.
9. It leaves something out and so gives a misleading picture of the story.

Otherwise pass it. Judge every id exactly once: a reason of at most 12 words, then the verdict.
Reply as JSON."""


def strict_list(name, fields):
    item = {"type": "object", "additionalProperties": False, "required": list(fields), "properties": fields}
    return {"type": "object", "additionalProperties": False, "required": [name],
            "properties": {name: {"type": "array", "items": item}}}


TEXT = {"type": "string"}
CANDIDATES_SCHEMA = strict_list("candidates", {
    "article": {"type": "integer"}, "sentence": TEXT,
    "found_in": {"type": "string", "enum": ["headline", "text"]}, "answer": TEXT, "clue": TEXT,
    "style": {"type": "string", "enum": list(rates.STYLES)}})
QUALITY_SCHEMA = strict_list("items", {"id": {"type": "integer"}, "reason": TEXT, "pass": {"type": "boolean"}})


# ---------- choosing what to read ----------

LAST_RESORT = {"reviews", "livereview", "comment", "letters", "editorials", "newsletter-tone", "callout",
               "best-ofs", "competitions"}
NEVER = {"obituaries", "recipes"}


# Stories a word game should not touch. Matched against whole headline words only, and a hyphenated
# word counts as one word, so "cyber-attack" is not "attack".
TRAGIC = set("""
die dies died dead deadly death deaths dying kill kills killed killing killings killer murder murders murdered
murderer manslaughter suicide homicide massacre genocide execution executed fatal fatally funeral obituary
assault assaults assaulted assaulting rape rapes raped raping rapist abuse abused abuser abusers abusing
violence violent stabbed stabbing shooting shootings gunman bomb bombs bombing bombings terror terrorist
torture tortured trafficking hostage hostages victim victims injured wounded amputated frostbite drowned
overdose hospitalised hospitalized cancer dementia tumour tumor disease measles harassment paedophile
""".split())


def tragic_words(headline):
    words = re.findall(r"[a-z]+(?:-[a-z]+)*", re.sub(r"'s\b", "", plain(headline).lower()))
    return sorted(TRAGIC & set(words))


def tier(article):
    """0 = news reports, 1 = features and other reporting, 2 = reviews, opinion, lists, None = never."""
    tones = set(article["tones"])
    if tones & NEVER:
        return None
    if tones & LAST_RESORT:
        return 2
    return 0 if tones & {"news", "matchreports"} else 1


def reading_order(articles, topic):
    """Best tier first. Inside a tier, take one article from each Guardian section in turn,
    longest first, so that no single section fills the list."""
    articles = [a for a in articles if not tragic_words(a["headline"])]
    order = []
    for level in (0, 1, 2):
        sections = {}
        for a in sorted(articles, key=lambda a: (-a["word_count"], a["id"])):
            if a["topic"] == topic and tier(a) == level:
                sections.setdefault(a["section"], []).append(a)
        while sections:
            for name in sorted(sections):
                order.append(sections[name].pop(0))
            sections = {name: rest for name, rest in sections.items() if rest}
    return order


def excerpt(body, words):
    """Whole opening sentences up to about this many words."""
    kept = []
    for sentence in re.split(r"(?<=[.!?”\"])\s+", body):
        if kept and len(kept) + len(sentence.split()) > words + 10:
            break
        kept += sentence.split()
        if len(kept) >= words:
            break
    return " ".join(kept[:words + 10])


# ---------- code filters ----------

def letters(text):
    return re.sub(r"[^A-Z]", "", plain(text).upper())


def squashed(text):
    return re.sub(r"[^a-z0-9]", "", plain(text).lower())


def another_form(answer, clue):
    """A clue word that looks like a relative of the answer: retires / RETIRED, Italian / ITALY."""
    a = answer.lower()
    for word in tokens(clue):
        shared = 0
        while shared < min(len(a), len(word)) and a[shared] == word[shared]:
            shared += 1
        if shared >= 4 and shared >= min(len(a), len(word)) - 2 and max(len(a), len(word)) - shared <= 4:
            return word
    return None


def filter_reason(c, article, seen):
    """Why code rejects a candidate, or None. c has answer, clue and sentence."""
    answer = c["answer"]
    if article is None:
        return "unknown article number"
    if not re.fullmatch(r"[A-Z]{3,9}", answer):
        return "answer is not one word of 3-9 letters"
    if answer in seen:
        return "duplicate answer"
    text = article["headline"] + " " + article["body"]
    if answer.lower() not in tokens(text):
        return "answer is not a word in the article"
    if len(c["sentence"].split()) < 4 or squashed(c["sentence"]) not in squashed(text):
        return "supporting sentence is not in the article"
    if answer.lower() in squashed(c["clue"]):
        return "clue contains the answer"
    if another_form(answer, c["clue"]):
        return "clue contains another form of the answer"
    return None


# ---------- clue rules added after the loop, before the evaluation ----------
# The clue and answer are checked against the full article. Severe stories are removed before reading.

SOURCE_WORDS = re.compile(r"\b(article|headline|according to|the report|this report|the story)\b")
FORMER = re.compile(r"\b(?:former\b|ex-)")
# "Premier League" and the like are not an office.
OFFICES = re.compile(r"\b(prime minister|premier(?! league)|president|mayor|minister|secretary|chancellor|governor|"
                     r"senator|king|queen)s?\b")
CRUDE = set("""
penis vagina vulva anus anal genital genitals testicle testicles scrotum breast breasts boob boobs tits nipple
nipples arse arses asshole bum bollocks cock dick porn porno sex sexy sexual erotic erotica orgasm semen sperm
condom condoms dildo fetish kinky nude nudes nudity naked fuck fucked fucking shit shitty crap piss pissed wank
wanker slut whore bitch bastard prostitute brothel stripper
""".split())
# Looked for in the headline and opening text. No "shot", "attack", "killer", "beaten", "injury" or plain
# "dead": sports reports use them every day.
SEVERE = re.compile(r"\b(died|dies|(?<!sudden )deaths?|killed|killings?|found dead|shot dead|murder(?:s|ed|er|ers)?|"
                    r"manslaughter|suicide|massacre|genocide|rap(?:e|es|ed|ist)|stabb(?:ed|ing|ings)|gunm[ae]n|"
                    r"assault(?:s|ed|ing)?|violence|abus(?:e|ed|er|ers|ing)|neglect(?:ed|ing)?|tortur(?:e|ed|ing)|"
                    r"paedophiles?|life-threatening|confinement|captivity|held (?:captive|hostage)|hostages?|"
                    r"kidnap(?:s|ped|per|pers|ping)?|abduct(?:s|ed|ion|ions)?|enslaved|(?:seriously|critically|severely) (?:injured|hurt|wounded))\b")


def offices(text):
    """Public offices a text names. PM counts only in capitals and not after a number ("8 PM")."""
    text = re.sub(r"(?<!\d)(?<!\d )\bPMs?\b", "prime minister", plain(text)).lower()
    return ["prime minister" if x == "premier" else x for x in OFFICES.findall(text)]


def severe_words(text):
    return sorted({m.group(0) for m in SEVERE.finditer(plain(text).lower())})


def said_former(clue, answer, text):
    """Does the article call the same person or thing former? If the clue opens with the word, it
    describes the answer, so the answer must be close by in the article too."""
    def after(where, match):
        return {w for w in tokens(where[match.end():])[:5] if len(w) > 2}
    in_clue = FORMER.search(clue)
    sentences = re.split(r"(?<=[.!?”\"\n])\s+", text)
    for i, sentence in enumerate(sentences):
        for found in FORMER.finditer(sentence):
            same_words = bool(after(clue, in_clue) & after(sentence, found))
            near = answer.lower() in tokens(" ".join(sentences[max(i - 1, 0):i + 2]))
            if (same_words and near) if in_clue.start() == 0 else (same_words or near):
                return True
    return False


def clue_rule(answer, clue, article):
    """(rule broken, matching words), or None."""
    text = article["headline"] + "\n" + article["body"]
    small = plain(clue).lower()
    if found := SOURCE_WORDS.findall(small):
        return "clue refers to its source", found
    if (found := FORMER.search(small)) and not said_former(small, answer, plain(text).lower()):
        return "clue says former, the article does not", [found.group(0)]
    held = offices(text)
    if found := [x for x in offices(clue) if x not in held]:
        return "clue gives an office the article does not", found
    if answer.lower() in CRUDE:
        return "crude answer", [answer]
    return None


def clean_answer(answer):
    """NESTLÉ -> NESTLE. Anything that is not a single word is left alone, so the filter rejects it."""
    answer = plain(answer).strip().upper()
    return answer.removesuffix("'S") if re.fullmatch(r"[A-Z]+('S)?", answer) else answer


def tidy_clue(clue):
    """Ordinary hyphens and spaces instead of the special ones the model likes, and no full stop."""
    return re.sub(r"\s+", " ", re.sub("[\u2010\u2011]", "-", clue)).strip().removesuffix(".")


# ---------- one puzzle ----------

class CreationFailed(RuntimeError):
    """The candidates were not good enough for a puzzle. New candidates might be."""


class Creator:
    def __init__(self, day, state, run_id, repeat=0, reports=REPORTS):
        """repeat asks the models for fresh candidates instead of the cached ones."""
        self.day, self.state, self.run_id, self.repeat, self.reports = day, state, run_id, repeat, reports
        self.cfg = load_config()["creator"]
        self.llm = LLM(self.run_id)
        self.pool = news.get_pool(day)
        self.articles = {a["id"]: a for a in self.pool["articles"]}
        self.removed = [{"topic": a["topic"], "headline": a["headline"], "words": tragic_words(a["headline"])}
                        for a in self.pool["articles"] if a["topic"] in MAIN_TOPICS and tragic_words(a["headline"])]
        self.notes = []
        self.severe = [{"topic": a["topic"], "headline": a["headline"], "words": found, "id": a["id"]}
                       for a in self.pool["articles"] if a["topic"] in MAIN_TOPICS
                       and not tragic_words(a["headline"]) and (found := severe_words(self.shown(a)))]
        unfit = {x["id"] for x in self.severe}
        fit = [a for a in self.pool["articles"] if a["id"] not in unfit]
        self.order = {t: reading_order(fit, t) for t in MAIN_TOPICS}
        self.headline_words = {w for a in self.pool["articles"] for w in tokens(a["headline"])}
        self.candidates, self.extra_call = [], None

    def shown(self, article):
        """What the creator sees of an article."""
        return f"{article['headline']}\n{excerpt(article['body'], self.cfg['excerpt_words'])}"

    def messages(self, articles):
        lessons = "\n".join(f"- {x['text']}" for x in self.state["lessons"]) or "(none yet)"
        blocks = [f"[{i}] {self.shown(a)}" for i, a in enumerate(articles, 1)]
        count = self.cfg["candidates_per_call"]
        prompt = CREATOR_PROMPT.format(count=count, from_headlines=count // 2, from_text=(count + 1) // 2,
                                       lessons=lessons)
        return [{"role": "system", "content": prompt},
                {"role": "user", "content": "\n\n".join(blocks)}]

    def ask_for_candidates(self, topic, articles):
        reply = self.llm.ask_json("creator", self.messages(articles), CANDIDATES_SCHEMA, repeat=self.repeat)
        seen = {c["answer"] for c in self.candidates if not c["dropped"]}
        new = []
        for raw in reply["data"]["candidates"]:
            article = articles[raw["article"] - 1] if 1 <= raw["article"] <= len(articles) else None
            c = {"id": len(self.candidates) + 1, **raw, "answer": clean_answer(raw["answer"]),
                 "clue": tidy_clue(raw["clue"]),
                 "topic": topic, "article": article and article["id"]}
            c["dropped"] = filter_reason(c, article, seen)
            if not c["dropped"] and (broken := clue_rule(c["answer"], c["clue"], article)):
                c["dropped"], c["matched"] = broken
            c["tag"] = "headline" if c["answer"].lower() in self.headline_words else "body"
            if article:
                c["source"] = {"title": article["headline"], "url": article["url"],
                               "published_date": article["published_date"]}
            if not c["dropped"]:
                seen.add(c["answer"])
            self.candidates.append(c)
            new.append(c)
        return [c for c in new if not c["dropped"]]

    def quality_messages(self, batch):
        blocks, shown = [], None
        for c in batch:  # sorted by article, so each article's text is sent once
            if c["article"] != shown:
                shown, a = c["article"], self.articles[c["article"]]
                blocks.append(f"ARTICLE: {self.shown(a)}")
            blocks.append(f"id {c['id']}\nclue: {c['clue']} ({len(c['answer'])} letters)\n"
                          f"answer: {c['answer']}\nsentence: {c['sentence']}")
        return [{"role": "system", "content": QUALITY_PROMPT}, {"role": "user", "content": "\n\n".join(blocks)}]

    def judge(self, batch):
        """Verdicts by id for the items the model did judge. Unknown and repeated ids are ignored."""
        reply = self.llm.ask_json("quality", self.quality_messages(batch), QUALITY_SCHEMA,
                                  repeat=self.repeat)
        verdicts, asked = {}, {c["id"] for c in batch}
        for x in reply["data"]["items"]:
            if x["id"] in asked:
                verdicts.setdefault(x["id"], x)
        return verdicts

    def quality_check(self, candidates):
        candidates = sorted(candidates, key=lambda c: (c["article"], c["id"]))
        size = self.cfg["quality_batch"]
        for start in range(0, len(candidates), size):
            batch = candidates[start:start + size]
            verdicts = {}
            for _ in range(2):  # the second time only for items the first reply left out
                missing = [c for c in batch if c["id"] not in verdicts]
                if missing:
                    try:
                        verdicts.update(self.judge(missing))
                    except BudgetReached as err:
                        self.notes.append(str(err))
            for c in batch:
                verdict = verdicts.get(c["id"])
                c["quality_reason"] = verdict["reason"] if verdict else "not judged"
                if not verdict:
                    c["dropped"] = "quality check left it unjudged"
                elif not verdict["pass"]:
                    c["dropped"] = "quality check"

    def survivors(self):
        return [c for c in self.candidates if not c["dropped"]]

    def gather(self):
        n, extra = self.cfg["articles_per_topic"], self.cfg["extra_call_articles"]
        fresh = [c for t in MAIN_TOPICS for c in self.ask_for_candidates(t, self.order[t][:n])]
        self.quality_check(fresh)
        if len(self.survivors()) < self.cfg["min_candidates"]:
            left = Counter(c["topic"] for c in self.survivors())
            weakest = min(MAIN_TOPICS, key=lambda t: left[t])
            unread = self.order[weakest][n:n + extra]
            # A small topic may have too few unread articles, so top up with the best ones already read.
            articles = unread + self.order[weakest][:extra - len(unread)]
            self.extra_call = weakest
            self.quality_check(self.ask_for_candidates(weakest, articles))
        if len(self.survivors()) < self.cfg["min_after_extra"]:
            raise CreationFailed(f"{self.day}: only {len(self.survivors())} candidates survived after the extra "
                                 f"call; {self.cfg['min_after_extra']} are needed")

    def create(self, puzzle_id=None):
        """Returns (puzzle without plays, details). Details hold what the player must never see."""
        try:
            self.gather()
            result = choose_layout(self.survivors(), self.state["table"], self.day, self.cfg["layout_attempts"])
        except Exception as err:
            self.save_report(None, None, str(err))
            raise
        puzzle, words = build_puzzle(puzzle_id or self.run_id, self.day, result.layout, self.survivors())
        errors = check(with_dummy_plays(puzzle))
        self.save_report(puzzle, result, "; ".join(errors) or None)
        if errors:
            raise RuntimeError(f"{self.day}: the checker rejected the puzzle: {errors}")
        return puzzle, {"run_id": self.run_id, "state_version": self.state["version"], "words": words,
                        "crossings": result.layout.crossings, "layouts_scored": result.distinct,
                        "made": len(self.candidates), "left": len(self.survivors()),
                        "drops": dict(Counter(c["dropped"] for c in self.candidates if c["dropped"]))}

    def save_report(self, puzzle, result, error):
        """Everything behind the puzzle. Holds article sentences, so reports/ is not committed."""
        chosen = {w["answer"]: w["id"] for w in puzzle["words"]} if puzzle else {}
        words = [c for c in self.survivors() if c["answer"] in chosen]
        report = {
            "run_id": self.run_id, "news_date": self.day, "state_version": self.state["version"],
            "pool_hash": self.pool["hash"], "error": error, "extra_call": self.extra_call,
            "notes": self.notes, "removed_as_tragic": self.removed, "removed_as_severe": self.severe,
            "drops": Counter(c["dropped"] for c in self.candidates if c["dropped"]),
            "tokens": {m: self.llm.tokens_used(m) for m in self.llm.cfg["puzzle_token_budget"]},
            "layouts": result and {"attempts": result.attempts, "valid": result.valid,
                                   "distinct": result.distinct, "timed_out": result.timed_out,
                                   "crossings": result.layout.crossings, "score": result.score},
            "chance_of_target": words and rates.persona_chances(self.state["table"], words),
            "candidates": [{**c, "in_puzzle": chosen.get(c["answer"]) if not c["dropped"] else None}
                           for c in self.candidates]}
        self.reports.mkdir(parents=True, exist_ok=True)
        (self.reports / f"{self.run_id}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False),
                                                     encoding="utf-8")


# ---------- choosing the layout ----------

def allowed(words):
    """Fixed quality rules, the same for every creator version."""
    topics = Counter(w["topic"] for w in words)
    if any(topics[t] < 1 for t in MAIN_TOPICS) or max(topics.values()) > 4:
        return False
    if max(Counter(w["article"] for w in words).values()) > 2:
        return False
    clues = [squashed(w["clue"]) for w in words]
    return not any(w["answer"].lower() in clue for w in words for clue in clues)


def choose_layout(candidates, table, day, attempts):
    """Best layout by the learned score. Ties go to the more even topic mix, then to more crossings."""
    by_answer = {c["answer"]: c for c in candidates}

    def score(layout):
        words = [by_answer[w["answer"]] for w in layout.words]
        if not allowed(words):
            return None
        topics = Counter(w["topic"] for w in words)
        return (round(rates.target_score(table, words), 9), -sum(n * n for n in topics.values()), layout.crossings)
    return grid.find_best(list(by_answer), score=score, seed=int(day.replace("-", "")), attempts=attempts,
                          time_limit=120)


def build_puzzle(puzzle_id, day, layout, candidates):
    """The puzzle in the assignment's format, plus each word's tag and style kept separately."""
    by_answer = {c["answer"]: c for c in candidates}
    chosen = [(w, by_answer[w["answer"]]) for w in layout.words]
    puzzle = {"puzzle_id": puzzle_id, "news_date": day, "grid": list(layout.grid),
              "words": [{**w, "clue": c["clue"], "topic": c["topic"], "source": c["source"]} for w, c in chosen],
              "plays": []}
    return puzzle, {w["id"]: {k: c[k] for k in ("answer", "clue", "topic", "tag", "style")} for w, c in chosen}


def with_dummy_plays(puzzle):
    """A copy with empty DUMMY plays, only so the checker can run before anyone has played."""
    return {**puzzle, "plays": [{"persona": p, "attempts": [], "gave_up": False, "words_solved": 0}
                                for p in rates.PERSONA_TOPICS]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", required=True)
    parser.add_argument("--label", required=True, help="names this run, for example dev-a")
    parser.add_argument("--state", help="a creator state file; without it, v0")
    parser.add_argument("--dry-run", action="store_true", help="show prompt sizes without calling any model")
    args = parser.parse_args()
    for d in args.days.split(","):
        state = json.loads(Path(args.state).read_text(encoding="utf-8")) if args.state else rates.new_state()
        creator = Creator(d, state, f"creator-{args.label}-{d}-v{state['version']}")
        if args.dry_run:
            print(f"\n{d}: {len(creator.removed)} headlines removed as tragic")
            for x in creator.removed:
                print(f"  [{x['topic']}] {x['headline']}  <- {', '.join(x['words'])}")
            print(f"{d}: {len(creator.severe)} more removed for severe words in the opening text")
            for x in creator.severe:
                print(f"  [{x['topic']}] {x['headline']}  <- {', '.join(x['words'])}")
            for t in MAIN_TOPICS:
                chosen = creator.order[t][:creator.cfg["articles_per_topic"]]
                size = len(json.dumps(creator.messages(chosen), ensure_ascii=False)) + len(json.dumps(CANDIDATES_SCHEMA))
                print(f"{d} {t}: {len(chosen)} articles, tiers {dict(Counter(tier(a) for a in chosen))}, "
                      f"worst case {size // 4 + creator.llm.cfg['roles']['creator']['max_completion_tokens']} tokens")
                print("   sections: " + ", ".join(f"{s} {n}" for s, n in Counter(a["section"] for a in chosen).items()))
            continue
        puzzle, _ = creator.create()
        PUZZLES.mkdir(exist_ok=True)
        (PUZZLES / f"{creator.run_id}.json").write_text(json.dumps(puzzle, indent=1, ensure_ascii=False) + "\n",
                                                        encoding="utf-8")
        print(f"{d}: saved puzzles/{creator.run_id}.json")
