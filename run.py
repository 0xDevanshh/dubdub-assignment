"""The commands. Each one resumes if it was stopped: run the same command again.

python run.py loop --days d1,d2,d3,d4,d5    start from v0 and run 5 rounds
python run.py evaluate --days d1,d2,d3      v0 against table only against the full learned state
python run.py evaluate --days ... --only-v0 only create the v0 puzzles, which can be done before the loop
python run.py final --days d1,d2,d3         the learned state, frozen; every puzzle is played once
python run.py practice --days d1,d2         the loop on development days, kept apart from real results
python run.py limits                        what is left of the free daily limits

loop, practice and evaluate take --fresh, which moves an earlier run aside and starts again.
"""
import argparse
import contextlib
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

import learn
import llm
import news
import rates
import report
from check_puzzle import check
from creator import CreationFailed, Creator, build_puzzle, choose_layout
from grid import NoLayoutFound
from player import PERSONAS, Player, Reading, play
from settings import ROOT, load_config

FROZEN_PLAYER_HASH = "b884149c2239433c816af70b94a940902b6c2b0d201a2993db5c32d95f04de2e"
DEVELOPMENT_DAYS = {"2026-12-08", "2026-12-09"}
CREATION_TRIES = 3
REPEATS = 3                       # plays of each evaluation puzzle
PRACTICE_CAP = 50000              # most creator-model tokens a practice run may use
CREATORS = ("v0", "table_only", "full")


class Stop(RuntimeError):
    """The run cannot go on, and running it again unchanged will not help."""


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")
    partial.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    partial.replace(path)  # atomic, so a crash never leaves half a file


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


# ---------- before starting ----------

def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def code_version():
    """(commit, fingerprint of the code and settings). Refuses uncommitted code."""
    if changed := git("status", "--porcelain", "--", "*.py", "config.toml"):
        raise Stop(f"commit these files first, so the log can name the exact code:\n{changed}")
    files = sorted([*ROOT.glob("*.py"), ROOT / "config.toml"])
    return git("rev-parse", "HEAD"), fingerprint([[f.name, f.read_text(encoding="utf-8")] for f in files])


def frozen_player():
    try:
        player = Player()
    except Exception as err:
        raise Stop(f"the local model is not ready; start it with: ollama serve ({err})") from err
    if player.hash != FROZEN_PLAYER_HASH:
        raise Stop(f"the player has changed: hash {player.hash}, expected {FROZEN_PLAYER_HASH}")
    return player


# ---------- one run and its files ----------

FILES = {"loop": "improvement_log", "practice": "improvement_log", "evaluate": "evaluation", "final": "final"}


