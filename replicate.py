#!/usr/bin/env python3
"""Replay ten independent Gibra surveys, or record ten fresh draws without filtering."""
import argparse
import json
from pathlib import Path

from looma.draw import fresh_draw
from looma.survey import catalogue

DEFAULT = Path(__file__).resolve().parent / "data/replications.json"
DEPTH = 5
COUNT = 10


def summarize(draw):
    result = catalogue(draw, depth=DEPTH)
    # An equivalence class of size k contributes k choose 2 unordered pairs.
    sizes = {int(k): n for k, n in result["full_class_size_histogram"].items()}
    return {
        "fork_then_rejoin_from_origin": result["fork_then_rejoin_from_origin"],
        "repeated_full_classes": sum(n for k, n in sizes.items() if k > 1),
        "equivalent_word_pairs": sum(n * k * (k - 1) // 2 for k, n in sizes.items()),
        "one_endpoint_per_start": result["one_endpoint_per_start"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true", help="Record the first ten new draws.")
    parser.add_argument("--out", type=Path, help="New JSON file required with --fresh.")
    parser.add_argument("--verify", type=Path, help="Replay a different recorded JSON file.")
    args = parser.parse_args()
    if args.fresh != bool(args.out) or (args.fresh and args.verify):
        parser.error("Use --fresh --out FILE to record, or --verify FILE to replay.")

    if args.fresh:
        if args.out.exists():
            parser.error(f"File already exists: {args.out}")
        # All ten draws are fixed before any measurement.
        records = [{"draw": fresh_draw()} for _ in range(COUNT)]
    else:
        saved = json.loads((args.verify or DEFAULT).read_text(encoding="utf-8"))
        records = saved["records"]
        if saved["depth"] != DEPTH or len(records) != COUNT:
            parser.error(f"Expected {COUNT} draws at depth {DEPTH}.")

    for i, record in enumerate(records, 1):
        summary = summarize(record["draw"])
        if args.fresh:
            record["summary"] = summary
        elif summary != record["summary"]:
            parser.error(f"Draw {i} differs from its recorded summary: {summary}")
        print(f"{i:2d}", summary, flush=True)

    if args.fresh:
        with args.out.open("x", encoding="utf-8") as stream:
            json.dump({"depth": DEPTH, "records": records}, stream,
                      ensure_ascii=False, separators=(",", ":"))
            stream.write("\n")
        print("Recorded", args.out)
    else:
        print(f"Verified {COUNT} recorded draws.")
    for key in records[0]["summary"]:
        values = [record["summary"][key] for record in records]
        print(f"{key}: {min(values):,} to {max(values):,}")


if __name__ == "__main__":
    main()
