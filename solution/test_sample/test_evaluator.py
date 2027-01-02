"""Tests for the calibrated evaluator (AG12) of evaluator.py.

All ratings and models here are simulated, to test the code. They are not a calibration.

Run: uv run --no-project solution/test_sample/test_evaluator.py
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as Obj
from unittest import mock

# The program is in another folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resource"))

import evaluator
from evaluator import Draft, EvaluationError, Verdict, best_draft, compare, parse_verdict, trust_problem

HUMAN = {f"D{n:02}": n % 5 + 1 for n in range(36)}  # every score is used


def ship(scores, distrust="", rounds=3):
    """Run the loop with these scores. An exception in the list is raised by the judge."""
    asked = []
    queue = iter(scores)

    def generate(need, best):
        asked.append(best and best.number)
        return f"text {len(asked)}"

    def evaluate(need, draft):
        score = next(queue)
        if isinstance(score, Exception):
            raise score
        return Verdict(score, "problem")

    return best_draft("need", generate, evaluate, distrust, rounds), asked


class Calibrate(unittest.TestCase):
    def test_equal_ratings_are_trusted(self):
        result = compare(HUMAN, HUMAN, "x")
        self.assertEqual((result.kappa, result.within_one, result.bias), (1, 1, 0))
        self.assertEqual(trust_problem(result, "x"), "")

    def test_kappa_of_a_known_example(self):
        # By hand: seen = 2/4, chance = 40/16, so kappa = 1 - 0.5/2.5.
        self.assertAlmostEqual(evaluator.weighted_kappa([1, 2, 3, 4], [1, 2, 4, 3]), 0.8)

    def test_only_30_to_50_ratings(self):
        for count, good in ((29, False), (30, True), (50, True), (51, False)):
            ratings = {str(n): n % 5 + 1 for n in range(count)}
            with self.subTest(count):
                if good:
                    self.assertEqual(compare(ratings, ratings, "x").ratings, count)
                else:
                    with self.assertRaises(EvaluationError):
                        compare(ratings, ratings, "x")

    def test_a_judge_that_always_gives_the_same_score_is_refused(self):
        result = compare(HUMAN, dict.fromkeys(HUMAN, 3), "x")
        self.assertIn("kappa", trust_problem(result, "x"))

    def test_a_generous_judge_is_refused(self):
        result = compare(HUMAN, {k: min(5, v + 1) for k, v in HUMAN.items()}, "x")
        self.assertIn("bias", trust_problem(result, "x"))
        self.assertGreater(result.false_passes, 0)

    def test_other_drafts_or_scores_are_refused(self):
        with self.assertRaises(EvaluationError):
            compare(HUMAN, {**HUMAN, "D99": 3}, "x")
        with self.assertRaises(EvaluationError):
            compare(HUMAN, {**HUMAN, "D01": 6}, "x")

    def test_a_change_makes_the_calibration_old(self):
        before = evaluator.fingerprint(HUMAN, [])
        changes = [mock.patch.object(evaluator, name, "new") for name in ("JUDGE", "JUDGE_SYSTEM")]
        for change in changes:
            with change:
                self.assertNotEqual(evaluator.fingerprint(HUMAN, []), before)
        self.assertNotEqual(evaluator.fingerprint({**HUMAN, "D01": 5}, []), before)
        self.assertIn("old", trust_problem(compare(HUMAN, HUMAN, before), "other"))

    def test_no_calibration_is_no_trust(self):
        self.assertIn("not calibrated", trust_problem(None, "x"))

    def test_an_agent_cannot_enter_ratings(self):
        run = subprocess.run(
            [sys.executable, evaluator.__file__, "rate"], input="5\n" * 36, capture_output=True, text=True
        )
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("by a person", run.stderr)

    def test_the_draft_set_has_the_right_size(self):
        drafts = json.loads(evaluator.DRAFTS.read_text(encoding="utf-8"))
        self.assertTrue(30 <= len({item["id"] for item in drafts}) == len(drafts) <= 50)


class Separate(unittest.TestCase):
    def test_judge_has_another_model_and_prompt(self):
        self.assertNotEqual(evaluator.GENERATOR, evaluator.JUDGE)
        self.assertNotEqual(evaluator.GENERATOR_SYSTEM, evaluator.JUDGE_SYSTEM)

    def test_requests(self):
        sent = []

        def create(**request):
            sent.append(request)
            text = '{"problem": "none", "score": 5}' if "format" in request["output_config"] else "story"
            return Obj(stop_reason="end_turn", content=[Obj(type="text", text=text)])

        with mock.patch.dict(sys.modules, {"anthropic": mock.MagicMock()}):
            generate, evaluate = evaluator.claude(Obj(messages=Obj(create=create)))
            self.assertEqual(generate("need", Draft(1, "old", Verdict(2, "too vague"))), "story")
            self.assertEqual(evaluate("need", "story"), Verdict(5, "none"))
        self.assertEqual([r["model"] for r in sent], [evaluator.GENERATOR, evaluator.JUDGE])
        self.assertIn("too vague", sent[0]["messages"][0]["content"])
        self.assertNotIn("too vague", sent[1]["messages"][0]["content"])

    def test_bad_verdicts_are_refused(self):
        for text in ("", "5", "{}", '{"problem": "x", "score": 7}', '{"problem": "x", "score": true}'):
            with self.subTest(text), self.assertRaises(EvaluationError):
                parse_verdict(text)


class Best(unittest.TestCase):
    def test_ships_the_best_draft_and_not_the_last(self):
        result, _ = ship([3, 4, 2])
        self.assertEqual((result.best.number, result.best.text, len(result.drafts)), (2, "text 2", 3))
        self.assertEqual(result.needs_human, "")

    def test_equal_scores_keep_the_earlier_draft(self):
        self.assertEqual(ship([4, 4, 4])[0].best.number, 1)

    def test_each_new_draft_improves_the_best_one(self):
        self.assertEqual(ship([3, 2, 2])[1], [None, 1, 1])

    def test_stops_at_the_highest_score(self):
        self.assertEqual(len(ship([5])[0].drafts), 1)

    def test_low_best_score_goes_to_a_person(self):
        self.assertIn("best score is 3", ship([2, 3, 1])[0].needs_human)

    def test_untrusted_judge_goes_to_a_person(self):
        self.assertIn("not calibrated", ship([5], distrust="the judge is not calibrated")[0].needs_human)

    def test_a_failed_judge_never_wins(self):
        result, _ = ship([4, EvaluationError("down"), 3])
        self.assertEqual(result.best.number, 1)
        self.assertEqual(result.drafts[1].error, "down")
        result, _ = ship([EvaluationError("down")] * 3)
        self.assertIsNone(result.best)
        self.assertIn("no draft could be rated", result.needs_human)

    def test_a_failed_writer_does_not_lose_the_best_draft(self):
        def generate(need, best):
            if best:
                raise EvaluationError("writer down")
            return "first"

        result = best_draft("need", generate, lambda need, draft: Verdict(4, "small gap"))
        self.assertEqual(result.best.text, "first")
        self.assertEqual(result.drafts[2].error, "writer down")


if __name__ == "__main__":
    unittest.main()
