"""Run a Looma program, an expression, or the local calculator."""
import argparse
from pathlib import Path
from random import Random
import sys
from .machine import FIRST, evaluate
from .server import serve


def main():
    parser = argparse.ArgumentParser(prog="python3 -m looma", description=__doc__)
    subs = parser.add_subparsers(required=True, dest="mode")
    for mode in ("calc", "run", "serve"):
        p = subs.add_parser(mode)
        p.add_argument("--world", type=Path, default=FIRST, help="Folder with draw.json and book.json")
        if mode == "serve":
            p.add_argument("--port", type=int, default=8080)
        else:
            p.add_argument("expression" if mode == "calc" else "file")
            p.add_argument("--trace", action="store_true")
            p.add_argument("--seed", type=int, help="Reproduce random choices on the same Python version.")
            p.add_argument("--padding", type=int, default=0, help="Prepend 0 to 64 random return words.")
    args = parser.parse_args()
    try:
        if args.mode == "serve":
            serve(args.world, args.port)
            return
        if args.mode == "run":
            src = Path(args.file).read_text(encoding="utf-8")
        else:
            src = "print(" + args.expression + ")"
        rng = Random(args.seed) if args.seed is not None else None
        data = evaluate(src, args.world, rng=rng, padding=args.padding)
    except (OSError, ValueError, OverflowError) as error:
        parser.exit(1, f"Looma: {error}\n")
    if args.trace:
        for op in data["trace"]:
            print(f'{op["left"]} {op["op"]} {op["right"]} = {op["result"]}   '
                  f'({op["choices"]:,} spellings, {op["digitCalls"]} digit calls)', file=sys.stderr)
            print("  word ", op["word"], file=sys.stderr)
            print("  path ", " → ".join(op["path"]), file=sys.stderr)
        if data["total"] > len(data["trace"]):
            print("Showing the first 100 operations.", file=sys.stderr)
    for out in data["outputs"]:
        print(out)


if __name__ == "__main__":
    main()
