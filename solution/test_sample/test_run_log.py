"""Tests for the log of all agent runs and their error types.

Temporary files and a fake model are used: no key, no network, no cost.

Run: uv run --no-project solution/test_sample/test_run_log.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

# The program is in another folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resource"))

from issue_solver import TOOLS, Limits, Result, solve
from run_log import log_run, read_log, summary
from test_issue_solver import OFF, approve, busy_model, final, look, plan, reply, script, step, use
from verify import ERROR_TYPES


class RunLogTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "logs" / "agent_runs.md"

    def solve(self, model, **limits):
        return solve("error", model, approve, {"look": look}, Limits(**{**OFF, **limits}))

    def test_every_exit_gives_an_error_type(self):
        question = reply(use("ask_human", question="Install uv?", error_type="setup"))
        strange = reply(use("ask_human", question="?", error_type="strange"))
        cases = [
            (self.solve(script(plan(step("b")), final(kind="input"))), ("finished", "input")),
            (self.solve(script(question)), ("escalate", "setup")),
            (self.solve(script(strange)), ("escalate", "unknown")),
            (self.solve(busy_model(), steps=2), ("step_cap", "unknown")),
        ]
        for number, (result, expected) in enumerate(cases):
            self.assertEqual((result.exit, result.error_type), expected)
            log_run(f"run-{number}", "error", result, self.file)
        logged = [(entry["exit"], entry["error_type"]) for entry in read_log(self.file)]
        self.assertEqual(logged, [expected for _, expected in cases])

    def test_model_can_choose_only_the_six_types(self):
        self.assertEqual(len(ERROR_TYPES), 6)
        for name in ("submit_answer", "ask_human"):
            (tool,) = (tool for tool in TOOLS if tool["name"] == name)
            self.assertEqual(tool["input_schema"]["properties"]["error_type"]["enum"], list(ERROR_TYPES))

    def test_resumed_run_is_logged_once(self):
        result = Result("finished", "Solved.")
        self.assertTrue(log_run("run-1", "error", result, self.file))
        self.assertFalse(log_run("run-1", "error", result, self.file))
        self.assertEqual(len(read_log(self.file)), 1)

    def test_credentials_are_hidden_and_long_texts_are_cut(self):
        secret = "ghp" + "_abcdefghijklmnopqrstuvwxyz0123456789"
        log_run("run-1", f"Login failed with {secret}", Result("escalate", "x" * 999), self.file)
        self.assertNotIn(secret, self.file.read_text(encoding="utf-8"))
        (entry,) = read_log(self.file)
        self.assertIn("Hidden", entry["error"])
        self.assertEqual(len(entry["detail"]), 303)

    def test_text_with_a_code_block_does_not_break_the_log(self):
        log_run("run-1", "Lỗi:\n```json\n{}\n```\n", Result("finished", "ok"), self.file)
        log_run("run-2", "error", Result("finished", "ok"), self.file)
        self.assertEqual([entry["run_id"] for entry in read_log(self.file)], ["run-1", "run-2"])
        self.assertIn("Lỗi", read_log(self.file)[0]["error"])

    def test_summary_counts_types_and_finds_crashed_runs(self):
        for number, kind in enumerate(("input", "setup", "input")):
            log_run(f"run-{number}", "error", Result("finished", "ok", kind, dollars=0.5), self.file)
        text = summary(read_log(self.file), ["run-0", "run-1", "run-2", "run-crashed"])
        self.assertIn("Runs with a result: 3, $1.50", text)
        self.assertRegex(text, r"input +2\n +setup +1")
        self.assertRegex(text, r"without a result.*\n +run-crashed$")


if __name__ == "__main__":
    unittest.main()
