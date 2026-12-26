#!/usr/bin/env python3
"""Survey all short words in a fresh or recorded Gibra world."""
import argparse
from pathlib import Path
import json
from looma.draw import fresh_draw
from looma.survey import catalogue, read, save

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--fresh", action="store_true", help="Draw new marks and rules.")
    source.add_argument("--draw", type=Path, help="Reuse a recorded draw.")
    parser.add_argument("--depth", type=int, choices=range(1, 7), default=5)
    parser.add_argument("--out", type=Path, help="Create a new folder for the draw and census.")
    args = parser.parse_args()
    draw = fresh_draw() if args.fresh else read(args.draw or ROOT / "data/first/draw.json")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=False)
        save(args.out / "draw.json", draw)
    print("Marks", *draw["marks"], "| Starting mark", draw["marks"][draw["origin"]], flush=True)
    result = catalogue(draw, args.depth)
    if args.out:
        save(args.out / "survey.json", result)
    print(json.dumps({k: v for k, v in result.items() if k != "largest_repeated_classes"}, indent=2))
    for pair in result["largest_repeated_classes"][:3]:
        print(pair["size"], "words share a behavior, including")
        for w in (pair["first"], pair["second"]):
            print("  ", *(draw["marks"][i] for i in w))


if __name__ == "__main__":
    main()
