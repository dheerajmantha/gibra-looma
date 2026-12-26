"""Catalogue every short string by observable behavior, with no target operation."""
from array import array
from collections import Counter, defaultdict
from pathlib import Path
import json

from .draw import STATES


def validate(draw):
    """Check a saved table before using it in the experiment."""
    n = len(STATES)
    if (not isinstance(draw, dict) or not all(k in draw for k in ("marks","rules","origin"))
            or type(draw["origin"]) is not int or draw["origin"] not in STATES):
        raise ValueError("Expected a draw with nine marks, a rule table and an origin.")
    marks, rules = draw["marks"], draw["rules"]
    if (not isinstance(marks, list) or len(marks) != n
            or not all(isinstance(m, str) and m and not any(c.isspace() for c in m)
                       for m in marks) or len(set(marks)) != n):
        raise ValueError("Need nine distinct marks.")
    if not isinstance(rules, list) or len(rules) != n:
        raise ValueError("Need nine rows.")
    for row in rules:
        if not isinstance(row, list) or len(row) != n:
            raise ValueError("Need nine cells per row.")
        for cell in row:
            if (not isinstance(cell, list) or not 1 <= len(cell) <= 3
                    or not all(type(t) is int and t in STATES for t in cell)
                    or len(cell) != len(set(cell))):
                raise ValueError("Each cell needs one to three distinct state indices.")
    return draw


def read(path):
    return validate(json.loads(Path(path).read_text(encoding="utf-8")))


def save(path, data):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def words(draw, depth=5):
    """Yield a word, its nine exact output distributions and path counts.

    Act on a suffix by prepending one letter. Each new row averages one to
    three old rows. The common denominator 6**depth keeps all divisions exact.
    This traversal enumerates everything including every prefix length.
    """
    validate(draw)
    if not 1 <= depth <= 6:
        raise ValueError("Choose a depth from 1 to 6.")
    scale = 6 ** depth
    identity = tuple(tuple(scale if i == j else 0 for j in STATES) for i in STATES)
    columns = tuple(tuple(r[a] for r in draw["rules"]) for a in STATES)

    def visit(suffix, previous, counts):
        for a, column in enumerate(columns):
            rows, paths = [], []
            for cell in column:
                n = len(cell)
                if n == 1:
                    rows.append(previous[cell[0]])
                    paths.append(counts[cell[0]])
                else:
                    sources = (previous[j] for j in cell)
                    rows.append(tuple(sum(x) // n for x in zip(*sources)))
                    paths.append(sum(counts[j] for j in cell))
            w = (a,) + suffix
            yield w, rows, paths
            if len(w) < depth:
                yield from visit(w, rows, paths)

    yield from visit((), identity, (1,) * len(STATES))


def catalogue(draw, depth=5):
    """Compare exact full tables. Never rank a word by a desired answer."""
    classes, hist, origin_rows = {}, Counter(), set()
    scale, o = 6 ** depth, draw["origin"]
    examples = {}
    for w, rows, counts in words(draw, depth):
        key = b"".join(array("H", row).tobytes() for row in rows)
        data = classes.get(key)
        if data is None:
            classes[key] = [1, w]
        else:
            data[0] += 1
            if data[0] == 2:
                examples[key] = w
        origin_rows.add(rows[o])
        hist["words"] += 1
        hist["branching_from_origin"] += counts[o] > 1
        support = [sum(v > 0 for v in r) for r in rows]
        hist["one_endpoint_from_origin"] += support[o] == 1
        hist["fork_then_rejoin_from_origin"] += support[o] == 1 and counts[o] > 1
        hist["one_endpoint_per_start"] += max(support) == 1
        hist["same_distribution_from_every_start"] += len(set(rows)) == 1
        hist["same_single_endpoint_from_every_start"] += (max(support) == 1 and len(set(rows)) == 1)
    sizes = Counter(v[0] for v in classes.values())
    # Record the largest exact equivalence classes, regardless of their content.
    largest = sorted(examples, key=lambda k: (-classes[k][0], classes[k][1]))[:8]
    pairs = []
    for key in largest:
        size, first = classes[key]
        flat = array("H", key)
        pairs.append(dict(size=size, first=first, second=examples[key],
                          rows=[list(flat[i:i+9]) for i in range(0,81,9)]))
    return dict(depth=depth, denominator=scale, **hist,
                distinct_full_behaviors=len(classes),
                distinct_origin_distributions=len(origin_rows),
                full_class_size_histogram={str(k): sizes[k] for k in sorted(sizes)},
                largest_repeated_classes=pairs)
