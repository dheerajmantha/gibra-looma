"""Verify digit work independently of the spelling selected for each map."""
import operator
import random
import unittest
from fractions import Fraction as F

from looma.arithmetic import calculate


def apply(mapping, trit):
    return int(mapping[trit])


class ArithmeticTests(unittest.TestCase):
    def test_signed_rationals_against_fraction(self):
        rng = random.Random(712)
        examples = [(F(a), F(b)) for a in range(-10, 11) for b in range(-10, 11)]
        examples.extend((F(rng.randint(-5000, 5000), rng.randint(1, 500)),
                         F(rng.randint(-5000, 5000), rng.randint(1, 500)))
                        for _ in range(200))
        for op, reference in [("+", operator.add), ("-", operator.sub),
                              ("*", operator.mul), ("/", operator.truediv)]:
            for a, b in examples:
                if op == "/" and not b:
                    continue
                self.assertEqual(calculate(op, a, b, apply), reference(a, b),
                                 (op, a, b))

    def test_long_carry_and_borrow_chains(self):
        n = 3 ** 100
        self.assertEqual(calculate("+", F(n - 1), F(1), apply), n)
        self.assertEqual(calculate("-", F(n), F(1), apply), n - 1)
        self.assertEqual(calculate("*", F(n - 1), F(n - 1), apply), (n - 1) ** 2)

    def test_mapping_really_controls_digit_and_carry(self):
        calls = []

        def record(word, trit):
            calls.append((word, trit))
            return apply(word, trit)

        self.assertEqual(calculate("+", F(2), F(1), record), 3)
        self.assertEqual(calls, [("120", 2), ("001", 2)])
        # An incorrect carry map changes the answer, even with a correct low trit.
        def no_carry(word, trit):
            return 0 if word == "001" else apply(word, trit)

        self.assertEqual(calculate("+", F(2), F(1), no_carry), 0)
        self.assertEqual(calculate("*", F(2), F(2), no_carry), 1)

    def test_invalid_and_large_cases_stop_before_callbacks(self):
        with self.assertRaises(ZeroDivisionError):
            calculate("/", F(1), F(0), self.fail)
        with self.assertRaisesRegex(ValueError, "unknown"):
            calculate("**", F(2), F(4), self.fail)
        with self.assertRaisesRegex(ValueError, "too large"):
            calculate("+", F(1 << 2048), F(1), self.fail)
        with self.assertRaisesRegex(ValueError, "trit pairs"):
            calculate("*", F(3 ** 200), F(3 ** 200), self.fail)


if __name__ == "__main__":
    unittest.main()
