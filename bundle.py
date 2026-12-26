"""Assemble a self-contained version of the calculator. No web server needed."""
import argparse
import json
from pathlib import Path
from looma.machine import FIRST, load

ROOT = Path(__file__).resolve().parent


def bundle(folder=FIRST):
    draw, book = load(folder)
    src = ROOT / "looma"
    html = (src / "index.html").read_text(encoding="utf-8")
    script = ["(() => {", "'use strict';"]
    for k, v in (("draw",draw), ("book",book)):
        text = json.dumps(v, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
        script.append(f"const {k} = {text};")
    for name in ("offline.js", "arithmetic.js", "engine.js"):
        script.append((src / name).read_text(encoding="utf-8"))
    script.append("})();")
    return html.replace("<script>", "<script>\n" + "\n".join(script) + "\n</script>\n<script>", 1)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--world", type=Path, default=FIRST)
    p.add_argument("--output", type=Path, default=ROOT / "calculator.html")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    page = bundle(args.world)
    if args.check:
        if args.output.read_text(encoding="utf-8") != page:
            raise SystemExit("Bundle has changed. Run python3 bundle.py to rebuild.")
    else:
        args.output.write_text(page, encoding="utf-8")
