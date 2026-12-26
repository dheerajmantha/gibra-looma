"""Assign Looma meanings after discovery. Rebuild and check stored instructions."""
import argparse
import json
from pathlib import Path
from looma.compile import make_book, verify
from looma.survey import read

ROOT = Path(__file__).resolve().parent
FIRST = ROOT / "data/first"


def build(folder, check=False):
    draw = read(folder / "draw.json")
    survey = json.loads((folder / "survey.json").read_text(encoding="utf-8"))
    book = make_book(draw, survey["depth"])
    verify(draw, book)
    record = folder / "book.json"
    content = json.dumps(book, ensure_ascii=False, separators=(",", ":")) + "\n"
    if check:
        if content != record.read_text(encoding="utf-8"):
            raise SystemExit("The saved book differs from the computed book.")
    else:
        record.write_text(content, encoding="utf-8")
    print("Digits", *(draw["marks"][i] for i in book["digits"]))
    print(len(book["direct"]), "direct maps,", len(book["maps"]), "after composition")
    for op, target in book["opcodes"].items():
        print(op, draw["marks"][target], len(book["groups"][str(target)]), "different words")
    return draw, book


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", type=Path, default=FIRST)
    p.add_argument("--check", action="store_true")
    options = p.parse_args()
    build(options.folder, options.check)