class Run:
    """One command's work. self.log is both the log and what a stopped run resumes from."""

    def __init__(self, kind, days, root=None, fresh=False):
        root = root or ROOT
        self.kind, self.root = kind, root
        sub = "practice" if kind == "practice" else "."
        self.logs, self.states = root / "logs" / sub, root / "state" / sub
        self.puzzles = root / "final" if kind == "final" else root / "puzzles" / kind
        self.path = self.logs / f"{FILES[kind]}.json"
        self.check_days(days)
        commit, code = code_version()
        self.player = frozen_player()
        if fresh and self.path.exists():
            self.move_aside()
        if self.path.exists():
            self.log = load(self.path)
            same = {"days": days, "code": code, "player_hash": self.player.hash}
            if wrong := [k for k, v in same.items() if self.log[k] != v]:
                raise Stop(f"{self.path} holds a run with different {' and '.join(wrong)}. "
                           + ("Use --fresh to move it aside and start again." if kind != "final" else
                              "The final run is meant to happen once, so there is no option to repeat it."))
            if self.log["finished"]:
                raise Stop(f"this run is already finished: {self.path}")
        else:
            self.log = {"kind": kind, "run": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S"), "days": days,
                        "commit": commit, "code": code, "player_hash": self.player.hash,
                        "model_digest": self.player.digest, "finished": None, "sessions": [], "items": {}}
        self.log["sessions"].append({"started": now(), "ended": None, "how": "stopped without a message"})
        self.transcripts = root / "transcripts" / kind / self.log["run"]
        self.reports = root / "reports" / kind / self.log["run"]
        self.save()

    def check_days(self, days):
        if len(set(days)) != len(days):
            raise Stop("every day must be different")
        expected = {"loop": 5, "final": 3}.get(self.kind)
        if expected and len(days) != expected:
            raise Stop(f"{self.kind} needs exactly {expected} days")
        for day in days:
            news.require_finished_day(day)
        if self.kind == "practice":
            if not set(days) <= DEVELOPMENT_DAYS:
                raise Stop("practice may only use development days")
            return
        used = {"development": DEVELOPMENT_DAYS}
        for kind in ("loop", "evaluate", "final"):
            path = self.root / "logs" / f"{FILES[kind]}.json"
            if kind != self.kind and path.exists():
                used[kind] = set(load(path)["days"])
        for kind, taken in used.items():
            if both := sorted(set(days) & taken):
                raise Stop(f"{', '.join(both)} already used for {kind}; days may not be mixed")

    def move_aside(self):
        """Keep the earlier run's files, in a folder named after it."""
        name = f"earlier-{load(self.path)['run']}"
        folders = {self.logs: f"{FILES[self.kind]}.*", self.puzzles: "*.json"}
        if self.kind in ("loop", "practice"):
            folders[self.states] = "creator_v*.json"
        for folder, pattern in folders.items():
            for f in [f for f in folder.glob(pattern) if f.is_file()]:
                (folder / name).mkdir(exist_ok=True)
                f.rename(folder / name / f.name)

    def save(self):
        save(self.path, self.log)
        self.path.with_suffix(".md").write_text(report.render(self.log), encoding="utf-8")

    def end(self, how):
        self.log["sessions"][-1].update(ended=now(), how=how)
        self.save()

    @contextlib.contextmanager
    def timed(self, item, name):
        """Adds up working time over stops and resumes."""
        start = time.time()
        try:
            yield
        finally:
            item["seconds"][name] = round(item["seconds"].get(name, 0) + time.time() - start, 1)
            self.save()

    def item(self, name, day, **more):
        """The record of one puzzle, made on first use."""
        return self.log["items"].setdefault(name, {
            "news_date": day, **more, "failed_tries": [], "puzzle": None, "words": None, "predicted": None,
            "games": {}, "seconds": {}, "tokens": {}})

    # ---------- steps, each skipped if it is already done ----------

    def creator_tokens(self):
        """Creator-model tokens of every practice run so far, because they share one limit."""
        model = load_config()["llm"]["roles"]["creator"]["model"]
        return sum(x["tokens_in"] + x["tokens_out"] for x in llm.LLM("count").log
                   if x["model"] == model and x["run_id"].startswith("practice-"))

    def create(self, name, state):
        """Make one puzzle. New candidates only after a failure, never because of how it played."""
        item = self.log["items"][name]
        if item["puzzle"]:
            return item
        budget = load_config()["llm"]["puzzle_token_budget"]["openai/gpt-oss-120b"]
        for _ in range(CREATION_TRIES):
            fresh = sum(x["new_candidates"] for x in item["failed_tries"])
            run_id = f"{self.kind}-{self.log['run']}-{name}-try{fresh + 1}"
            done = llm.LLM(run_id).tokens_used(load_config()["llm"]["roles"]["creator"]["model"])
            if self.kind == "practice" and self.creator_tokens() - done + budget > PRACTICE_CAP:
                raise Stop(f"another try could pass the practice limit of {PRACTICE_CAP} tokens")
            print(f"[{name}] {item['news_date']}: creating a puzzle with creator v{state['version']}"
                  f" (try {len(item['failed_tries']) + 1})", flush=True)
            try:
                with self.timed(item, "create"):
                    puzzle, details = Creator(item["news_date"], state, run_id, fresh, self.reports).create(name)
            except llm.Paused:
                raise
            except Exception as err:
                # Weak candidates need new ones. After a technical error the finished calls are reused.
                new = isinstance(err, (CreationFailed, llm.BudgetReached, NoLayoutFound))
                item["failed_tries"].append({"at": now(), "error": f"{type(err).__name__}: {err}",
                                             "new_candidates": new})
                self.save()
                print(f"[{name}] try failed: {err}", flush=True)
                continue
            self.keep(name, puzzle, details, state)
            return item
        raise Stop(f"{name}: no puzzle after {CREATION_TRIES} tries; the reasons are in {self.path}")

    def keep(self, name, puzzle, details, state):
        """Save a new puzzle and what the creator expects, before anyone plays it."""
        item = self.log["items"][name]
        save(self.puzzles / f"{name}.json", puzzle)
        item.update(words=details.pop("words"), creation=details, state_version=state["version"],
                    puzzle=f"{name}.json")
        item["predicted"] = {"at": now(), "personas": rates.predictions(state["table"], list(item["words"].values()))}
        self.count_tokens(item)

    def count_tokens(self, item):
        if run_id := item.get("creation", {}).get("run_id"):
            log = llm.LLM(run_id)
            item["tokens"] = {m: log.tokens_used(m) for m in load_config()["llm"]["puzzle_token_budget"]}
        self.save()

    def play(self, name, repeat=0):
        """All three personas play. A finished game is never played again."""
        item, puzzle = self.log["items"][name], load(self.puzzles / f"{name}.json")
        articles = news.get_pool(puzzle["news_date"])["articles"]
        for persona in PERSONAS:
            key = f"{persona}|{repeat}"
            if key in item["games"]:
                continue
            print(f"[{name}] {persona} is playing (game {repeat + 1})", flush=True)
            with self.timed(item, "play"):
                result, transcript = play(persona, puzzle["words"], puzzle["news_date"],
                                          Reading(persona, articles, self.player.cfg), self.player.ask, repeat)
                save(self.transcripts / f"{name}-{persona}-r{repeat}.json",
                     {**transcript, "player_hash": self.player.hash})
                item["games"][key] = {
                    "at": now(), "persona": persona, "words_solved": result["words_solved"],
                    "gave_up": result["gave_up"],
                    "attempts": [{"word": t["word"], "guess": t["guess"], "correct": t["correct"],
                                  "rejected": t.get("rejected_guess")} for t in transcript["turns"]]}

    def finish_puzzle(self, name):
        """Put the first game of each persona in the puzzle file and run the assignment's checker."""
        path = self.puzzles / f"{name}.json"
        puzzle, games = load(path), self.log["items"][name]["games"]
        puzzle["plays"] = [{"persona": p, "attempts": [{"word": a["word"], "guess": a["guess"]}
                                                       for a in games[f"{p}|0"]["attempts"]],
                            "gave_up": games[f"{p}|0"]["gave_up"], "words_solved": games[f"{p}|0"]["words_solved"]}
                           for p in PERSONAS]
        if errors := check(puzzle):
            raise Stop(f"{name}: check_puzzle.py rejected the puzzle: {errors}")
        save(path, puzzle)
        self.log["items"][name]["checker"] = "PASS"
        self.save()

    def state_file(self, version):
        return self.states / f"creator_v{version}.json"


