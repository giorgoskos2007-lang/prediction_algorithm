import unittest

from the_eye import weather_view as view


class WeatherViewTests(unittest.TestCase):
    def setUp(self):
        block = dict(first="2015-01-31", last="2015-02-01", outcomes=[0, 1],
                     forecasts={"seasonal": [.25, .75], "month": [.5, .5]})
        bins = [dict(lower=.5, predicted=.5, observed=.5, count=2, sparse=True)]
        methods = dict(seasonal=dict(brier=.0625, log_loss=.29, calibration=[]),
                       month=dict(brier=.25, log_loss=.69, calibration=bins))
        self.data = dict(version="<script>", sha256="test", blocks=[block],
                         report=dict(count=2, events=1, methods=methods))

    def test_calendar_and_safety(self):
        page = view.render(self.data)
        self.assertIn("2015-01-31", page)
        self.assertIn("2015-02-01", page)
        self.assertEqual(page.count("<details>"), 2)
        self.assertIn("75.00%", page)
        self.assertIn("Sparse", page)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)

    def test_bad_score(self):
        self.data["report"]["methods"]["month"]["brier"] = .1
        with self.assertRaises(ValueError):
            view.render(self.data)

    def test_wrong_range(self):
        self.data["blocks"][0]["last"] = "2015-03-01"
        with self.assertRaises(ValueError):
            view.render(self.data)

    def test_missing_forecast(self):
        self.data["blocks"][0]["forecasts"]["seasonal"].pop()
        with self.assertRaises(ValueError):
            view.render(self.data)
