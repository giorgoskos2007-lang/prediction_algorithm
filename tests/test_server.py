import json
import threading
import time
import unittest
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from the_eye import history, server, stress, training

SETTINGS = dict(size=500, seeds=2, first_seed=101, scenario="all", protect=True)


class WebTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "db"
        self.http = server.create_server(self.path, 0)
        self.thread = threading.Thread(target=self.http.serve_forever, args=(0.03,))
        self.thread.start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(self.thread.join)
        self.addCleanup(self.http.shutdown)
        quiet = patch.object(server.Handler, "log_message")
        quiet.start()
        self.addCleanup(quiet.stop)

    def call(self, url, data=None, code=200, **headers):
        host, port = self.http.server_address
        c = HTTPConnection(host, port, timeout=5)
        defaults = {"Origin": f"http://{host}:{port}", "Content-Type": "application/json"}
        c.request("GET" if data is None else "POST", url,
                  None if data is None else json.dumps(data), defaults | headers)
        response = c.getresponse()
        body = response.read()
        c.close()
        self.assertEqual(response.status, code, body[:100])
        return json.loads(body) if "json" in response.getheader("Content-Type") else body

    def wait(self, state="complete"):
        for _ in range(250):
            status = self.call("/api/job")
            if status["state"] == state:
                return status
            time.sleep(0.01)
        self.fail(status)

    def test_api_round_trip(self):
        self.assertIn(b"Forecast lab", self.call("/"))
        self.assertEqual(self.call("/api/runs"), [])
        self.assertEqual(len(self.call("/reference.json")["results"]), 6)
        self.call("/api/job", SETTINGS, 202)
        self.assertEqual(self.wait()["run"], 1)
        original = self.call("/api/runs/1")
        self.assertEqual(original, history.summary(history.load(self.path, 1)))
        self.call("/api/job", {"replay": 1}, 202)
        self.assertEqual(self.wait()["run"], 2)
        self.assertEqual(original["results"], self.call("/api/runs/2")["results"])
        self.assertEqual(self.call("/api/runs")[0]["parent"], 1)
        history.run(self.path, training.Plan(100, 2))
        self.call("/api/job", {"replay": 3}, 202)
        self.assertEqual(self.wait()["run"], 4)

    def test_fundamentals_exam(self):
        self.call("/api/job", SETTINGS | dict(size=100, scenario="exam", protect=False), 202)
        self.wait()
        report = self.call("/api/runs/1")
        self.assertEqual(len(report["results"]), 16)
        self.assertIn("transfer", report["overview"]["groups"])
        self.assertEqual(report["protocol"]["mode"], "fundamentals")
        self.call("/api/job", SETTINGS | dict(size=10000, seeds=50, scenario="exam"), 400)

    def test_event_search(self):
        self.call("/api/job", SETTINGS | dict(scenario="discover", protect=False), 202)
        self.wait()
        result = self.call("/api/runs/1")
        self.assertEqual(result["protocol"]["mode"], "undirected")
        self.assertIn("confirmed", result["results"]["noise-a"])
        self.assertNotIn("aggregation", result["protocol"])

    def test_cancel_before_save_and_prevent_overlap(self):
        started, release = threading.Event(), threading.Event()
        original = stress.evaluate

        def pause(bits):
            started.set()
            release.wait(5)
            return original(bits)

        with patch.object(stress, "evaluate", pause):
            job = self.call("/api/job", SETTINGS, 202)
            self.assertTrue(started.wait(2))
            self.call("/api/job", SETTINGS, 400)
            self.call("/api/cancel", {"job": 99}, 400)
            self.call("/api/cancel", {"job": job["job"]})
            release.set()
            self.wait("cancelled")
        self.assertEqual(self.call("/api/runs"), [])

    def test_local_only_and_limits(self):
        self.call("/api/runs", code=403, Host="outside.invalid")
        self.call("/api/job", SETTINGS, 403, Origin="http://outside.invalid")
        self.call("/api/job", SETTINGS, 403, **{"Content-Type": "text/plain"})
        self.call("/../README.md", code=404)
        for settings in (dict(size=True), dict(size=10005), dict(seeds=51),
                         dict(first_seed=10**10), dict(scenario="???"), dict(protect=1)):
            self.call("/api/job", SETTINGS | settings, 400)
        self.assertFalse(history.list_runs(self.path))
