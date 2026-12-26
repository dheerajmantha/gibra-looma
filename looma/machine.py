"""Gibra execution. A word is selected first, then interpreted one mark at a time."""
from functools import lru_cache
import json
from pathlib import Path
from random import SystemRandom
from .arithmetic import calculate
from .compile import verify
from .language import run
from .survey import read

FIRST = Path(__file__).resolve().parents[1] / "data/first"


def display(value):
    if value.denominator == 1:
        return str(value.numerator)
    whole, rem = divmod(abs(value.numerator), value.denominator)
    places = ""
    while rem and len(places) < 20:
        digit, rem = divmod(rem * 10, value.denominator)
        places += str(digit)
    if rem:
        return str(value)
    return ("-" if value < 0 else "") + str(whole) + "." + places


@lru_cache(maxsize=8)
def load(folder=FIRST):
    folder = Path(folder)
    draw = read(folder / "draw.json")
    book = json.loads((folder / "book.json").read_text(encoding="utf-8"))
    verify(draw, book)
    return draw, book


class Machine:
    def __init__(self, folder=FIRST, *, rng=None, padding=0):
        self.draw, self.book = load(folder)
        self.marks = self.draw["marks"]
        self.rules = self.draw["rules"]
        self.start = self.draw["origin"]
        self.decode = {v: k for k, v in self.book["opcodes"].items()}
        self.digits = self.book["digits"]
        self.rng = SystemRandom() if rng is None else rng
        self.loops = [w for w in self.book["groups"].get(str(self.start), []) if len(w) == 5]
        if not 0 <= padding <= 64 or (padding and not self.loops):
            raise ValueError("Padding needs 0 to 64 five-mark returns available in this draw.")
        self.padding = padding
        self.trace = []
        self.total = 0
        self.calls = self.before = 0
        self.example = None

    def spell(self, w):
        return " ".join(self.marks[int(i)] for i in w)

    def walk(self, start, word, path=None):
        state = start
        for letter in word:
            options = self.rules[state][int(letter)]
            state = options[0] if len(options) == 1 else self.rng.choice(options)
            if path is not None:
                path.append(self.marks[state])
        return state

    def apply(self, key, digit):
        self.calls += 1
        if self.calls > 150_000:
            raise ValueError("program exceeds 150,000 digit operations")
        word = self.rng.choice(self.book["maps"][key])
        end = self.walk(self.digits[digit], word)
        out = self.digits.index(end)
        if self.calls == self.before + 1:
            self.example = {"key": key, "input": digit, "output": out, "word": self.spell(word)}
        return out

    def encode(self, op):
        group = self.book["groups"][str(self.book["opcodes"][op])]
        prefix = "".join(self.rng.choice(self.loops) for _ in range(self.padding))
        return prefix + self.rng.choice(group), len(group) * (len(self.loops) ** self.padding)

    def binary(self, op, left, right):
        word, choices = self.encode(op)
        path = [self.marks[self.start]]
        end = self.walk(self.start, word, path)
        # Only the endpoint goes to the arithmetic engine.
        if end not in self.decode:
            raise ValueError("word ended outside the instruction set")
        decoded = self.decode[end]
        self.before, self.example = self.calls, None
        value = calculate(decoded, left, right, self.apply)
        self.total += 1
        if len(self.trace) < 100:
            self.trace.append(dict(left=display(left), op=decoded, right=display(right),
                                   result=display(value), word=self.spell(word),
                                   path=path, choices=choices, label=self.marks[end],
                                   digitCalls=self.calls - self.before, example=self.example))
        return value


def evaluate(source, folder=FIRST, *, rng=None, padding=0, inputs=None):
    m = Machine(folder, rng=rng, padding=padding)
    outputs = run(source, m, inputs=inputs)
    return {"outputs": list(map(display, outputs)), "total": m.total, "trace": m.trace}
