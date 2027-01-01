"""Loopback-only local workspace. One bounded simulation at a time."""

import json
import logging
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread

from . import discovery, history, stress, training, worlds

STATIC = Path(__file__).with_name("web")
ASSETS = {"/icon.svg": ("icon.svg", "image/svg+xml"),
          "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css"), "/reference.json": ("reference.json", "application/json")}


class Cancelled(Exception):
    pass


class Runner:
    def __init__(self, path):
        self.path = path
        self.lock = Lock()
        self.status = {"state": "idle", "job": 0}

    def snapshot(self):
        with self.lock:
            return self.status.copy()

    def cancel(self, job):
        with self.lock:
            if self.status["job"] != job or self.status["state"] != "running":
                raise ValueError("This job is no longer running.")
            self.status.update(state="cancelling")
            return self.status.copy()

    def progress(self, done, total):
        with self.lock:
            if self.status["state"] == "cancelling":
                raise Cancelled
            self.status.update(done=done, total=total)
            if done == total:
                self.status.update(state="saving")

    def start(self, data):
        if set(data) == {"replay"} and type(data["replay"]) is int:
            parent = data["replay"]
            spec = history.load(self.path, parent)["protocol"]
            plan = training.Plan(**spec["plan"])
            scenarios = spec.get("scenarios", training.SCENARIOS)
            search = spec["mode"] == "undirected"
            exam = spec["mode"] == "fundamentals"
            protected = "aggregation" in spec
        else:
            parent = None
            if (set(data) != {"size", "seeds", "first_seed", "scenario", "protect"}
                    or any(type(data[k]) is not int for k in ("size", "seeds", "first_seed"))
                    or type(data["protect"]) is not bool
                    or data["scenario"] not in ("all", "discover", "exam", *stress.SCENARIOS)):
                raise ValueError("Invalid simulation settings.")
            plan = training.Plan(data["size"], data["seeds"], data["first_seed"])
            scenarios = stress.SCENARIOS if data["scenario"] == "all" else [data["scenario"]]
            search = data["scenario"] == "discover"
            exam = data["scenario"] == "exam"
            if search:
                scenarios = discovery.SCENARIOS
            if exam:
                scenarios = worlds.SCENARIOS
            protected = data["protect"]
        if exam and len(scenarios)*plan.seeds*plan.size > 1_280_000:
            raise ValueError("For exams over 1,280,000 observations use the terminal.")
        max_seeds = 200 if search and plan.size <= 1000 else 50
        if plan.seeds > max_seeds or plan.size > 10000 or plan.first_seed > 10**9:
            raise ValueError("For larger experiments use the terminal.")
        with self.lock:
            if self.status["state"] in ("running", "saving", "cancelling"):
                raise ValueError("An experiment is already running.")
            self.status = dict(state="running", job=self.status["job"] + 1,
                               done=0, total=len(scenarios)*plan.seeds)
            Thread(target=self.execute, args=(parent, plan, scenarios, protected, search, exam),
                   daemon=True).start()
            return self.status.copy()

    def execute(self, parent, plan, scenarios, protected, search, exam):
        try:
            if parent is not None:
                run = history.replay(self.path, parent, self.progress)
            elif exam:
                run = history.run_exam(self.path, plan, scenarios, progress=self.progress)
            elif search:
                run = history.discover(self.path, plan, progress=self.progress)
            else:
                run = history.run_stress(self.path, plan, scenarios, progress=self.progress,
                                         protected=protected)
            result = dict(state="complete", run=run)
        except Cancelled:
            result = dict(state="cancelled")
        except Exception as exc:
            logging.exception("Simulation failed")
            result = dict(state="failed", error=str(exc))
        with self.lock:
            self.status.update(result)


class Handler(BaseHTTPRequestHandler):
    def respond(self, value, code=200, mime="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def route(self):
        port = self.server.server_port
        if self.headers.get("Host") not in (f"127.0.0.1:{port}", f"localhost:{port}"):
            return self.respond({"error": "Local access only."}, 403)
        runner = self.server.runner
        try:
            if self.command == "POST":
                if (self.headers.get("Origin") != "http://" + self.headers["Host"]
                        or self.headers.get_content_type() != "application/json"):
                    return self.respond({"error": "Same-origin JSON required."}, 403)
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2048:
                    raise ValueError("Invalid request size.")
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError("Expected settings object.")
                if self.path == "/api/job":
                    return self.respond(runner.start(data), 202)
                if self.path == "/api/cancel":
                    return self.respond(runner.cancel(data.get("job")))
            elif self.path in ASSETS:
                file, mime = ASSETS[self.path]
                return self.respond((STATIC / file).read_bytes(), mime=mime)
            elif self.path == "/api/job":
                return self.respond(runner.snapshot())
            elif self.path == "/api/runs":
                return self.respond(history.catalog(runner.path))
            elif self.path.startswith("/api/runs/"):
                record = history.load(runner.path, int(self.path.removeprefix("/api/runs/")))
                return self.respond(history.summary(record))
            self.respond({"error": "Unknown route."}, 404)
        except (ValueError, OverflowError, RecursionError) as exc:
            self.respond({"error": str(exc)}, 400)
        except (OSError, sqlite3.Error):
            self.respond({"error": "Unable to access local files."}, 500)

    do_GET = do_POST = route


def create_server(path: Path, port: int):
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.runner = Runner(path)
    return server


def serve(path: Path, port: int):
    with create_server(path, port) as server:
        print(f"The Eye at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
