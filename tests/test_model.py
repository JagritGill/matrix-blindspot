import itertools
import json
import unittest

from matrix_blindspot import ManifestError, audit


def run(axes, exclude=(), observed=()):
    return audit(json.dumps({"axes": axes, "exclude": exclude, "observed": observed}).encode())


def represented(pair, row):
    return all(row.get(k) == v for k, v in pair.items())


class ModelTest(unittest.TestCase):
    def test_exhaustive_6560_three_axis_models(self):
        axes = {name: ["0", "1"] for name in "abc"}
        rows = [dict(zip("abc", vals, strict=True)) for vals in itertools.product("01", repeat=3)]
        pair_space = [
            {a: x, b: y} for a, b in itertools.combinations("abc", 2)
            for x, y in itertools.product("01", repeat=2)
        ]
        evaluated = 0
        for config in itertools.product(range(3), repeat=8):  # illegal, legal-unseen, seen
            if not any(config):
                continue
            illegal = [r for r, s in zip(rows, config, strict=True) if s == 0]
            legal = [r for r, s in zip(rows, config, strict=True) if s != 0]
            seen = [r for r, s in zip(rows, config, strict=True) if s == 2]
            missing, impossible = [], []
            for pair in pair_space:
                survivors = [r for r in legal if represented(pair, r)]
                if not survivors:
                    impossible.append(pair)
                elif not any(represented(pair, r) for r in seen):
                    missing.append({"pair": pair, "witness": survivors[0]})
            result = run(axes, illegal, seen)
            for key, items in (("missing_pairs", missing), ("infeasible_pairs", impossible)):
                self.assertEqual(sorted(map(str, result[key])), sorted(map(str, items)))
            self.assertEqual((result["legal_rows"], result["observed_rows"]), (len(legal), len(seen)))
            self.assertEqual(result["complete"], not missing)
            self.assertEqual(result["covered_pairs"], len(pair_space) - len(missing) - len(impossible))
            if missing:
                counts = [sum(represented(m["pair"], r) for m in missing) for r in legal]
                self.assertEqual(result["next_row"],
                                 {"row": legal[counts.index(max(counts))], "newly_covered_pairs": max(counts)})
            else:
                self.assertIsNone(result["next_row"])
            evaluated += 1
        self.assertEqual(evaluated, 6560)

    def test_partial_constraints_invalidate_a_pair_indirectly(self):
        axes = {k: ["0", "1"] for k in "abc"}
        excludes = [{"a": "0", "c": "0"}, {"b": "1", "c": "1"}]
        report = run(axes, excludes)
        self.assertIn({"a": "0", "b": "1"}, report["infeasible_pairs"])
        self.assertNotIn({"a": "0", "b": "0"}, report["infeasible_pairs"])

    def test_lexicographic_witness_stable_across_input_order(self):
        row = {"b": "1", "a": "1"}
        original = run({"b": ["1", "0"], "a": ["1", "0"]}, observed=[row, row])
        self.assertEqual(original, run({"a": ["0", "1"], "b": ["0", "1"]}, observed=[row, row]))
        self.assertEqual((original["legal_rows"], original["observed_rows"], original["duplicate_observations"]), (4, 1, 1))
        self.assertEqual(original["next_row"], {"row": {"a": "0", "b": "0"}, "newly_covered_pairs": 1})

    def test_bounds_and_malformed_manifests(self):
        for raw in (b"\xff", b"{}", b"[]", b'{"axes":1,"axes":2}', b" " * 262_145,
                    b"[" * 6000 + b"]" * 6000):
            with self.assertRaises(ManifestError):
                audit(raw)
        for axes in ({"a": ["x"]}, {"a": [], "b": ["x"]}, {"a": ["x", "x"], "b": ["x"]},
                     {"a": [1], "b": ["x"]}, {"a?": ["x"], "b": ["x"]},
                     {name: list("12345678") for name in "abcde"}):
            with self.assertRaises(ManifestError):
                run(axes)

    def test_invalid_partial_missing_or_illegal_observation(self):
        axes = {"a": ["x"], "b": ["x", "y"]}
        cases = [([{}], []), ([{"z": "x"}], []), ([{"a": "x"}], []),
                 ([], [{"a": "x"}]), ([], [{"a": "x", "b": "z"}]),
                 ([{"b": "y"}], [{"a": "x", "b": "y"}]), ([{"b": "y"}] * 129, [])]
        for excludes, observed in cases:
            with self.subTest(excludes=excludes, observed=observed), self.assertRaises(ManifestError):
                run(axes, excludes, observed)

    def test_exact_cartesian_bound(self):
        report = run({key: list("12345678") for key in "abcd"})
        self.assertEqual((report["legal_rows"], report["feasible_pairs"]), (4096, 384))
        self.assertEqual(report["next_row"]["newly_covered_pairs"], 6)
