"""Tests for the long-term memory (AG08) of issue_solver.py.

A fake model and a temporary database are used: no key, no network, no cost.

Run: uv run --no-project solution/test_sample/test_memory.py
"""

import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

# The program is in another folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resource"))

import memory as module
from issue_solver import TOOLS, Limits, solve
from memory import Memory, MemoryRefused
from test_issue_solver import ASK, OFF, approve, final, look, plan, reply, script, step, use


class MemoryCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "memory.db"
        self.ann = Memory("ann", self.database)
        self.bob = Memory("bob", self.database)


class StoreTests(MemoryCase):
    def test_users_cannot_see_or_change_each_other(self):
        self.ann.save("main-branch", "The main branch is main.", "list_branches []")
        self.bob.save("main-branch", "The main branch is develop.", "list_branches []")
        self.assertIn("is main", self.ann.recall())
        self.assertNotIn("develop", self.ann.recall())
        self.assertTrue(self.bob.forget("main-branch"))
        self.assertEqual((len(self.ann.facts()), len(self.bob.facts())), (1, 0))

    def test_user_name_is_checked(self):
        for name in ("", "a b", "ann'; DROP TABLE facts", "x" * 101):
            with self.subTest(name), self.assertRaises(ValueError):
                Memory(name, self.database)

    def test_same_key_updates_and_does_not_append(self):
        self.assertEqual(self.ann.save("last-merge", "Merge 1", "old source"), "Saved last-merge.")
        self.assertEqual(self.ann.save("last-merge", "Merge 2", "new source"), "Updated last-merge.")
        (fact,) = self.ann.facts()
        self.assertEqual((fact.fact, fact.source), ("Merge 2", "new source"))

    def test_same_fact_with_another_key_is_refused(self):
        self.ann.save("main-branch", "The main branch is main.", "source")
        with self.assertRaisesRegex(MemoryRefused, "already saved as main-branch"):
            self.ann.save("default-branch", "the main  branch is MAIN.", "source")

    def test_every_fact_has_a_source_and_a_date(self):
        self.ann.save("a", "A fact.", "list_branches []")
        (fact,) = self.ann.facts()
        age = datetime.now(timezone.utc) - datetime.fromisoformat(fact.updated)
        self.assertLess(abs(age), timedelta(minutes=1))
        self.assertIn(f"(source: list_branches []; date: {fact.updated})", self.ann.recall())
        with self.assertRaises(MemoryRefused):
            self.ann.save("b", "Another fact.", " ")

    def test_facts_stay_after_the_run(self):
        self.ann.save("a", "A fact.", "source")
        self.assertIn("A fact.", Memory("ANN", self.database).recall("fact"))
        self.assertEqual(self.ann.recall("other"), "Nothing found.")

    def test_wrong_or_too_many_facts_are_refused(self):
        for key, fact in {"Main Branch": "x", "": "x", "a": "", "b": "x" * 501}.items():
            with self.subTest(key), self.assertRaises(MemoryRefused):
                self.ann.save(key, fact, "source")
        with mock.patch.object(module, "MAX_FACTS", 1):
            self.ann.save("a", "one", "source")
            self.ann.save("a", "two", "source")  # an update is always possible
            with self.assertRaisesRegex(MemoryRefused, "full"):
                self.ann.save("b", "three", "source")


