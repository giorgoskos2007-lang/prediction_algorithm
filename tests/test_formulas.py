import json
from random import Random
import unittest
from unittest.mock import patch

from the_eye import formulas as f


class FormulaTests(unittest.TestCase):
    def setUp(self):
        self.bits = Random(8801).choices([0, 1], k=800)

    def test_invalid_language_and_data(self):
        for spec in ((), ("eval",), ("lag", 0), ("xor", 3, 3), ("lag", True),
                     ("lag", 17), ("majority", 2, 1), ("if", 3, 2, "1")):
            with self.assertRaises(ValueError):
                f.validate(spec)
        for bits in ([], [1]*4097, [None]*100, [False]*100):
            with self.assertRaises(ValueError):
                f.fit(bits)

    def test_training_isolated(self):
        _, a = f.fit(self.bits)
        _, b = f.fit(self.bits[:600]+[0]*200)
        for key in ("parents", "finalists"):
            self.assertEqual(a[key], b[key])
        self.assertEqual([(t["spec"], t["training"]) for t in a["trials"]],
                         [(t["spec"], t["training"]) for t in b["trials"]])
        self.assertEqual(json.loads(json.dumps(a)), a)

    def test_stopping(self):
        _, a = f.fit(self.bits)
        self.assertLessEqual(len(a["trials"]), 305)
        self.assertEqual(len(a["trials"]), len({tuple(t["spec"]) for t in a["trials"]}))
        self.assertEqual(a["stop"], "two generations complete")
        with patch.object(f, "LIMIT", 10), self.assertRaises(RuntimeError):
            f.fit(self.bits)

    def test_constant_by_hand(self):
        model, a = f.fit([1]*64)
        self.assertEqual(a["selected"], ["rate"])
        self.assertAlmostEqual(a["trials"][0]["validation"], (1/34)**2)
        self.assertAlmostEqual(model.predict(), 49/50)
        model.update(0)
        self.assertAlmostEqual(model.predict(), 49/51)
        with self.assertRaises(ValueError):
            model.update(2)

    def test_scalar_validation(self):
        _, a = f.fit(self.bits)
        for trial in a["trials"][::7]:
            spec = trial["spec"]
            def key(t):
                x = [self.bits[t-i] for i in spec[1:]]
                if spec[0] == "rate":
                    return 0
                if spec[0] == "majority":
                    return int(sum(x) >= 2)
                if spec[0] == "if":
                    return x[1] if x[0] else x[2]
                return sum(x) % 2

            table = [[1, 1], [1, 1]]
            for t in range(16, 600):
                table[key(t)][self.bits[t]] += 1
            probs = [b/(a+b) for a, b in table]
            expected = sum((probs[key(t)]-self.bits[t])**2 for t in range(600, 800))
            self.assertAlmostEqual(expected/200, trial["validation"])

    def test_online_parity(self):
        rng = Random(8802)
        bits = [1, 0]
        for _ in range(798):
            bits.append(bits[-1] ^ bits[-2] ^ int(rng.random() < .08))
        model, audit = f.fit(bits)
        self.assertEqual(audit["selected"], ["xor", 1, 2])
        for y in (1, 1, 0, 0, 1):
            self.assertEqual(int(model.predict() > .5), bits[-1] ^ bits[-2])
            bits.append(y)
            model.update(y)
