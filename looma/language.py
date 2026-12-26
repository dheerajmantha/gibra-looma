"""Looma's numeric language. Python supplies a parser, never an evaluator."""
from __future__ import annotations

import ast
import keyword
import operator
import re
from fractions import Fraction
from typing import Protocol


class LoomaError(ValueError):
    """A source or execution error in a Looma program."""


class Machine(Protocol):
    def binary(self, op: str, left: Fraction, right: Fraction) -> Fraction: ...


_BINARY = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}
_COMPARE = {
    ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
    ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
}
_DECIMAL = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]+))?")
_RESERVED = {"range", "print"}


def _error(node: ast.AST, message: str) -> LoomaError:
    return LoomaError(f"line {getattr(node, 'lineno', 1)}: {message}")


def _number(node: ast.AST, value: Fraction | int) -> Fraction:
    if type(value) not in (Fraction, int):
        raise _error(node, "expected an exact number")
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > 2048:
        raise _error(node, "number too large")
    return Fraction(value)


def _literal(node: ast.Constant, source: str) -> Fraction:
    # Read the token itself. The parser's floating-point value may be rounded.
    token = ast.get_source_segment(source, node) or ""
    match = _DECIMAL.fullmatch(token)
    if not match or len(token) > 80 or abs(int(match[1] or "0")) > 100:
        raise _error(node, "expected a decimal literal (max 80 characters, exponent ±100)")
    return Fraction(token)


def _call(node: ast.AST, name: str) -> bool:
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == name)


def _check(tree: ast.Module, source: str) -> dict[ast.Constant, Fraction]:
    """Validate every branch before any call to the machine, including dead code."""
    literals = {}
    allowed_calls = set()
    returns = set()
    for count, node in enumerate(ast.walk(tree), 1):
        if count > 1024:
            raise _error(node, "program exceeds 1,024 syntax nodes")
        if isinstance(node, ast.FunctionDef):
            args = node.args
            if (node not in tree.body or node.decorator_list or node.returns
                    or args.posonlyargs or args.kwonlyargs or args.defaults
                    or args.vararg or args.kwarg or getattr(node, "type_params", None)
                    or any(a.annotation for a in args.args)):
                raise _error(node, "use a top-level function with plain parameters")
            names = [a.arg for a in args.args]
            if len(set(names)) != len(names) or _RESERVED.intersection([node.name, *names]):
                raise _error(node, "duplicate parameter or reserved name")
            returns.update(n for n in ast.walk(node) if isinstance(n, ast.Return))
        elif isinstance(node, ast.Return):
            if node not in returns or node.value is None:
                raise _error(node, "return requires a function and a number")
        elif isinstance(node, ast.Assign):
            if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
                raise _error(node, "assign to one variable")
        elif isinstance(node, ast.For):
            if (not isinstance(node.target, ast.Name) or node.orelse
                    or not _call(node.iter, "range") or not 1 <= len(node.iter.args) <= 3):
                raise _error(node, "use for i in range(...) with 1 to 3 arguments")
            allowed_calls.add(node.iter)
        elif isinstance(node, ast.Expr):
            if not _call(node.value, "print") or len(node.value.args) != 1:
                raise _error(node, "use print(value) to show a number")
            allowed_calls.add(node.value)
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.keywords:
                raise _error(node, "call a named function with positional arguments")
            if node.func.id in _RESERVED and node not in allowed_calls:
                raise _error(node, "print and range cannot be used as numbers")
        elif isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Store) and node.id in _RESERVED:
                raise _error(node, "cannot assign to a reserved name")
        elif isinstance(node, ast.Constant):
            literals[node] = _literal(node, source)
        elif isinstance(node, ast.BinOp):
            if type(node.op) not in _BINARY:
                raise _error(node, "supported arithmetic is + - * /")
        elif isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, (ast.UAdd, ast.USub)):
                raise _error(node, "expected unary + or -")
        elif isinstance(node, ast.Compare):
            if any(type(op) not in _COMPARE for op in node.ops):
                raise _error(node, "expected a numeric comparison")
        elif not isinstance(node, (ast.Module, ast.arguments, ast.arg, ast.If, ast.Load,
                                   ast.Store, ast.operator, ast.unaryop, ast.cmpop)):
            raise _error(node, f"{type(node).__name__} is outside Looma's syntax")
    return literals


