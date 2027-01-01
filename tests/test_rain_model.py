from datetime import date, timedelta
import unittest

from the_eye.rain_model import predict


class RainModelTests(unittest.TestCase):
    def test_empty_and_sparse(self):
        self.assertEqual(predict([], "2024-01-01"), .5)
        self.assertAlmostEqual(predict([("2024-01-01", 1)], "2024-01-02"), .75)

    def test_new_year_and_lags_by_hand(self):
        # Last event is wet. One step after wet we saw a dry day.
        # Two steps after wet we saw a wet day. All three are local.
        h = [("2023-12-29", 1), ("2023-12-30", 0), ("2023-12-31", 1)]
        rate = 2.5/4
        one = 24*rate/25
        two = (1 + 24*rate)/25
        self.assertAlmostEqual(predict(h, "2024-01-01"), 20*one/21)
        self.assertAlmostEqual(predict(h, "2024-01-02"), (1+20*two)/21)

    def test_window_across_leap_day(self):
        # March 1 to April 15 inclusive of the 45-day boundary.
        days = [date(2024, 2, 28)+timedelta(days=i) for i in range(47)]
        h = [(d.isoformat(), 0) for d in days]
        rate = .5/48
        global_rate = 24*rate/(46+24)
        self.assertAlmostEqual(predict(h, "2024-04-15"), 20*global_rate/(45+20))

    def test_gaps_duplicates_unavailable_and_invalid_labels(self):
        for history in [
            [("2020-01-01", 1), ("2020-01-03", 0)],
            [("2020-01-02", 1), ("2020-01-02", 0)],
            [("2020-01-04", 0)], [("2020-01-05", 0)], [("2020-01-01", 0)],
            [("2020-01-03", 2)], [("2020-01-03", True)],
        ]:
            with self.assertRaises(ValueError):
                predict(history, "2020-01-04")
