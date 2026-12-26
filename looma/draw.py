"""Original nine-mark generator, with no search objectives attached."""
from secrets import SystemRandom

STATES = range(9)


def fresh_draw():
    rng = SystemRandom()  # draws from the operating system
    bodies = 'βζηθλΞπΣΦΨΩДЖИФЮЯभखञपयあきのめるロハムネ七山水月云火川口木αƏÐþ2356789'
    edges = '·~⌒⋆⋄∿—⁝⌁⊙◌°□+∴∘'
    pool = [m for b in bodies for e in edges for m in (b + e, e + b)]
    rng.shuffle(pool)
    marks = rng.sample(pool, 9)
    # Each cell has one, two or three distinct outcomes in a 6:3:1 ratio.
    sizes = [1] * 6 + [2] * 3 + [3]
    rules = [[rng.sample(STATES, rng.choice(sizes)) for _ in STATES] for _ in STATES]
    sample = rng.sample(pool, 28)
    return dict(marks=marks, rules=rules, origin=rng.randrange(9),
                poolSize=len(pool), sample=sample)
