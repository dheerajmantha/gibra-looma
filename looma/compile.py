"""Application phase. Only here do we assign meaning to the surveyed behavior."""
from collections import defaultdict
from itertools import combinations
from .survey import words
from .draw import STATES

OPS = "+-*/"


def close(maps):
    """Fill in missing maps by composing already observed words."""
    out = {k: sorted(v, key=lambda w: (len(w), w)) for k, v in maps.items()}
    while len(out) < 27:
        extra = {}
        for f, first in out.items():
            for g, second in out.items():
                fg = "".join(g[int(i)] for i in f)
                w = first[0] + second[0]
                if fg not in out and (fg not in extra or len(w) < len(extra[fg])):
                    extra[fg] = w
        if not extra:
            break
        out.update({k: [w] for k, w in extra.items()})
    return dict(sorted(out.items()))


def make_book(draw, depth=5):
    """Build the Looma backend from a census, separately from discovery."""
    scale = 6 ** depth
    o = draw["origin"]
    pairs = defaultdict(list)
    triples = defaultdict(lambda: defaultdict(list))
    stable = []
    for w, rows, paths in words(draw, depth):
        f = {s: r.index(scale) for s, r in enumerate(rows) if scale in r}
        text = "".join(str(i) for i in w)  # indices into the recorded alphabet
        if len(f) == len(STATES):
            stable.append({"word": text, "outputs": list(f.values())})
        for s, dest in f.items():
            if paths[s] > 1:
                pairs[s, dest].append(text)
        for t in combinations(f, 3):
            if all(f[i] in t for i in t):
                key = "".join(str(t.index(f[i])) for i in t)
                triples[t][key].append(text)

    destinations = sorted((y for x, y in pairs if x == o),
                          key=lambda y: (-len(pairs[o, y]), y))
    if len(destinations) < 4:
        raise ValueError("This draw lacks four branching instruction classes at this depth.")
    for t in sorted(triples, key=lambda t: (-len(triples[t]), t)):
        maps = close(triples[t])
        if len(maps) == 27:
            break
    else:
        raise ValueError("No three-mark subset generated all 27 digit maps at this depth.")
    return dict(
        depth=depth,
        stable=stable,
        coverage=[[len(pairs[i,j]) for j in STATES] for i in STATES],
        opcodes=dict(zip(OPS, destinations[:4])),
        groups={str(i): sorted(pairs[o, i]) for i in destinations},
        digits=list(t),
        direct=sorted(triples[t]),
        maps=maps,
    )


def possible(draw, start, word):
    """Check by propagating reachable sets forwards, independently of the survey."""
    active = {start}
    for a in word:
        active = {j for i in active for j in draw["rules"][i][int(a)]}
    return active


def verify(draw, book):
    """Validate every instruction and composed digit word against the raw rules."""
    def require(condition):
        if not condition:
            raise ValueError("The saved instructions do not match this draw.")
    digits = book["digits"]
    require(len(set(digits)) == 3 and len(book["maps"]) == 27)
    require(set(book["opcodes"]) == set(OPS) and len(set(book["opcodes"].values())) == 4)
    for target in book["opcodes"].values():
        require(book["groups"].get(str(target)))
    for target, group in book["groups"].items():
        for w in group:
            require(possible(draw, draw["origin"], w) == {int(target)})
    for mapping, group in book["maps"].items():
        require(len(mapping) == 3 and group)
        for w in group:
            for i, s in enumerate(digits):
                require(possible(draw, s, w) == {digits[int(mapping[i])]})
    return True
