from fractions import Fraction as F
from itertools import product
import json
import operator
from random import Random
from unittest import TestCase
from unittest.mock import patch

from looma.compile import possible, verify
from looma.language import run
from looma.machine import FIRST, Machine, evaluate, load
from looma.survey import catalogue, words
from probe import follow


class GibraTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.draw, cls.book = load()

    def test_first_survey_matches_saved_record(self):
        report = catalogue(self.draw)
        self.assertEqual(json.loads(json.dumps(report)), json.loads(
            (FIRST / "survey.json").read_text(encoding="utf-8")))
        self.assertEqual(report["words"], sum(9**k for k in range(1,6)))

    def test_reverse_construction_matches_forward_probabilities(self):
        count = 0
        for w, rows, paths in words(self.draw, 3):
            for start in range(9):
                dist = follow(self.draw, w, start)
                expected = tuple(dist.get(j, 0) * 6**3 for j in range(9))
                self.assertEqual(rows[start], expected)
                self.assertGreaterEqual(paths[start], len(dist))
            count += 1
        self.assertEqual(count, 819)

    def test_four_pairs_in_any_context(self):
        pairs = json.loads((FIRST / "survey.json").read_text())["largest_repeated_classes"]
        self.assertEqual(len(pairs), 4)
        for pair in pairs:
            for prefix, suffix in (([],[]), ([8,4,0],[7,6,2])):
                for start in range(9):
                    self.assertEqual(follow(self.draw, prefix+pair["first"]+suffix, start),
                                     follow(self.draw, prefix+pair["second"]+suffix, start))

    def test_unassigned_filters(self):
        for record in self.book["stable"]:
            for s,t in enumerate(record["outputs"]):
                self.assertEqual(possible(self.draw, s, record["word"]), {t})
        self.assertEqual([x["outputs"] for x in self.book["stable"]],
                         [[7]*8+[0], [5]*8+[2]])

    def test_all_instruction_and_digit_paths(self):
        self.assertTrue(verify(self.draw, self.book))
        self.assertEqual(set(self.book["maps"]), set(map("".join, product("012",repeat=3))))
        self.assertEqual(len(self.book["direct"]),22)
        for group in self.book["groups"].values():
            self.assertEqual(len(set(group)),len(group))

    def test_changing_glyphs_changes_the_operation(self):
        m = Machine()
        substitute, n = m.encode("-")
        with patch.object(m, "encode", return_value=(substitute,n)):
            self.assertEqual(run("print(7+2)", m), [5])

    def test_changing_glyphs_changes_the_carry(self):
        m = Machine()
        altered = dict(m.book["maps"])
        altered["001"] = altered["000"]
        m.book = dict(m.book, maps=altered)
        self.assertEqual(run("print(2+1)", m), [0])

    def test_exact_arithmetic_runs_through_the_actual_table(self):
        rng = Random(39)
        for _ in range(300):
            a,b = F(rng.randint(-100,100),rng.randrange(1,31)), F(rng.randint(1,100),rng.randrange(1,31))
            for op, fn in zip("+-*/", (operator.add,operator.sub,operator.mul,operator.truediv)):
                m = Machine(rng=rng)
                self.assertEqual(run(f"print(a {op} b)",m,{"a":a,"b":b}), [fn(a,b)])
                self.assertEqual(m.trace[0]["op"],op)

    def test_padded_language(self):
        m = Machine(padding=32,rng=Random(41))
        self.assertEqual(len(m.loops),101)
        self.assertEqual(run("print(6 * 7)",m),[42])
        self.assertEqual(m.trace[0]["choices"],322*101**32)
        for w in m.loops:
            self.assertEqual(possible(m.draw,m.start,w),{m.start})

    def test_replay(self):
        results = [evaluate("print(6*7)",rng=Random(seed)) for seed in (41,42,41)]
        self.assertEqual(results[0],results[2])
        self.assertNotEqual(results[0]["trace"][0]["word"],results[1]["trace"][0]["word"])
        for r in results:
            self.assertEqual(r["outputs"],["42"])
