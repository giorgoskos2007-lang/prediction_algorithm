"""Small analytical examples and chronological checks for online learning."""

import json
import math
import unittest

from the_eye.learner import Learner, SPECS


def run(bits, prior=None):
    learner = Learner(prior)
    predictions = []
    for y in bits:
        predictions.append(learner.predict())
        learner.update(int(y))
    return learner, predictions


def details(model):
    return {entry["name"]: entry for entry in model.explain()["experts"]}


class LearnerTests(unittest.TestCase):
    def test_smoothing_phase_context_and_match(self):
        model, predictions = run("11")
        self.assertEqual(predictions[0], 0.5)
        experts = details(model)
        self.assertAlmostEqual(experts["rate"]["probability"], 2.5/3)
        self.assertEqual(experts["context-1"]["probability"], 0.75)
        self.assertEqual(experts["phase-2"]["probability"], 0.75)
        self.assertEqual(experts["phase-3"]["probability"], 0.5)
        self.assertEqual(experts["match-1"]["probability"], 0.75)
        self.assertEqual(experts["match-2"]["count"], 0)
        self.assertFalse(experts["match-3"]["ready"])
        # First bit has weight 0.9 and second bit weight 1.
        self.assertAlmostEqual(experts["recent-0-0.9"]["probability"], 2.4/2.9)
        self.assertEqual(experts["recent-1-0.9"]["count"], 1)
        # 0 XOR 1 = 1 agrees with the third bit, 1 XOR 1 = 0 for the next.
        model, _ = run("011")
        self.assertEqual(details(model)["match-1^2"]["probability"], 0.25)

    def test_bayes_rate_and_filter_transitions(self):
        # Uniform grid k/16 for k from 1 to 15. After seeing a one, E[p]
        # equals (sum k^2)/(16 sum k) = 1240/(16*120).
        posterior_mean = 1240 / (16 * 120)
        reset = 0.99 * posterior_mean + 0.01 * 0.5
        reflect = (15/16) * posterior_mean + (1/16) * (1 - posterior_mean)
        model, _ = run("1")
        e = details(model)
        self.assertAlmostEqual(e["jump"]["probability"], reset)
        self.assertAlmostEqual(e["reverse"]["probability"], reflect)
        self.assertEqual(e["jump-match"]["probability"], 0.5)
        model, _ = run("00")
        self.assertAlmostEqual(details(model)["jump-match"]["probability"], 1 - reset)
        model, _ = run("01")
        self.assertAlmostEqual(details(model)["jump-match"]["probability"], 1 - reset)

    def test_mixture_and_custom_prior(self):
        specs = SPECS["experts"]
        self.assertEqual(json.loads(json.dumps(SPECS)), SPECS)
        self.assertEqual(math.fsum(s["mass"] for s in specs), 1)
        self.assertEqual(len({s["name"] for s in specs}), len(specs))
        prior = {s["name"]: (100 if s["name"] == "rate" else 1) for s in reversed(specs)}
        model = Learner(json.loads(json.dumps(prior)))
        model.update(1)
        before = details(model)
        self.assertAlmostEqual(before["rate"]["weight"], 100 / sum(prior.values()))
        self.assertAlmostEqual(math.fsum(x["contribution"] for x in before.values()),
                               model.predict())
        evidence = model.predict()
        model.update(1)
        for name, expert in details(model).items():
            posterior = before[name]["probability"] * before[name]["weight"] / evidence
            expected = 0.9995 * posterior + 0.0005 * prior[name] / sum(prior.values())
            self.assertAlmostEqual(expert["weight"], expected)

    def test_invalid_prior_and_invalid_observation(self):
        p = {s["name"]: 1 for s in SPECS["experts"]}
        for bad in ([], {}, p | {"oops": 1}, *[p | {"rate": v} for v in
                    (0, -1, True, "1", math.nan, math.inf, 1e-323, 10**400)]):
            with self.assertRaises(ValueError):
                Learner(bad)
        model = Learner()
        before = model.explain()
        for bad in (-1, 2, "0", 0.0, False, None):
            with self.assertRaises(ValueError):
                model.update(bad)
        self.assertEqual(before, model.explain())

    def test_predictions_are_repeatable_and_causal(self):
        bits = "011010001110100001101011101"
        complement = str.maketrans("01", "10")
        model, predictions = run(bits)
        for i in range(len(bits)):
            _, changed = run(bits[:i] + bits[i:].translate(complement))
            self.assertEqual(predictions[:i+1], changed[:i+1])
        snapshot = model.explain()
        self.assertEqual(json.loads(json.dumps(snapshot, allow_nan=False)), snapshot)
        self.assertEqual(snapshot["observations"], len(bits))
        expected = model.predict()
        details(model)["jump"]["rate_distribution"].clear()
        self.assertEqual([model.predict() for _ in range(3)], [expected] * 3)
        self.assertEqual(snapshot, model.explain())
        _, mirrored = run(bits.translate(complement))
        for p, q in zip(predictions, mirrored, strict=True):
            self.assertAlmostEqual(p + q, 1)

    def test_log_loss_bound_on_a_suffix(self):
        model, _ = run("011001" * 8)
        start = details(model)
        costs = dict.fromkeys(start, 0)
        loss = 0
        suffix = "1" * 24 + "0011" * 15 + "0" * 29
        for bit in map(int, suffix):
            p = model.predict()
            loss -= math.log(p if bit else 1 - p)
            for name, expert in details(model).items():
                q = expert["probability"]
                costs[name] -= math.log(q if bit else 1 - q)
            model.update(bit)
        for name, cost in costs.items():
            bound = -math.log(start[name]["weight"]) - (len(suffix)-1) * math.log(0.9995)
            self.assertLessEqual(loss - cost, bound + 1e-10)

    def test_long_runs_and_recovery(self):
        model, predictions = run("0"*3000 + "1"*3000 + "01"*1500)
        self.assertTrue(all(0 < p < 1 and math.isfinite(p) for p in predictions))
        self.assertLess(predictions[2999], 0.01)
        self.assertGreater(predictions[5999], 0.99)
        self.assertGreater(predictions[-1], 0.95)
        self.assertAlmostEqual(sum(e["weight"] for e in details(model).values()), 1)
        self.assertLess(model.history, 2**16)
