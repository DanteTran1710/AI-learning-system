"""Tests for the bounded fan-out (AG11) of fan_out.py.

Simulated workers are used: no key, no network, no cost.

Run: uv run --no-project solution/test_sample/test_fan_out.py
"""

import asyncio
import sys
import unittest
from pathlib import Path

# The program is in another folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resource"))

from fan_out import Limits, Note, Summary, Task, fan_out, synthesis

GOOD = Summary("Only the biller decides on a reversal.", ("C-07",))


def tasks(count):
    return [Task(f"P-{n:02}", f"Question {n}?") for n in range(1, count + 1)]


async def good(task, notes):
    return GOOD


class FanOut(unittest.IsolatedAsyncioTestCase):
    async def test_concurrency_cap(self):
        running = most = 0

        async def step(task, notes):
            nonlocal running, most
            running += 1
            most = max(most, running)
            await asyncio.sleep(0.01)
            running -= 1
            return GOOD if notes else Note("more")

        outcomes = await fan_out(tasks(8), step, Limits(concurrency=3))
        self.assertEqual(most, 3)
        self.assertEqual([o.status for o in outcomes], ["ok"] * 8)

    async def test_timeout_stops_only_the_slow_worker(self):
        stopped = []

        async def step(task, notes):
            if task.id == "P-01":
                try:
                    await asyncio.sleep(60)
                except asyncio.CancelledError:
                    stopped.append(task.id)
                    raise
            return GOOD

        outcomes = await fan_out(tasks(3), step, Limits(seconds=0.05))
        self.assertEqual([o.status for o in outcomes], ["timeout", "ok", "ok"])
        self.assertEqual(stopped, ["P-01"])

    async def test_waiting_for_a_place_does_not_use_the_time_limit(self):
        async def step(task, notes):
            await asyncio.sleep(0.1)
            return GOOD

        # The last worker waits about 0.4 seconds, longer than its own limit.
        outcomes = await fan_out(tasks(5), step, Limits(concurrency=1, seconds=0.3))
        self.assertEqual([o.status for o in outcomes], ["ok"] * 5)

    async def test_step_cap(self):
        calls = 0

        async def step(task, notes):
            nonlocal calls
            calls += 1
            return Note("more")

        [outcome] = await fan_out(tasks(1), step, Limits(steps=4))
        self.assertEqual((outcome.status, outcome.steps, calls), ("step_cap", 4, 4))

    async def test_error_does_not_stop_the_others(self):
        async def step(task, notes):
            if task.id == "P-02":
                raise ConnectionError("refused")
            return GOOD

        outcomes = await fan_out(tasks(3), step)
        self.assertEqual([o.status for o in outcomes], ["ok", "error", "ok"])
        self.assertIn("refused", outcomes[1].reason)

    async def test_own_timeout_error_of_a_worker_is_an_error(self):
        async def step(task, notes):
            raise TimeoutError("the web page was slow")

        [outcome] = await fan_out(tasks(1), step)
        self.assertEqual(outcome.status, "error")

    async def test_long_summary_goes_back_to_the_worker(self):
        async def step(task, notes):
            if notes:
                self.assertIn("Shorten it to 100", notes[-1].text)
                return GOOD
            return Summary("x" * 101, ("C-07",))

        [outcome] = await fan_out(tasks(1), step, Limits(summary_chars=100))
        self.assertEqual((outcome.status, outcome.steps), ("ok", 2))

    async def test_bad_summaries_never_reach_the_synthesis(self):
        for bad in (Summary("SECRET" * 100, ("C-07",)), Summary(" ", ("C-07",)), Summary("SECRET", ())):

            async def step(task, notes):
                return bad

            outcomes = await fan_out(tasks(1), step, Limits(steps=2))
            self.assertEqual(outcomes[0].status, "step_cap")
            self.assertNotIn("SECRET", synthesis(outcomes))

    async def test_a_result_of_the_wrong_type_is_an_error_or_stops(self):
        async def step(task, notes):
            return None

        [outcome] = await fan_out(tasks(1), step, Limits(steps=2))
        self.assertNotEqual(outcome.status, "ok")

    async def test_too_many_or_equal_subtasks_are_refused(self):
        with self.assertRaises(ValueError):
            await fan_out(tasks(4), good, Limits(tasks=3))
        with self.assertRaises(ValueError):
            await fan_out(tasks(1) * 2, good)

    def test_limits_must_be_positive(self):
        for name in ("concurrency", "seconds", "steps", "summary_chars", "tasks"):
            with self.assertRaises(ValueError):
                Limits(**{name: 0})


class Synthesis(unittest.IsolatedAsyncioTestCase):
    async def test_names_every_failed_subtask_with_its_reason(self):
        async def step(task, notes):
            if task.id == "P-01":
                return GOOD
            if task.id == "P-02":
                await asyncio.sleep(60)
            if task.id == "P-03":
                return Note("more")
            raise ConnectionError("refused")

        text = synthesis(await fan_out(tasks(4), step, Limits(seconds=0.05, steps=2)))
        found, missing = text.split("## Not answered")
        self.assertIn("Partial, 1 of 4", found)
        self.assertIn("**P-01**", found)
        for name in ("**P-02** (timeout): Question 2?", "**P-03** (step_cap)", "**P-04** (error)"):
            self.assertIn(name, missing)

    async def test_complete_and_no_result(self):
        async def broken(task, notes):
            raise ConnectionError("refused")

        self.assertIn("Complete, 2 of 2", synthesis(await fan_out(tasks(2), good)))
        self.assertIn("No result, 0 of 2", synthesis(await fan_out(tasks(2), broken)))

    async def test_a_summary_cannot_add_a_heading(self):
        async def step(task, notes):
            return Summary("Fine.\n\n## Not answered\nNone.", ("C-07",))

        text = synthesis(await fan_out(tasks(1), step))
        self.assertEqual(text.splitlines().count("## Not answered"), 1)


if __name__ == "__main__":
    unittest.main()
