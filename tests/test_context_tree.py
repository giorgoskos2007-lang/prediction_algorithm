from itertools import product
import unittest

from the_eye.context_tree import Tree


class TreeTests(unittest.TestCase):
    def test_depth_zero(self):
        model = Tree(0)
        self.assertAlmostEqual(model.predict(), .5)
        model.update(1)
        self.assertAlmostEqual(model.predict(), .75)
        model.update(0)
        self.assertAlmostEqual(model.predict(), .5)
        with self.assertRaises(ValueError):
            Tree(17)
        with self.assertRaises(ValueError):
            model.update(True)

    def test_depth_one_against_explicit_mixture(self):
        for bits in product(range(2), repeat=6):
            tree = Tree(1)
            masses = [1., 1.]
            counts = [[.5, .5] for _ in range(3)]
            last = 0
            for y in bits:
                rates = [counts[i][1]/sum(counts[i]) for i in (0, last+1)]
                expected = sum(a*b for a, b in zip(masses, rates))/sum(masses)
                self.assertAlmostEqual(tree.predict(), expected)
                self.assertAlmostEqual(tree.predict(), expected)
                for i, p in enumerate(rates):
                    masses[i] *= p if y else 1-p
                counts[0][y] += 1
                counts[1+last][y] += 1
                tree.update(y)
                last = y

    def test_long_stream(self):
        model = Tree()
        for i in range(4000):
            model.update(i%2)
        self.assertLess(model.predict(), .01)
