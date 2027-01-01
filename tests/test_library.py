import json
import unittest

from the_eye import discovery, library


def bits(name, seed):
    return list(map(int, discovery.simulate(name, 800, seed)))


class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = library.build({n: bits(n, 3) for n in ("repeat", "xor", "delay")})

    def test_roundtrip_and_selection(self):
        bank = json.loads(json.dumps(self.bank, allow_nan=False))
        for name, rule in (("repeat", [1]), ("xor", [1, 2]), ("delay", [7])):
            model, audit = library.fit(bits(name, 10), bank)
            self.assertEqual(audit["selected"], rule)
            self.assertEqual(json.loads(json.dumps(audit)), audit)
            self.assertTrue(0 < model.predict() < 1)
        self.assertEqual(bank, self.bank)

    def test_cutoff_precedes_deduplication(self):
        original = self.bank["records"][0]
        target = bits("delay", 10)
        before, audit = library.fit(target, self.bank)
        for t in (1, 2):
            later = dict(original, available=t, source="A", selected=[99])
            other = dict(self.bank, records=[later, *self.bank["records"]])
            after, check = library.fit(target, other)
            self.assertEqual(check, audit)
            self.assertEqual(after.predict(), before.predict())

    def test_copies(self):
        target = bits("delay", 10)
        other = bits("delay", 3)
        bank = library.build(dict(a=other, b=other[:600], c=target))
        _, audit = library.fit(target[:700], bank)
        self.assertEqual(audit["sources"], [dict(lags=[7], ids=["a"])])
        self.assertEqual(audit["excluded"], [dict(source="b", reason="duplicate"),
                                             dict(source="c", reason="target")])

    def test_harm_falls_back_to_local_rate(self):
        data = bits("repeat", 10)[:480] + [0, 1]*160
        model, audit = library.fit(data, self.bank)
        self.assertFalse(audit["accepted"])
        self.assertLess(audit["validation"]["gain"], 0.)
        local, _ = library.fit(data, library.build({}))
        for y in [0, 1, 0]:
            self.assertEqual(model.predict(), local.predict())
            model.update(y)
            local.update(y)

    def test_smoothed_counts(self):
        model, audit = library.fit([0]*100, library.build({}))
        self.assertEqual(model.predict(), .5/85)
        with self.assertRaises(ValueError):
            model.update(True)
        model.update(1)
        self.assertEqual(model.predict(), 1.5/86)
        self.assertFalse(audit["accepted"])

    def test_local_reestimation(self):
        data = bits("delay", 10)
        model, audit = library.fit(data, self.bank)
        self.assertEqual(audit["selected"], [7])
        for bit in [0, 1, 1, 1, 0, 1, 0, 0]:
            outcomes = [data[t] for t in range(16, len(data)) if data[t-7] == data[-7]]
            self.assertAlmostEqual(model.predict(), (sum(outcomes)+.5)/(len(outcomes)+1))
            model.update(bit)
            data.append(bit)
