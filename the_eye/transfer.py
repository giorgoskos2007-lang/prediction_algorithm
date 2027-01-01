"""Conservative online reuse of a second forecaster's predictions.

Both forecasts must be available before observing the outcome. Fit the gate
on validation, then continue issuing predictions and updating it online.
No stream identity, source weights or split position is required.
"""

from math import sqrt


class Transfer:
    """Budget worst-case cumulative excess Brier loss over the full stream.

    A single budget spans validation and evaluation. The guarantee does not
    apply separately to a suffix. The evidence thresholds are heuristics,
    not significance tests. Gains compare the *unmixed* alternative to base.
    """

    BUDGET = 0.05
    DECAY = 0.98
    FAST = 0.80

    def __init__(self):
        self._pending = None
        self._count = 0
        self._mass = self._gain = self._fast_gain = self._exposure = 0.
        self._excess = 0.
        self._weight = 0.
        self._reason = "warmup"

    def _proposal(self, difference):
        if self._count < 8:
            return 0., "warmup"
        if difference == 0:
            return 0., "agreement"
        rms = sqrt(self._exposure / self._mass)
        if abs(difference) > max(.01, 4*rms):
            return 0., "unusual disagreement"
        if self._fast_gain <= 0:
            return 0., "recent loss"
        # Standardize by accumulated disagreement. Varying the outcome
        # changes each paired loss difference by 2*abs(transfer-base).
        evidence = self._gain / sqrt(self._exposure + 1e-6)
        if evidence <= .5:
            return 0., "weak evidence"
        return min(.5, .25*(evidence-.5)), "supported"

    def predict(self, base: float, transfer: float) -> float:
        if self._pending is not None:
            raise ValueError("update or skip the previous forecast first")
        if any(type(p) not in (int, float) or not 0 <= p <= 1 for p in (base, transfer)):
            raise ValueError("expected probabilities in [0, 1]")
        difference = transfer - base
        weight, reason = self._proposal(difference)
        if weight:
            # For an upward adjustment, y=0 maximizes excess loss. For a
            # downward adjustment use y=1. Solve 2*distance*x + x*x <= room
            # for the maximum absolute adjustment x, avoiding cancellation.
            distance = base if difference > 0 else 1-base
            room = max(0., self.BUDGET - self._excess)
            limit = room/(distance + sqrt(distance**2 + room)) if room else 0.
            if weight*abs(difference) > limit:
                weight = limit/abs(difference)
                reason = "budget"
        issued = base + weight*difference
        self._pending = (base, transfer, issued)
        self._weight, self._reason = weight, reason
        return issued

    def update(self, y: int) -> None:
        if self._pending is None or type(y) is not int or y not in (0, 1):
            raise ValueError("predict first, then supply one binary outcome")
        base, transfer, issued = self._pending
        self._pending = None
        gain = (base-y)**2 - (transfer-y)**2
        self._gain = self.DECAY*self._gain + gain
        self._fast_gain = self.FAST*self._fast_gain + gain
        self._mass = self.DECAY*self._mass + 1
        self._exposure = self.DECAY*self._exposure + (transfer-base)**2
        self._count += 1
        self._excess += (issued-y)**2 - (base-y)**2

    def skip(self) -> None:
        """Close a forecast with no observed outcome, leaving evidence unchanged."""
        if self._pending is None:
            raise ValueError("no pending forecast")
        self._pending = None

    def explain(self) -> dict:
        """Return the last decision and current evidence, without mutable state."""
        return dict(weight=self._weight, reason=self._reason, observations=self._count,
                    pending=self._pending is not None, gain=self._gain,
                    fast_gain=self._fast_gain, exposure=self._exposure,
                    excess=self._excess, budget=self.BUDGET)