# ---------- the commands ----------

def loop(run):
    """Round N reads version N-1 and writes version N."""
    if not run.log["items"]:
        save(run.state_file(0), rates.new_state())
    if load(run.state_file(0)) != rates.new_state():
        raise Stop(f"{run.state_file(0)} is not the empty starting state")
    for n, day in enumerate(run.log["days"], 1):
        name = f"round-{n}"
        item = run.item(name, day, round=n)
        if item.get("learned"):
            continue
        state = load(run.state_file(n - 1))
        run.create(name, state)
        run.play(name)
        run.finish_puzzle(name)
        print(f"[{name}] learning", flush=True)
        with run.timed(item, "learn"):
            new, changes = learn.learn(state, item["words"], list(item["games"].values()),
                                       news.get_pool(day)["articles"], n, item["creation"]["run_id"])
        run.count_tokens(item)
        save(run.state_file(n), new)
        item["learned"] = {"state_before": n - 1, "state_after": n, "state_hash": fingerprint(new), **changes,
                           "lessons": new["lessons"]}
        run.save()


def learned_state(root):
    """The last state of the finished real loop. Nothing else is ever used."""
    path = root / "logs" / "improvement_log.json"
    if not path.exists() or not load(path)["finished"]:
        raise Stop("the real loop has not finished, so there is no learned state yet")
    learned = load(path)["items"][f"round-{len(load(path)['days'])}"]["learned"]
    state = load(root / "state" / f"creator_v{learned['state_after']}.json")
    if fingerprint(state) != learned["state_hash"]:
        raise Stop("the learned state file was changed after the loop")
    return state


