"""Independent checks for the finite experiment runner and online portfolio."""

from concurrent.futures import Future
import json
from math import fsum, log
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from the_eye import arena, expedition, library, research, rounds


class ImmediatePool:
    """Replace process scheduling only. Exercise real locking and checkpoint I/O."""

    def __init__(self, workers):
        self.workers = workers

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def submit(self, fn, job):
        result = Future()
        try:
            result.set_result(fn(job))
        except Exception as exc:
            result.set_exception(exc)
        return result


class ExpeditionAudit(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.jobs = []
        self.after = None
        self.snapshot = {"practice": [], "bank": library.build({})}
        self.enterContext(patch.object(expedition, "knowledge", return_value=self.snapshot))
        self.enterContext(patch.object(expedition, "SEEDS", range(3)))
        self.enterContext(patch.object(rounds, "TASKS", ("noise",)))
        self.enterContext(patch.object(expedition, "ProcessPoolExecutor", ImmediatePool))
        self.enterContext(patch.object(expedition, "trial", self.worker))

    def worker(self, job):
        name, seed, snapshot = job
        self.assertEqual(snapshot, self.snapshot)
        self.jobs.append(seed)
        if self.after:
            self.after(seed)
        return dict(name=name, seed=seed)

    def test_budget_resume_and_complete_noop(self):
        self.assertEqual(expedition.run(self.folder, 1, 60), "budget")
        self.assertEqual(self.jobs, [0])
        self.assertEqual(expedition.run(self.folder, 2, 60), "complete")
        self.assertEqual(expedition.run(self.folder, 3, 60), "complete")
        self.assertEqual(self.jobs, [0, 1, 2])

    def test_cancel_is_permanent_even_after_marker_removed(self):
        marker = self.folder/"CANCEL"
        marker.touch()
        self.assertEqual(expedition.run(self.folder, 3, 60), "cancelled")
        marker.unlink()
        self.assertEqual(expedition.run(self.folder, 3, 60), "cancelled")
        self.assertFalse(self.jobs)

    def test_pause_between_batches_and_resume(self):
        marker = self.folder/"PAUSE"
        self.after = lambda seed: marker.touch()
        self.assertEqual(expedition.run(self.folder, 3, 60), "paused")
        self.assertEqual(self.jobs, [0, 1])
        self.after = None
        marker.unlink()
        self.assertEqual(expedition.run(self.folder, 3, 60), "complete")
        self.assertEqual(self.jobs, [0, 1, 2])

    def test_deadline_between_batches(self):
        with patch.object(expedition.time, "monotonic",
                          side_effect=lambda: 70. if self.jobs else 10.):
            self.assertEqual(expedition.run(self.folder, 3, 60), "deadline")
        self.assertEqual(self.jobs, [0, 1])
        for budget, seconds in [(0, 1), (1, 0), (1, 86401), (1, float("nan"))]:
            with self.assertRaises(ValueError):
                expedition.run(self.folder, budget, seconds)

    def test_changed_plan_snapshot_and_misplaced_checkpoint(self):
        self.assertEqual(expedition.run(self.folder, 1, 60), "budget")
        with patch.object(expedition, "SEEDS", range(4)), self.assertRaises(ValueError):
            expedition.run(self.folder, 1, 60)
        with patch.object(expedition, "knowledge", return_value={}), self.assertRaises(ValueError):
            expedition.run(self.folder, 1, 60)
        rounds.save(self.folder/"noise-0.trial", dict(name="noise", seed=1))
        with self.assertRaises(ValueError):
            expedition.run(self.folder, 1, 60)
        self.assertEqual(self.jobs, [0])

    def test_failure_logs_then_retries_only_missing_jobs(self):
        def fail(seed):
            if seed == 1:
                raise RuntimeError("controlled failure")

        self.after = fail
        with self.assertRaisesRegex(RuntimeError, "controlled failure"):
            expedition.run(self.folder, 3, 60)
        failure = json.loads((self.folder/"failures.jsonl").read_text())
        self.assertEqual((failure["name"], failure["seed"]), ("noise", 1))
        self.assertIn("controlled failure", failure["error"])
        self.assertFalse((self.folder/"noise-1.trial").exists())
        self.after = None
        self.assertEqual(expedition.run(self.folder, 3, 60), "complete")
        self.assertEqual(self.jobs, [0, 1, 1, 2])

    def test_cancel_during_final_batch_is_recorded(self):
        marker = self.folder/"CANCEL"
        self.after = lambda seed: marker.touch() if seed == 2 else None
        self.assertEqual(expedition.run(self.folder, 3, 60), "cancelled")
        marker.unlink()
        self.assertEqual(expedition.run(self.folder, 3, 60), "cancelled")

    def test_failed_first_worker_preserves_second_checkpoint(self):
        def fail(seed):
            if seed == 0:
                raise RuntimeError("first worker failed")

        self.after = fail
        with self.assertRaisesRegex(RuntimeError, "first worker failed"):
            expedition.run(self.folder, 3, 60)
        self.assertTrue((self.folder/"noise-1.trial").exists())
        self.after = None
        self.assertEqual(expedition.run(self.folder, 3, 60), "complete")
        self.assertEqual(self.jobs, [0, 1, 0, 2])

    def test_missing_knowledge_aborts_resume(self):
        self.assertEqual(expedition.run(self.folder, 1, 60), "budget")
        (self.folder/"knowledge.record").unlink()
        with self.assertRaises(ValueError):
            expedition.run(self.folder, 1, 60)
        self.assertEqual(self.jobs, [0])

    def test_exclusive_writer(self):
        with expedition.locked(self.folder), self.assertRaises(BlockingIOError):
            expedition.run(self.folder, 1, 60)
        self.assertFalse(self.jobs)


class ArenaAudit(unittest.TestCase):
    def test_comparator_preserved_and_no_future_influence(self):
        bits, _ = research.simulate("gaps", 37)
        practice = [next(research.practice())]
        bank = library.build({"example": research.simulate("repeat", 38)[0]})
        actual = arena.evaluate(bits, practice, bank)
        old = rounds.trial(("gaps", 37, practice))
        self.assertEqual(old["indices"], actual["indices"])
        for key in ("combined", "base"):
            self.assertEqual(old["forecasts"][key], actual["forecasts"][key])
        stop = 53
        t = actual["indices"][stop]
        changed = bits[:t] + [None if y is None else 1-y for y in bits[t:]]
        other = arena.evaluate(changed, practice, bank)
        for key in ("search", "retrieval"):
            self.assertEqual(actual[key], other[key])
        self.assertEqual(actual["trace"][:stop+1], other["trace"][:stop+1])
        for key, series in actual["forecasts"].items():
            self.assertEqual(series[:stop+1], other["forecasts"][key][:stop+1])
            self.assertTrue(all(0 <= p <= 1 for p in series))

    def test_portfolio_budget_every_prefix(self):
        # With learning rate 2, binary Brier aggregation limits excess loss
        # relative to each path j to -log(initial_mass_j)/2 at every time.
        model = arena.Portfolio(arena.PRIOR)
        losses = dict.fromkeys(arena.PRIOR, 0.)
        cumulative = 0.
        for t in range(200):
            predictions = dict(combined=0., tree=1., formula=.5, library=(t % 9)/8)
            issued = model.predict(predictions)
            self.assertTrue(0 <= issued <= 1)
            y = int(t < 80 or (t >= 140 and issued < .5))
            model.update(predictions, y)
            self.assertAlmostEqual(fsum(model.mass.values()), 1)
            cumulative += (issued-y)**2
            for name, p in predictions.items():
                losses[name] += (p-y)**2
                self.assertLessEqual(cumulative-losses[name], -log(arena.PRIOR[name])/2+1e-10)
