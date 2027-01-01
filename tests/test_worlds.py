import itertools
import unittest
from random import Random

from the_eye import worlds


def exact_hidden_probability(scenario, history):
    """Enumerate all latent paths independently of the generator's filtering."""
    joint = [0.0, 0.0]
    for path in itertools.product((0, 1), repeat=len(history)+1):
        for final in (0, 1):
            values = [*map(int, history), final]
            mass = 1.0
            for t, (state, bit) in enumerate(zip(path, values, strict=True)):
                if scenario == "corrupted":
                    if t < 2:
                        mass *= 0.5
                    else:
                        mass *= 0.9 if state == path[t-2] ^ path[t-1] else 0.1
                    mass *= 0.9 if state == bit else 0.1
                    continue
                hazard = 0.04 if scenario == "hidden" else 0.01
                mass *= 0.5 if t == 0 else (hazard if state != path[t-1] else 1-hazard)
                if scenario == "hidden":
                    p = 0.7 if state else 0.1
                    mass *= p if bit else 1-p
                elif t == 0:
                    mass *= 0.5
                else:
                    mass *= 0.8 if (bit == values[t-1]) == state else 0.2
            joint[final] += mass
    return joint[1] / sum(joint)


class WorldTests(unittest.TestCase):
    def test_exact_conditional_probabilities(self):
        for name in ("irregular", "hidden", "corrupted"):
            for seed in range(100, 104):
                bits, rates = worlds.simulate(name, 7, seed)
                for i, rate in enumerate(rates):
                    self.assertAlmostEqual(rate, exact_hidden_probability(name, bits[:i]))

    def test_stream_identity_and_sampling(self):
        self.assertEqual(len(worlds.SCENARIOS), 16)
        for name in worlds.SCENARIOS:
            with self.subTest(name=name):
                bits, probs = worlds.simulate(name, 1000, 103)
                self.assertEqual(len(probs), 1000)
                self.assertTrue(all(0 < p < 1 for p in probs))
                rng = Random(f"worlds-v1/{name}/103")
                self.assertEqual(bits, "".join(str(int(rng.random() < p)) for p in probs))
                if name != "reversal":
                    self.assertEqual(worlds.simulate(name, 250, 103), (bits[:250], probs[:250]))

    def test_stationary_rules(self):
        for name, rate in (("noise", 0.5), ("biased", 0.73), ("rare", 0.01)):
            self.assertEqual(worlds.simulate(name, 20, 100)[1], [rate]*20)
        for name, lag, match in (("repeat", 1, 0.8), ("weak", 1, 0.54), ("delay", 7, 0.72),
                                 ("xor", 2, 0.8), ("interaction", 5, 0.8)):
            bits, probs = worlds.simulate(name, 100, 100)
            self.assertEqual(probs[:lag], [0.5]*lag)
            for i in range(lag, len(bits)):
                expected = bits[i-lag] == "1"
                if name == "xor":
                    expected = bits[i-1] != bits[i-2]
                elif name == "interaction" and bits[i-2] == "1":
                    expected = bits[i-1] == "1"
                self.assertAlmostEqual(probs[i], match if expected else 1-match)

    def test_change_points(self):
        for name, boundaries in (
            ("reversal", ((799, 0.8), (800, 0.2))),
            ("switch", ((199, 0.8), (200, 0.2), (400, 0.8))),
            ("return", ((95, 0.8), (96, 0.5), (192, 0.2), (288, 0.5), (384, 0.8))),
        ):
            bits, rates = worlds.simulate(name, 1000, 100)
            for i, repeat in boundaries:
                self.assertAlmostEqual(rates[i] if bits[i-1] == "1" else 1-rates[i], repeat)
        rates = worlds.simulate("drift", 401, 100)[1]
        self.assertEqual(rates[::100], [0.15, 0.5, 0.85, 0.5, 0.15])
        rates = worlds.simulate("seasonal", 21, 100)[1]
        self.assertEqual(rates, rates[:7]*3)
        self.assertEqual(len(set(rates)), 7)

    def test_invalid_inputs(self):
        for args in (("bad", 10, 100), ("xor", 0, 100), ("repeat", 0.5, 100),
                     ("drift", 3, -1), ("rare", 5, True)):
            with self.assertRaises(ValueError):
                worlds.simulate(*args)