class _Runner:
    def __init__(self, machine, globals_, literals):
        self.machine = machine
        self.globals = globals_
        self.literals = literals
        self.functions: dict[str, ast.FunctionDef] = {}
        self.output: list[Fraction] = []
        self.steps = 10_000
        self.depth = 0

    def tick(self, node):
        self.steps -= 1
        if self.steps < 0:
            raise _error(node, "execution exceeds 10,000 steps")

    def binary(self, node, op, left, right):
        try:
            value = self.machine.binary(op, left, right)
        except ZeroDivisionError as exc:
            raise _error(node, "division by zero") from exc
        except (ArithmeticError, ValueError) as exc:
            raise _error(node, str(exc)) from exc
        return _number(node, value)

    def expr(self, node, env) -> Fraction:
        self.tick(node)
        if isinstance(node, ast.Constant):
            return self.literals[node]
        if isinstance(node, ast.Name):
            if node.id in env:
                return env[node.id]
            if node.id in self.globals:
                return self.globals[node.id]
            raise _error(node, f"unknown variable {node.id!r}")
        if isinstance(node, ast.UnaryOp):
            x = self.expr(node.operand, env)
            return x if isinstance(node.op, ast.UAdd) else self.binary(node, "-", Fraction(0), x)
        if isinstance(node, ast.BinOp):
            left = self.expr(node.left, env)
            right = self.expr(node.right, env)
            return self.binary(node, _BINARY[type(node.op)], left, right)
        if isinstance(node, ast.Compare):
            left = self.expr(node.left, env)
            for op, right_node in zip(node.ops, node.comparators):
                right = self.expr(right_node, env)
                if not _COMPARE[type(op)](left, right):
                    return Fraction(0)
                left = right
            return Fraction(1)
        if isinstance(node, ast.Call):
            name = node.func.id
            fn = self.functions.get(name)
            if fn is None:
                raise _error(node, f"unknown function {name!r}")
            if len(node.args) != len(fn.args.args):
                raise _error(node, f"{name} expects {len(fn.args.args)} arguments")
            if self.depth >= 32:
                raise _error(node, "function calls exceed 32 levels")
            local = {p.arg: self.expr(x, env) for p, x in zip(fn.args.args, node.args)}
            self.depth += 1
            try:
                value = self.block(fn.body, local)
            finally:
                self.depth -= 1
            if value is None:
                raise _error(node, f"{name} finished without returning a number")
            return value
        raise _error(node, "expected a numeric expression")

    def indices(self, node, env):
        args = [self.expr(x, env) for x in node.iter.args]
        if any(x.denominator != 1 for x in args):
            raise _error(node, "range expects integers")
        if len(args) == 3 and args[2] == 0:
            raise _error(node, "range step cannot be zero")
        indices = range(*(x.numerator for x in args))
        try:
            if len(indices) <= 1000:
                return indices
        except OverflowError:
            pass
        raise _error(node, "range exceeds 1,000 iterations")

    def block(self, body, env) -> Fraction | None:
        for node in body:
            self.tick(node)
            if isinstance(node, ast.Assign):
                env[node.targets[0].id] = self.expr(node.value, env)
            elif isinstance(node, ast.Expr):
                value = self.expr(node.value.args[0], env)
                if len(self.output) >= 128:
                    raise _error(node, "output exceeds 128 numbers")
                self.output.append(value)
            elif isinstance(node, ast.FunctionDef):
                self.functions[node.name] = node
            elif isinstance(node, ast.Return):
                return self.expr(node.value, env)
            elif isinstance(node, ast.If):
                arm = node.body if self.expr(node.test, env) else node.orelse
                result = self.block(arm, env)
                if result is not None:
                    return result
            elif isinstance(node, ast.For):
                for i in self.indices(node, env):
                    env[node.target.id] = Fraction(i)
                    result = self.block(node.body, env)
                    if result is not None:
                        return result
            else:
                raise _error(node, "unexpected statement")
        return None


def run(source: str, machine: Machine,
        inputs: dict[str, Fraction] | None = None) -> list[Fraction]:
    """Run one isolated program and return the numbers it printed."""
    if not isinstance(source, str) or len(source.encode("utf-8", "replace")) > 8192:
        raise LoomaError("line 1: expected a program of at most 8,192 UTF-8 bytes")
    try:
        tree = ast.parse(source, filename="<looma>", mode="exec")
        literals = _check(tree, source)
        env = {}
        for key, value in (inputs or {}).items():
            if (not isinstance(key, str) or not key.isidentifier()
                    or keyword.iskeyword(key) or key in _RESERVED):
                raise LoomaError(f"line 1: invalid input name {key!r}")
            env[key] = _number(tree, value)
        runner = _Runner(machine, env, literals)
        runner.block(tree.body, env)
        return runner.output
    except SyntaxError as exc:
        raise LoomaError(f"line {exc.lineno or 1}: {exc.msg}") from exc
    except UnicodeError as exc:
        raise LoomaError("line 1: invalid Unicode in source") from exc
    except RecursionError as exc:
        raise LoomaError("line 1: program is too deeply nested") from exc
