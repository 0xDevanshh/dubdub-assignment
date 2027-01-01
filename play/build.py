"""Puts puzzles into one self-contained page, play.html.

python play/build.py            the three final puzzles, final/final-1.json to final-3.json
python play/build.py --sample   the assignment's sample puzzle, labelled as a sample

This lives in its own folder because every .py file in the project root is part of the frozen code.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from check_puzzle import check

FINAL = [ROOT / "final" / f"final-{n}.json" for n in (1, 2, 3)]


def build(paths, sample):
    puzzles = []
    for path in paths:
        if not path.exists():
            raise SystemExit(f"{path} does not exist yet")
        puzzle = json.loads(path.read_text(encoding="utf-8"))
        if errors := check(puzzle):
            raise SystemExit(f"{path} fails check_puzzle.py: {errors}")
        puzzles.append(puzzle)
    # < is escaped so that no text in a puzzle can end the script element early.
    data = json.dumps({"sample": sample, "puzzles": puzzles}, ensure_ascii=False).replace("<", "\\u003c")
    template = (ROOT / "play" / "template.html").read_text(encoding="utf-8")
    assert template.count("/*DATA*/") == 1
    return template.replace("/*DATA*/", data)


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--sample"]):
        raise SystemExit(__doc__)
    sample = bool(sys.argv[1:])
    (ROOT / "play.html").write_text(build([ROOT / "sample_puzzle.json"] if sample else FINAL, sample), encoding="utf-8")
    print("wrote play.html" + (" (SAMPLE)" if sample else ""))
