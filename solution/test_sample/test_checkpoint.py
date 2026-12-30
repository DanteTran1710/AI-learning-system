"""Tests for the checkpoints and idempotency keys (AG09) of issue_solver.py.

A crash is simulated at every checkpoint. A fake model and temporary files are used: no key,
no network, no cost.

Run: uv run --no-project solution/test_sample/test_checkpoint.py
"""

import sys
import tempfile
import unittest
from contextlib import closing
from dataclasses import asdict
from pathlib import Path

# The program is in another folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resource"))

from checkpoint import Run, RunError
from issue_solver import Limits, Result, hand_over, solve
from memory import Memory
from test_issue_solver import ASK, OFF, approve, final, look, plan, reply, step, use


class Crash(BaseException):
    """Not an Exception, so that no code can catch it: like a killed process."""


class CrashingRun(Run):
    """Crashes at one checkpoint, before or after it is written."""

    crash_at, before, count = 0, True, 0

    def save(self, state):
        self.count += 1
        if self.count == self.crash_at and self.before:
            raise Crash
        super().save(state)
        if self.count == self.crash_at:
            raise Crash


# One model reply for each step. The replies have every kind of tool call.
REPLIES = [
    reply(use("look", text="a"), use("look", text="c")),
    plan(step("a", "missing")),
    plan(step("b"), step("a", id="s2")),
    reply(
        use("save_memory", key="b-works", fact="B works.", quote="result b"),
        use("save_memory", key="a-works", fact="A works.", quote="result a"),
    ),
    final(evidence=["invented quote"]),
    final(),
]


class CheckpointCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.memory = Memory("ann", self.folder / "memory.db")
        self.model_calls = 0

    def model(self, messages, **_):
        """Chooses the reply from the conversation, so it needs no memory of its own."""
        self.model_calls += 1
        return REPLIES[len(messages) // 2]

    def go(self, run, model=None):
        with closing(run):
            tools, limits = {"look": look}, Limits(**OFF)
            return solve("error", model or self.model, approve, tools, limits, self.memory, run=run)

    def start(self, kind=Run):
        return kind.start({"version": "v1"}, self.folder / "runs")

    def resume(self, run, version="v1"):
        return Run.resume(run.id, version, self.folder / "runs")

    def crash(self, at, before=True):
        run = self.start(CrashingRun)
        run.crash_at, run.before = at, before
        with self.assertRaises(Crash):
            self.go(run)
        return run


class ResumeTests(CheckpointCase):
    def test_crash_at_every_checkpoint_gives_the_same_result(self):
        normal = self.start(CrashingRun)
        expected = asdict(self.go(normal))
        self.assertEqual(expected["exit"], "finished")
        self.assertGreater(normal.count, 10)
        paid = self.model_calls
        for at in range(1, normal.count + 1):
            for before in (True, False):
                with self.subTest(checkpoint=at, before=before):
                    self.model_calls = 0
                    self.memory = Memory("ann", self.folder / f"memory-{at}-{before}.db")
                    run = self.crash(at, before)
                    if at == 1 and before:
                        continue  # nothing was saved yet, see test_crash_before_the_first_checkpoint
                    result = asdict(self.go(self.resume(run)))
                    for data in (result, expected):
                        data["seconds"] = 0
                    self.assertEqual(result, expected)
                    self.assertEqual({fact.key for fact in self.memory.facts()}, {"a-works", "b-works"})
                    # Only a reply that was not saved yet is paid again.
                    self.assertLessEqual(self.model_calls, paid + (1 if before else 0))

    def test_crash_before_the_first_checkpoint(self):
        run = self.crash(1)
        self.assertEqual(self.go(self.resume(run)).exit, "finished")

    def test_finished_run_does_nothing_again(self):
        run = self.start()
        first = self.go(run)
        self.model_calls = 0
        self.assertEqual(asdict(self.go(self.resume(run))), asdict(first))
        self.assertEqual(self.model_calls, 0)

    def test_limits_continue_after_a_resume(self):
        now = [0.0]

        def slow(messages, **_):
            now[0] += 60
            return reply(use("look", text=str(now[0])))

        run = self.start(CrashingRun)
        run.crash_at = 5
        args = "error", slow, approve, {"look": look}, Limits(**{**OFF, "seconds": 200})
        with closing(run), self.assertRaises(Crash):
            solve(*args, clock=lambda: now[0], run=run)
        now[0] = 5_000.0  # the time between the crash and the resume does not count
        with closing(self.resume(run)) as again:
            result = solve(*args, clock=lambda: now[0], run=again)
        self.assertEqual((result.exit, result.steps, result.seconds), ("time_limit", 4, 240))


class SideEffectTests(CheckpointCase):
    def save_and_crash(self):
        """Crash after the first fact is saved, but before the checkpoint knows about it."""
        for at in range(1, 30):
            self.memory = Memory("ann", self.folder / f"effect-{at}.db")
            run = self.crash(at)
            if self.memory.facts():
                return run
        self.fail("no crash after the side effect")

    def test_resumed_run_does_not_save_a_fact_again(self):
        run = self.save_and_crash()
        # Another run saves a newer fact. Repeating the old save would destroy it.
        self.memory.save("b-works", "B does not work any more.", "newer run")
        self.assertEqual(self.go(self.resume(run)).exit, "finished")
        facts = {fact.key: fact.fact for fact in self.memory.facts()}
        self.assertEqual(facts, {"b-works": "B does not work any more.", "a-works": "A works."})

    def test_same_key_works_once_and_another_key_works_again(self):
        self.assertEqual(self.memory.save("a", "one", "source", once="run1:4.1"), "Saved a.")
        self.assertEqual(self.memory.save("a", "two", "source", once="run1:4.1"), "Saved a.")
        self.assertEqual(self.memory.facts()[0].fact, "one")
        self.assertEqual(self.memory.save("a", "two", "source", once="run2:4.1"), "Updated a.")
        self.assertEqual(self.memory.facts()[0].fact, "two")

    def test_key_has_run_id_and_step(self):
        with closing(self.start()) as run:
            self.assertEqual(run.key("4.1"), f"{run.id}:4.1")

    def test_issue_file_is_written_once(self):
        file = hand_over("error", Result("escalate", "first"), "run-1", self.folder)
        file.write_text("changed by a person", encoding="utf-8")
        self.assertEqual(hand_over("error", Result("escalate", "second"), "run-1", self.folder), file)
        self.assertEqual(file.read_text(encoding="utf-8"), "changed by a person")
        self.assertEqual(list(self.folder.glob("*.tmp")), [])


class RunTests(CheckpointCase):
    def test_active_run_cannot_be_resumed(self):
        with closing(self.start()) as run, self.assertRaisesRegex(RunError, "still active"):
            self.resume(run)

    def test_wrong_runs_are_refused(self):
        run = self.start()
        run.close()
        with self.assertRaisesRegex(RunError, "another version"):
            self.resume(run, version="v2")
        for run_id in ("missing", "../secret", ""):
            with self.subTest(run_id), self.assertRaises(RunError):
                Run.resume(run_id, "v1", self.folder / "runs")
        self.resume(run).close()  # a refused resume does not keep the lock

    def test_escalated_run_keeps_its_exit(self):
        run = self.start()
        self.assertEqual(self.go(run, lambda messages, **_: ASK).exit, "escalate")
        self.assertEqual(self.go(self.resume(run)).exit, "escalate")


if __name__ == "__main__":
    unittest.main()
