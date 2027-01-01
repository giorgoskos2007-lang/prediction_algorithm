"""Binary context-tree weighting using a fixed zero-padded initial history."""

from math import exp, log, log1p


def log_add(a, b):
    return max(a, b) + log1p(exp(-abs(a-b)))


class Node:
    def __init__(self):
        self.counts = [0, 0]
        self.local = self.mixture = 0.
        self.child = {}

    def extend(self, history, depth, bit, commit):
        local = self.local + log((self.counts[bit]+.5)/(sum(self.counts)+1))
        if depth:
            branch = history & 1
            active = self.child.get(branch)
            if active is None:
                active = Node()
                if commit:
                    self.child[branch] = active
            other = self.child.get(1-branch)
            split = active.extend(history >> 1, depth-1, bit, commit)
            if other is not None:
                split += other.mixture
            mixture = log_add(local, split) - log(2)
        else:
            mixture = local
        if commit:
            self.local, self.mixture = local, mixture
            self.counts[bit] += 1
        return mixture


class Tree:
    """Average over prunings of the depth-D tree with Jeffreys leaf priors."""

    def __init__(self, depth=10):
        if type(depth) is not int or not 0 <= depth <= 16:
            raise ValueError("depth must be an integer from zero through 16")
        self.root = Node()
        self.depth = depth
        self.history = 0

    def predict(self):
        log_one = self.root.extend(self.history, self.depth, 1, False)
        log_zero = self.root.extend(self.history, self.depth, 0, False)
        return exp(log_one - log_add(log_zero, log_one))

    def update(self, bit):
        if type(bit) is not int or bit not in (0, 1):
            raise ValueError("expected binary integer")
        self.root.extend(self.history, self.depth, bit, True)
        self.history = ((self.history << 1) | bit) & ((1 << self.depth)-1)
