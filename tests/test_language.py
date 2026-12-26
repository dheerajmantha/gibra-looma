"""The numeric language is tested independently of the random rules."""
from fractions import Fraction as F
import operator
import unittest

from looma.language import LoomaError, run


class Recorder:
    def __init__(self):
        self.calls = []

    def binary(self, op, left, right):
        self.calls.append((op, left, right))
        operation = {"+": operator.add, "-": operator.sub,
                     "*": operator.mul, "/": operator.truediv}[op]
        return operation(left, right)


class LanguageTests(unittest.TestCase):
    def setUp(self):
        self.machine = Recorder()

    def test_order_and_machine_dispatch(self):
        self.assertEqual(run("print(-3 + 4 * (10 - 5) / 2)", self.machine), [7])
        self.assertEqual(self.machine.calls, [
            ("-", 0, 3), ("-", 10, 5), ("*", 4, 5), ("/", 20, 2), ("+", -3, 10)
        ])
        for _, x, y in self.machine.calls:
            self.assertIsInstance(x, F)
            self.assertIsInstance(y, F)

    def test_decimals_preserve_source_precision(self):
        source = """# Monetary amounts
π = 0.10000000000000000001
print(π + 2e-1)
print(.1 + .2 == .3)
print(+5. / 3)
"""
        self.assertEqual(run(source, self.machine), [
            F("0.30000000000000000001"), F(1), F(5, 3)
        ])

    def test_functions_and_scopes(self):
        code = """def adjusted(value):
    if value < 0:
        return 0
    elif 1 <= value <= 3:
        return value + bonus
    else:
        return value
value = 2
print(adjusted(-1))
print(adjusted(value))
print(adjusted(4))
print(value)
"""
        inputs = {"bonus": F(1, 2)}
        self.assertEqual(run(code, self.machine, inputs), [0, F(5, 2), 4, 2])
        self.assertEqual(inputs, {"bonus": F(1, 2)})
        with self.assertRaisesRegex(LoomaError, "unknown variable"):
            run("print(value)", self.machine)

    def test_loops_and_returns(self):
        code = """def first(n):
    for i in range(n):
        if i > 2:
            return i
    return 0
s = 0
for i in range(5, 0, -2):
    s = s + i
print(s)
print(first(2))
print(first(4))
"""
        self.assertEqual(run(code, self.machine), [9, 0, 3])

    def test_comparisons_short_circuit(self):
        self.assertEqual(run("print(3 < 2 < 1 / 0)", self.machine), [0])
        self.assertEqual(self.machine.calls, [])

    def test_errors_reference_source_lines(self):
        for code, reason in [
            ("x = 1\nprint(x / 0)", "line 2: division by zero"),
            ("print(unknown)", "line 1: unknown variable"),
            ("print(1 + )", "line 1:"),
            ("return 3", "line 1:"),
            ("def f(a):\n    return a\nprint(f())", "line 3: f expects"),
            ("def f():\n    a = 1\nprint(f())", "line 3: f finished"),
        ]:
            with self.subTest(code=code), self.assertRaisesRegex(LoomaError, reason):
                run(code, self.machine)

    def test_unsupported_syntax_rejected_even_in_unused_branches(self):
        for source in ["import os", "print(a.b)", "print(1 ** 2)", "print(None)",
                       "print([1])", "print('abc')", "print(0x99)", "print(1j)",
                       "range = 0", "a, b = 1, 2", "print((lambda: 1)())",
                       "print(x := 1)", "print(range(3))", "while 1: print(2)"]:
            with self.subTest(source=source), self.assertRaises(LoomaError):
                run("print(2 * 4)\nif 0:\n    " + source, self.machine)
        self.assertEqual(self.machine.calls, [])

    def test_only_declared_functions_are_callable(self):
        with self.assertRaisesRegex(LoomaError, "unknown function"):
            run("print(abs(2))", self.machine)

    def test_limits(self):
        for code in [
            "print(1e99999999)",
            "def f():\n    return f()\nprint(f())",
            "for i in range(1e100):\n    print(i)",
            "for i in range(129):\n    print(i)",
            "for i in range(0, 2, 0):\n    print(i)",
            "for i in range(0.1):\n    print(i)",
            "for i in range(101):\n    for j in range(50):\n        x = i",
            "x = 1e100\nfor i in range(3):\n    x = x * x",
            "x = 1\n" * 300,
            "#" * 8193,
        ]:
            with self.subTest(code=code[:50]), self.assertRaises(LoomaError):
                run(code, self.machine)


if __name__ == "__main__":
    unittest.main()
