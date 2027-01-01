import unittest
from unittest.mock import patch

from the_eye import adaptation as a, research as r
from the_eye.learner import Learner


class ResearchTests(unittest.TestCase):
    def test_filter_by_hand(self):
        model = a.Regime(.2, .8, .1)
        model.update(1)
        # equal prior -> posterior .8 -> next high mass .74
        self.assertAlmostEqual(model.mass, .74)
        self.assertAlmostEqual(model.predict(), .644)
        repeat = a.Regime(.2, .8, .1, True)
        repeat.update(0)
        repeat.update(0)
        self.assertAlmostEqual(repeat.predict(), .356)

    def test_bounded_search(self):
        self.assertEqual(len(set(a.proposals())), 15)
        self.assertFalse(set(r.SEARCH) & set(r.FINAL))
        model = a.Challenger()
        ps = model.predict(.7)
        for choice in [(), ("unknown",), ("trend", "trend")]:
            with self.assertRaises(ValueError):
                model.mix(ps, choice)
        self.assertAlmostEqual(model.mix(ps, ("trend",)), .6)
        model.update(1, ps)
        self.assertAlmostEqual(sum(model.weights[("trend",)].values()), 1)

    def test_future_and_cutoff(self):
        bits, _ = r.simulate("hidden", 65)
        past = next(r.practice())
        future = dict(past, available=1, id="excluded", weights=[])
        def issue(data, bank):
            return list(a.forecast(data, a.proposals(), bank))
        original = issue(bits, [past])
        changed = issue(bits[:870]+[1-y for y in bits[870:]], [future, past])
        self.assertEqual(original[:71], changed[:71])
        self.assertEqual(original[0][2], [past["id"]])
        self.assertEqual(a.retrieve(bits[:400], [past], 0), (None, []))

    def test_missing_and_baseline(self):
        row = r.trial(("gaps", 44, [("trend",)], []))
        self.assertEqual(row["forecasts"]["base"], row["forecasts"]["gated"])
        self.assertFalse(row["accepted"])
        model = Learner()
        ps = []
        for t, bit in enumerate(row["bits"]):
            if bit is not None:
                if t >= 800:
                    ps.append(model.predict())
                model.update(bit)
        self.assertEqual(ps, row["forecasts"]["base"])
        self.assertTrue(0 < len(ps) < 200)

    def test_gate_uses_validation_only(self):
        bits, _ = r.simulate("decoy", 42)
        row = r.trial(("decoy", 42, [("trend",)], []))
        self.assertEqual(row["oracle"], [.5]*200)
        prior = {s["name"]: 1e-5 for s in a.SPECS["experts"]}
        prior["fair"] = 1
        with patch.object(a, "retrieve", return_value=(prior, ["fair"])):
            results = list(a.forecast(bits, [("trend",)], []))
        default, borrowed = Learner(), Learner(prior)
        gain = 0.
        for t, y in enumerate(bits[:800]):
            if t >= 400:
                gain += (default.predict()-y)**2 - (borrowed.predict()-y)**2
            default.update(y)
            borrowed.update(y)
        key = "transfer" if gain > 0 else "base"
        for _, ps, _, accepted in results:
            self.assertEqual(accepted, gain > 0)
            self.assertEqual(ps["gated"], ps[key])

    def test_simulations(self):
        for name in r.EXTRA:
            bits, truth = r.simulate(name, 74)
            self.assertEqual((bits, truth), r.simulate(name, 74))
            self.assertEqual(len(bits), len(truth))
            self.assertTrue(all(0 <= p <= 1 for p in truth))


class FollowupTests(unittest.TestCase):
    def test_blend_likelihood(self):
        from the_eye.followup import Blend
        blend = Blend([.9, .1])
        self.assertAlmostEqual(blend.predict([.2, .8]), .26)
        blend.update([.2, .8], 1)
        self.assertAlmostEqual(blend.weights[1], .08/.26)
        with self.assertRaises(ValueError):
            blend.predict([.2])

    def test_cycle(self):
        from the_eye.followup import Cycle
        cycle = Cycle()
        self.assertAlmostEqual(cycle.predict(), .5)
        cycle.update(1)
        self.assertGreater(cycle.predict(), .5)
        for _ in range(120):
            cycle.update(None)
        self.assertAlmostEqual(sum(map(sum, cycle.weights)), 1)
        self.assertEqual(cycle.t, 121)

    def test_followup_prefix(self):
        from the_eye import followup
        self.assertFalse(set(followup.SEEDS) & (set(r.FINAL) | set(r.SEARCH)))
        job = ("drift", 55, [])
        first = followup.trial(job)
        bits, truth = r.simulate(*job[:2])
        with patch.object(r, "simulate", return_value=(bits[:900]+[0]*100, truth)):
            second = followup.trial(job)
        for k, ps in first["forecasts"].items():
            self.assertEqual(ps[:101], second["forecasts"][k][:101])
