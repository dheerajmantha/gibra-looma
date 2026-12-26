"""Exact signed rational arithmetic over Gibra's single-trit maps.

Python handles sign, comparison, base conversion and Fraction normalization.
Each nontrivial digit update executes two words, for the digit and its carry.
"""
from collections.abc import Callable
from fractions import Fraction
from itertools import zip_longest


Apply = Callable[[str, int], int]
MAX_TRIT_PAIRS = 37_500


def _maps(scale: int, offset: int) -> tuple[str, str]:
    """Compile one column's truth table for all three possible input trits."""
    values = [scale * x + offset for x in range(3)]
    # Negative quotients are borrows. For example -1 has digit 2 and borrow 1.
    low = "".join(str(v % 3) for v in values)
    high = "".join(str(abs(v // 3)) for v in values)
    return low, high


# Only map names are constructed here. At execution time the two words
# determine the actual outputs, including propagation into the next column.
_ADD = [[_maps(1, y + c) for c in range(2)] for y in range(3)]
_SUB = [[_maps(1, -y - c) for c in range(2)] for y in range(3)]
_MUL = {y: [[_maps(y, z + c) for c in range(3)] for z in range(3)]
        for y in (1, 2)}


def _trits(n: int) -> list[int]:
    digits = []
    while n:
        n, digit = divmod(n, 3)
        digits.append(digit)
    return digits or [0]


def _pack(digits: list[int]) -> int:
    return int("".join(map(str, reversed(digits))), 3)


def _sum(x: int, y: int, apply: Apply) -> int:
    if not x or not y:
        return x or y
    if abs(x) < abs(y):
        x, y = y, x
    table = _SUB if (x < 0) != (y < 0) else _ADD
    carry = 0
    out = []
    for a, b in zip_longest(_trits(abs(x)), _trits(abs(y)), fillvalue=0):
        low, high = table[b][carry]
        out.append(apply(low, a))
        carry = apply(high, a)
    if carry:
        out.append(carry)
    value = _pack(out)
    return -value if x < 0 else value


def _product(x: int, y: int, apply: Apply) -> int:
    if not x or not y:
        return 0
    if abs(x) == 1:
        return y if x > 0 else -y
    if abs(y) == 1:
        return x if y > 0 else -x
    left, right = _trits(abs(x)), _trits(abs(y))
    if len(left) < len(right):
        left, right = right, left
    if len(left) * len(right) > MAX_TRIT_PAIRS:
        raise ValueError("multiplication exceeds 37,500 trit pairs")
    out = [0] * (len(left) + len(right))
    for j, b in enumerate(right):
        if not b:
            continue
        carry = 0
        for i, a in enumerate(left, start=j):
            # Add this partial product into the previously written column.
            low, high = _MUL[b][out[i]][carry]
            out[i] = apply(low, a)
            carry = apply(high, a)
        out[j + len(left)] = carry
    value = _pack(out)
    return -value if (x < 0) != (y < 0) else value


def calculate(op: str, a: Fraction, b: Fraction, apply: Apply) -> Fraction:
    """Apply one arithmetic operator. The callback executes a map on one trit."""
    x, p = a.numerator, a.denominator
    y, q = b.numerator, b.denominator
    if max(i.bit_length() for i in (x, p, y, q)) > 2048:
        raise ValueError("number too large")
    if op in ("+", "-"):
        if op == "-":
            y = -y
        if p == q:
            return Fraction(_sum(x, y, apply), p)
        left, right = _product(x, q, apply), _product(y, p, apply)
        return Fraction(_sum(left, right, apply), _product(p, q, apply))
    if op == "/":
        if not y:
            raise ZeroDivisionError("division by zero")
        y, q = q, y
    elif op != "*":
        raise ValueError(f"unknown arithmetic operator {op!r}")
    return Fraction(_product(x, y, apply), _product(p, q, apply))