def evaluate(run, only_v0=False):
    """Three creators, the same days, the same player. Returns False if there is more to do."""
    v0 = rates.new_state()
    for day in run.log["days"]:
        run.item(f"v0-{day}", day, creator="v0")
        run.create(f"v0-{day}", v0)
    if only_v0:
        return False
    full = learned_state(run.root)
    if run.log.setdefault("learned_state", fingerprint(full)) != fingerprint(full):
        raise Stop("the learned state is not the one this evaluation started with")
    table_only = {**full, "lessons": []}
    for day in run.log["days"]:
        name = f"table_only-{day}"
        if not run.item(name, day, creator="table_only")["puzzle"]:
            # The same candidates as v0, so no new model calls. Only the choice of layout differs.
            source = run.log["items"][f"v0-{day}"]["creation"]["run_id"]
            candidates = [c for c in load(run.reports / f"{source}.json")["candidates"] if not c["dropped"]]
            found = choose_layout(candidates, full["table"], day, load_config()["creator"]["layout_attempts"])
            puzzle, words = build_puzzle(name, day, found.layout, candidates)
            run.keep(name, puzzle, {"candidates_from": source, "words": words,
                                    "crossings": found.layout.crossings}, table_only)
        run.item(f"full-{day}", day, creator="full")
        run.create(f"full-{day}", full)
    for repeat in range(REPEATS):
        for day in run.log["days"]:
            for creator in CREATORS:
                run.play(f"{creator}-{day}", repeat)
                if repeat == 0:
                    run.finish_puzzle(f"{creator}-{day}")


def final(run):
    state = learned_state(run.root)
    if run.log.setdefault("learned_state", fingerprint(state)) != fingerprint(state):
        raise Stop("the learned state is not the one this run started with")
    for n, day in enumerate(run.log["days"], 1):
        run.item(f"final-{n}", day)
        run.create(f"final-{n}", state)
        run.play(f"final-{n}")
        run.finish_puzzle(f"final-{n}")


def show_limits():
    limits = load_config()["llm"]["providers"]["groq"]["limits"]
    for model in load_config()["llm"]["puzzle_token_budget"]:
        rows = [x for x in llm.LLM("count").log if x["model"] == model and x["at"] > time.time() - 86400]
        used = sum(x["tokens_in"] + x["tokens_out"] for x in rows)
        print(f"{model}: {limits['tokens_per_day'] - used} of {limits['tokens_per_day']} tokens and "
              f"{limits['requests_per_day'] - len(rows)} of {limits['requests_per_day']} requests left "
              "(last 24 hours)")


def execute(kind, days, root=None, fresh=False, only_v0=False):
    """Returns the exit code: 0 done, 1 failed, 3 paused by a limit, 130 stopped by a person."""
    try:
        run = Run(kind, days, root, fresh)
    except (Stop, ValueError) as err:
        print(f"Not started: {err}", file=sys.stderr)
        return 1
    again = "Run the same command again to go on from here."
    try:
        if kind == "evaluate":
            done = evaluate(run, only_v0) is not False
        else:
            done = (final if kind == "final" else loop)(run) is None
        if done:
            run.log["finished"] = now()
        run.end("finished" if done else "v0 puzzles created")
        print(f"Done. The log is in {run.path.with_suffix('.md')}")
        return 0
    except KeyboardInterrupt:
        run.end("stopped by a person")
        print(f"Stopped. {again}", file=sys.stderr)
        return 130
    except llm.Paused as err:
        run.end(f"paused: {err}")
        print(f"Paused: {err}", file=sys.stderr)
        return 3
    except Exception as err:
        run.end(f"failed: {type(err).__name__}: {err}")
        print(f"FAILED: {type(err).__name__}: {err}\nFinished work is saved. {again}", file=sys.stderr)
        return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=[*FILES, "limits"])
    parser.add_argument("--days", help="dates like 2026-12-14, separated by commas")
    parser.add_argument("--fresh", action="store_true", help="move an earlier run aside and start again")
    parser.add_argument("--only-v0", action="store_true", help="evaluate: only create the v0 puzzles")
    args = parser.parse_args()
    if args.command == "limits":
        return show_limits()
    if not args.days:
        parser.error("--days is needed")
    if args.fresh and args.command == "final":
        parser.error("the final run happens once; it has no --fresh")
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    if shutil.which("caffeinate"):  # macOS: no idle sleep until this process ends
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    return execute(args.command, args.days.split(","), fresh=args.fresh, only_v0=args.only_v0)


if __name__ == "__main__":
    sys.exit(main())