class CredentialTests(MemoryCase):
    # The parts are joined here, so that secret scanners do not report this file.
    SECRETS = [
        "sk-" + "ant-api03-abcdefghijklmnop",
        "ghp" + "_abcdefghijklmnopqrstuvwxyz0123456789",
        "github" + "_pat_11ABCDEFG0abcdefghijkl",
        "AKIA" + "ABCDEFGHIJKLMNOP",
        "eyJ" + "hbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.abc",
        "-----BEGIN RSA " + "PRIVATE KEY-----",
        "Authorization: Bearer " + "abcdef123456789",
        "https://ann:" + "hunter2@example.com/repo.git",
        "password" + "=hunter2",
        "api_key: " + "abc",
        "The password is " + "hunter2",
        "Mật khẩu là " + "hunter2",
        "Xk29dLq81mZpR4tVbN7cWs3yHf6gJa05Qe",
        "wJalrXUtnFEMI/K7MDENG/" + "bPxRfiCYEXAMPLEKEY",  # example key from the AWS documentation
    ]

    def test_credentials_are_never_saved(self):
        for secret in self.SECRETS:
            for values in ((f"Use {secret} here", "source"), ("A fact", f"find_commits {secret}")):
                with self.subTest(secret), self.assertRaises(MemoryRefused) as caught:
                    self.ann.save("a-key", *values)
                self.assertNotIn(secret, str(caught.exception))
        self.assertEqual(self.ann.facts(), [])

    def test_values_from_config_are_never_saved(self):
        config = self.database.parent / "config.yml"
        config.write_text('# comment\ngithub_token: "plainlowercase"\nempty: ""\n', encoding="utf-8")
        with mock.patch.object(module, "CONFIG_FILE", config):
            with self.assertRaises(MemoryRefused):
                self.ann.save("a", "It is plainlowercase today.", "source")
            self.ann.save("a", "It is a normal fact.", "source")

    def test_normal_facts_are_saved(self):
        facts = (
            "add-log-tracking was merged in 977f8303bde1169df6d7c938ea2144ad3a94208e.",
            "The token in config.yml was empty, so GitHub limited the requests.",
            "fetch_commits reads https://api.github.com/repos/DanteTran1710/AI-learning-system.",
            "Nhánh chính là main.",
        )
        for number, fact in enumerate(facts):
            self.ann.save(f"fact-{number}", fact, 'find_commits ["add-log-tracking"]')
        self.assertEqual(len(self.ann.facts()), len(facts))


class LoopTests(MemoryCase):
    def run_loop(self, *replies, memory=None):
        queue, contents = iter(replies), []

        def model(messages, **_):
            contents.append(messages[-1]["content"])
            return next(queue)

        limits = Limits(**OFF)
        return solve("error", model, approve, {"look": look}, limits, memory or self.ann), contents

    def save(self, quote="result b", fact="B works."):
        return reply(use("save_memory", key="b-works", fact=fact, quote=quote))

    def test_saved_in_one_run_and_used_in_the_next(self):
        result, _ = self.run_loop(plan(step("b")), self.save(), final())
        self.assertEqual((result.exit, result.saved_facts), ("finished", ["b-works"]))
        self.assertEqual(self.ann.facts()[0].source, 'look ["b"]')  # set by the code

        _, contents = self.run_loop(reply(use("recall_memory", query="")), ASK)
        self.assertIn("Saved facts: b-works", contents[0])
        self.assertIn("B works.", contents[1][0]["content"])

        _, contents = self.run_loop(reply(use("recall_memory", query="")), ASK, memory=self.bob)
        self.assertIn("Saved facts: none", contents[0])
        self.assertNotIn("B works.", contents[1][0]["content"])

    def test_fact_without_proof_is_refused(self):
        for quote in ("invented quote", "", "b"):
            with self.subTest(quote):
                _, contents = self.run_loop(plan(step("b")), self.save(quote), ASK)
                self.assertTrue(contents[-1][0]["is_error"])
        self.assertEqual(self.ann.facts(), [])

    def test_credential_is_refused_in_the_loop(self):
        secret = CredentialTests.SECRETS[0]
        result, contents = self.run_loop(plan(step("b")), self.save(fact=f"Key: {secret}"), ASK)
        self.assertIn("never saved", contents[-1][0]["content"])
        self.assertEqual((result.saved_facts, self.ann.facts()), ([], []))

    def test_old_fact_is_not_evidence(self):
        self.ann.save("old", "The branch is gone.", "source")
        recall = reply(use("recall_memory", query=""))
        result, _ = self.run_loop(recall, plan(step("b")), final(evidence=["The branch is gone."]), ASK)
        self.assertIn("not in any tool output", result.refusals[0])

    def test_model_cannot_choose_user_source_or_date(self):
        (save,) = (tool for tool in TOOLS if tool["name"] == "save_memory")
        self.assertEqual(set(save["input_schema"]["properties"]), {"key", "fact", "quote"})
        self.assertFalse(any("forget" in tool["name"] for tool in TOOLS))

    def test_broken_database_does_not_stop_the_agent(self):
        self.database.write_text("this is not a database, but it is long enough to look at")
        result, contents = self.run_loop(plan(step("b")), self.save(), final())
        self.assertEqual(result.exit, "finished")
        self.assertIn("does not work", contents[-1][0]["content"])


if __name__ == "__main__":
    unittest.main()
