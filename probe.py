"""Read an arbitrary Gibra word from each starting mark, without assigning meaning."""
import argparse
from collections import defaultdict
from fractions import Fraction
from looma.machine import FIRST
from looma.survey import read


def follow(draw, w, start):
    current = {start: Fraction(1)}
    for mark in w:
        step = defaultdict(Fraction)
        for s, probability in current.items():
            targets = draw["rules"][s][mark]
            for t in targets:
                step[t] += probability / len(targets)
        current = step
    return dict(current)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("word", help="Space-separated marks in quotes, or a string of mark indices.")
    p.add_argument("--draw", default=FIRST / "draw.json")
    args = p.parse_args()
    d = read(args.draw)
    marks = d["marks"]
    try:
        if all(c in "012345678" for c in args.word):
            w = list(map(int,args.word))
        else:
            w = [marks.index(t) for t in args.word.split()]
    except ValueError:
        p.error("Choose marks from " + " ".join(marks))
    if not 1 <= len(w) <= 1000:
        p.error("Enter 1 to 1,000 marks.")
    print("Word", *(marks[i] for i in w))
    for s, mark in enumerate(marks):
        dist = follow(d, w, s)
        print(mark, " → ", ",  ".join(f"{marks[t]} ({v})" for t,v in sorted(dist.items())))


if __name__ == "__main__":
    main()
