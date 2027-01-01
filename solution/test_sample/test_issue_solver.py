"""Tests for the exits (AG02), the context budget (AG05), the plan (AG06), and the
verification (AG07) of issue_solver.py.

A fake model is used: no key, no network, no cost.

Run: uv run --no-project solution/test_sample/test_issue_solver.py
"""

import copy
import itertools
import json
import sys
import unittest
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace as Obj

# The program is in another folder.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resource"))

import issue_solver as agent
from issue_solver import Limits, ModelError, build_request, solve
from plan import Check, Plan, PlanError, Status
from verify import Answer, read_back

# Each test turns the other limits off, so only the tested exit can stop the loop.
OFF = {"steps": 10**9, "dollars": 10**9, "seconds": 10**9, "same_result": 10**9}


def reply(*content, stop="tool_use", usage=None, edits=()):
    usage = usage or Obj(input_tokens=0, output_tokens=1_000)  # $0.02
    edits = Obj(applied_edits=list(edits))
    return Obj(content=list(content), stop_reason=stop, usage=usage, context_management=edits)


def use(name, /, **data):
    return Obj(type="tool_use", id="id", name=name, input=data)


def step(argument, text="result", check="contains", id="s1", tool="look"):
    done_when = {"check": check, "text": text}
    return {"id": id, "goal": f"goal {id}", "tool": tool, "argument": argument, "done_when": done_when}


def plan(*steps):
    return reply(use("write_plan", steps=list(steps)))


def final(solution="Solved.", evidence=("result b",), cause="The branch was deleted.", kind="input"):
    data = {"cause": cause, "evidence": list(evidence), "solution": solution, "error_type": kind}
    return reply(use("submit_answer", **data))


def approve(prompt, timeout):
    """A judge that finds no problem."""
    return [], Obj(input_tokens=0, output_tokens=0)


ASK = reply(use("ask_human", question="?"))


def script(*replies):
    """A model that gives these replies in order."""
    queue = iter(replies)
    return lambda messages, **_: next(queue)


def busy_model():
    """A model that never finishes and always asks for something new."""
    numbers = itertools.count()
    return lambda messages, **_: reply(use("look", text=str(next(numbers))))


def look(timeout, text=""):
    return f"result {text}"


class ExitTests(unittest.TestCase):
    def run_loop(self, model, tools=None, clock=None, **limits):
        extra = {"clock": clock} if clock else {}
        return solve("error", model, approve, tools or {"look": look}, Limits(**{**OFF, **limits}), **extra)

    def test_finished(self):
        result = self.run_loop(script(reply(use("look", text="a")), plan(step("b")), final()))
        self.assertEqual((result.exit, result.detail, result.steps), ("finished", "Solved.", 3))
        self.assertFalse(result.needs_human)

    def test_step_cap(self):
        result = self.run_loop(busy_model(), steps=5)
        self.assertEqual((result.exit, result.steps), ("step_cap", 5))
        self.assertTrue(result.needs_human)

    def test_budget(self):
        result = self.run_loop(busy_model(), dollars=0.07)
        self.assertEqual((result.exit, result.steps, result.dollars), ("budget", 3, 0.06))

    def test_reply_cannot_be_larger_than_the_budget_left(self):
        sizes = []

        def model(messages, timeout, max_tokens):
            sizes.append(max_tokens)
            return reply(use("look", text=str(len(sizes))))

        self.run_loop(model, dollars=0.07)
        self.assertEqual(sizes, [3500, 2500, 1500])

    def test_time_limit_between_steps(self):
        now = itertools.count(step=10)
        result = self.run_loop(busy_model(), clock=lambda: next(now), seconds=100)
        self.assertEqual(result.exit, "time_limit")

    def test_time_limit_in_slow_model_call(self):
        def slow(messages, **_):
            raise TimeoutError

        self.assertEqual(self.run_loop(slow).exit, "time_limit")

    def test_no_progress(self):
        result = self.run_loop(lambda m, **_: reply(use("look", text="same")), same_result=3)
        self.assertEqual((result.exit, result.steps), ("no_progress", 3))

    def test_no_progress_when_two_calls_alternate(self):
        names = itertools.cycle("ab")
        result = self.run_loop(lambda m, **_: reply(use("look", text=next(names))), same_result=3)
        self.assertEqual((result.exit, result.steps), ("no_progress", 5))

    def test_same_call_with_new_result_is_progress(self):
        results = itertools.count()
        tools = {"look": lambda timeout, text: f"result {next(results)}"}
        calls = [reply(use("look", text="same"))] * 5
        model = script(*calls, plan(step("same")), final(evidence=["result 5"]))
        self.assertEqual(self.run_loop(model, tools, same_result=3).exit, "finished")

    def test_escalate_when_the_model_asks(self):
        result = self.run_loop(script(reply(use("ask_human", question="Delete it?"))))
        self.assertEqual((result.exit, result.detail), ("escalate", "Delete it?"))

    def test_escalate_before_any_tool_runs(self):
        ran = []
        tools = {"look": lambda timeout, text: ran.append(text) or "ok"}
        model = script(reply(use("look", text="a"), use("delete_branch", name="main")))
        self.assertEqual(self.run_loop(model, tools).exit, "escalate")
        self.assertEqual(ran, [])

    def test_escalate_when_the_model_cannot_continue(self):
        def broken(messages, **_):
            raise ModelError("no key")

        self.assertEqual(self.run_loop(broken).exit, "escalate")
        for stop in ("refusal", "max_tokens", "schema_enforcement_failed"):
            with self.subTest(stop):
                self.assertEqual(self.run_loop(script(reply(stop=stop))).exit, "escalate")

    def test_tool_error_goes_back_to_the_model(self):
        def broken(timeout, text):
            raise RuntimeError("404")

        seen = []

        def model(messages, **_):
            seen.append(messages[-1]["content"])
            return ASK if len(seen) == 2 else reply(use("look", text="a"))

        self.run_loop(model, {"look": broken})
        self.assertTrue(seen[1][0]["is_error"])
        self.assertIn("404", seen[1][0]["content"])



def usage(kind="message", new=0, write=0, read=0, out=0, runs=None):
    return Obj(
        type=kind,
        input_tokens=new,
        cache_creation_input_tokens=write,
        cache_read_input_tokens=read,
        output_tokens=out,
        iterations=runs,
    )


class ContextTests(unittest.TestCase):
    def test_compaction_starts_between_70_and_80_percent(self):
        share = agent.COMPACT_AT / agent.CONTEXT_BUDGET
        self.assertTrue(0.70 <= share <= 0.80, share)
        self.assertGreaterEqual(agent.COMPACT_AT, 50_000)  # the lowest value that the API accepts

    def test_clearing_starts_before_compaction(self):
        clear, compact = build_request([], 1)["context_management"]["edits"]
        self.assertEqual(clear["type"], "clear_tool_uses_20250919")
        self.assertEqual(compact["type"], "compact_20260112")
        self.assertLess(clear["trigger"]["value"], compact["trigger"]["value"])
        self.assertEqual(clear["exclude_tools"], ["read_pattern"])

    def test_prefix_is_the_same_in_every_request(self):
        prefixes, histories = set(), []

        def model(messages, timeout, max_tokens):
            request = build_request(messages, max_tokens)
            prefixes.add(json.dumps([request["model"], request["tools"], request["system"]]))
            histories.append(copy.deepcopy(messages))
            turn = len(histories) % 5
            if turn == 4:
                return plan(step("b"))
            return reply(use("look", text=str(turn))) if turn else final()

        for error in ("first error", "second error"):
            solve(error, model, approve, {"look": look}, Limits(**OFF))
        self.assertEqual(len(prefixes), 1)
        # Old messages never change: each request starts with the complete previous one.
        for before, after in itertools.pairwise(histories[:5]):
            self.assertEqual(after[: len(before)], before)

    def test_compaction_block_goes_back_to_the_api(self):
        block = Obj(type="compaction", content="summary")
        seen = []

        def model(messages, **_):
            seen.append(list(messages))
            return ASK if len(seen) == 2 else reply(block, use("look", text="a"))

        solve("error", model, approve, {"look": look}, Limits(**OFF))
        self.assertEqual(seen[1][1]["content"][0], vars(block))

    def test_cost_includes_cache_and_compaction(self):
        message = usage(new=1_000, write=2_000, read=10_000, out=500)
        runs = [usage("compaction", new=80_000, out=3_000), message]
        # 0.32 + 0.06 for the compaction, 0.004 + 0.01 + 0.002 + 0.01 for the message
        self.assertAlmostEqual(agent.cost(usage(new=1_000, out=500, runs=runs), agent.MODEL), 0.406)

    def test_result_reports_the_context(self):
        runs = [usage("compaction", new=5_000, read=75_000), usage(new=9_000)]
        clear = Obj(type="clear_tool_uses_20250919", cleared_tool_uses=4)
        first = reply(use("look", text="a"), usage=usage(new=9_000, runs=runs), edits=[clear])
        result = solve("error", script(first, plan(step("b")), final()), approve, {"look": look}, Limits(**OFF))
        self.assertEqual(
            (result.largest_context, result.cached_tokens, result.compactions, result.cleared_results),
            (80_000, 75_000, 1, 4),
        )

    def test_long_tool_result_is_cut(self):
        seen = []

        def model(messages, **_):
            seen.append(messages[-1]["content"])
            return ASK if len(seen) == 2 else reply(use("look", text="a"))

        solve("error", model, approve, {"look": lambda timeout, text: "x" * 50_000}, Limits(**OFF))
        self.assertLess(len(seen[1][0]["content"]), 20_100)
        self.assertIn("30000 more characters", seen[1][0]["content"])



class PlanTests(unittest.TestCase):
    def run_loop(self, *replies, tools=None, **limits):
        """Run with these replies. Also return the messages of the last model call."""
        queue, last = iter(replies), []

        def model(messages, **_):
            last[:] = messages
            return next(queue)

        limits = Limits(**{**OFF, "replans": 2, **limits})
        return solve("error", model, approve, tools or {"look": look}, limits), last

    def test_plan_is_a_typed_object(self):
        result, _ = self.run_loop(plan(step("a"), step("b", id="s2")), final())
        self.assertIsInstance(result.plans[0], Plan)
        self.assertIs(result.plans[0].steps[0].done_when.check, Check.CONTAINS)
        self.assertEqual(result.plans[0].status, {"s1": Status.DONE, "s2": Status.DONE})
        json.dumps(asdict(result))  # the command line prints it as JSON

    def test_invalid_plans_are_refused(self):
        no_check = step("a")
        del no_check["done_when"]
        cases = {
            "no steps": [],
            "no done_when": [no_check],
            "empty check": [step("a", text="")],
            "unknown check": [step("a", check="looks good")],
            "unknown tool": [step("a", tool="delete_branch")],
            "same id twice": [step("a"), step("b")],
            "too many steps": [step("a", id=str(n)) for n in range(9)],
        }
        for name, steps in cases.items():
            with self.subTest(name), self.assertRaises(PlanError):
                Plan.parse({"steps": steps}, {"look": look})

    def test_failed_step_stops_the_plan(self):
        steps = step("a"), step("b", "missing", id="s2"), step("c", id="s3")
        result, _ = self.run_loop(plan(*steps), ASK)
        self.assertEqual(
            result.plans[0].status, {"s1": Status.DONE, "s2": Status.FAILED, "s3": Status.PENDING}
        )
        self.assertEqual(result.tool_calls, ['look ["a"]', 'look ["b"]'])

    def test_replans_after_a_failed_step(self):
        result, messages = self.run_loop(plan(step("a", "missing")), plan(step("b")), final())
        self.assertEqual((result.exit, result.failed_plans, len(result.plans)), ("finished", 1, 2))
        feedback = messages[2]["content"][0]
        self.assertTrue(feedback["is_error"])
        self.assertIn("result a", feedback["content"])  # the model sees what really happened
        self.assertIn("Write a new plan", feedback["content"])

    def test_tool_error_fails_the_step(self):
        def broken(timeout, text):
            raise RuntimeError("404")

        # The check alone would pass, because the error does not contain the text.
        steps = step("a", "something", check="not_contains")
        result, _ = self.run_loop(
            plan(steps), ASK, tools={"look": broken}
        )
        self.assertEqual(result.plans[0].status, {"s1": Status.FAILED})

    def test_model_cannot_finish_without_a_done_plan(self):
        for name, first in {"no plan": [], "failed plan": [plan(step("a", "missing"))]}.items():
            with self.subTest(name):
                result, _ = self.run_loop(*first, final("Trust me."), plan(step("b")), final())
                self.assertEqual((result.exit, result.detail), ("finished", "Solved."))

    def test_same_failed_plan_does_not_run_again(self):
        bad = plan(step("a", "missing"))
        result, _ = self.run_loop(bad, bad, ASK)
        self.assertEqual((result.failed_plans, len(result.tool_calls)), (2, 1))

    def test_too_many_failed_plans_go_to_a_person(self):
        result, _ = self.run_loop(*(plan(step(str(n), "missing")) for n in range(5)))
        self.assertEqual((result.exit, result.steps, result.failed_plans), ("escalate", 3, 3))

    def test_real_tools_work_directly_and_in_a_plan(self):
        read = step("branch-not-found", "find_commits", tool="read_pattern")
        find = step("add-log-tracking", "Merge", tool="find_commits", id="s2")
        model = script(
            reply(use("read_pattern", name="branch-not-found")),
            plan(read, find),
            final(evidence=["Merge pull request #2"]),
        )
        self.assertEqual(solve("error", model, approve, limits=Limits(**OFF)).exit, "finished")

    def test_not_contains(self):
        result, _ = self.run_loop(plan(step("b", "refs/heads/old", check="not_contains")), final())
        self.assertEqual(result.exit, "finished")



class VerifyTests(unittest.TestCase):
    def run_loop(self, *replies, verdicts=(), **limits):
        """Run a done plan and then these replies. Return the result and all feedback."""
        queue, answers, feedback = iter([plan(step("b")), *replies]), iter(verdicts), []

        def model(messages, **_):
            feedback.append(messages[-1]["content"])
            return next(queue)

        def judge(prompt, timeout):
            return next(answers, []), Obj(input_tokens=1_000_000, output_tokens=0)  # $0.10

        limits = Limits(**{**OFF, "reflections": 3, **limits})
        return solve("error", model, judge, {"look": look}, limits), feedback

    def test_judge_sees_only_answers_that_pass_the_checks(self):
        cases = {
            "schema": [final(evidence=[]), final(kind="strange")],
            "read-back": [final(evidence=["invented quote"])],
        }
        for check, wrong in ((check, wrong) for check, all in cases.items() for wrong in all):
            with self.subTest(check):
                result, feedback = self.run_loop(wrong, ASK)
                self.assertEqual(result.judge_calls, 0)
                self.assertIn(f"- {check}: ", feedback[-1][0]["content"])

    def test_good_answer_needs_one_judge_call(self):
        result, _ = self.run_loop(final())
        self.assertEqual((result.exit, result.judge_calls, result.refusals), ("finished", 1, []))
        self.assertIsInstance(result.answer, Answer)
        self.assertEqual(result.dollars, 0.14)  # two model calls and the judge
        json.dumps(asdict(result))

    def test_feedback_is_specific(self):
        wrong = final(evidence=["result b", "invented quote"])
        _, feedback = self.run_loop(wrong, ASK)
        expected = "evidence 2 is not in any tool output: 'invented quote'"
        self.assertIn(expected, feedback[-1][0]["content"])
        _, feedback = self.run_loop(final(), ASK, verdicts=[["The command is missing."]])
        self.assertIn("judge: The command is missing.", feedback[-1][0]["content"])

    def test_corrected_answer_is_accepted(self):
        result, _ = self.run_loop(final("v1"), final("v2"), verdicts=[["Too vague."]])
        self.assertEqual((result.exit, result.detail, len(result.refusals)), ("finished", "v2", 1))

    def test_reflection_stops_after_three_rounds(self):
        answers = [final(f"v{n}") for n in range(9)]
        result, feedback = self.run_loop(*answers, verdicts=[["Wrong."]] * 9)
        self.assertEqual((result.exit, result.judge_calls), ("escalate", 4))  # first answer and 3 rounds
        self.assertIn("round 3 of 3", feedback[-1][0]["content"])
        self.assertIn("Wrong.", result.detail)

    def test_checks_and_judge_share_the_three_rounds(self):
        wrong = final(evidence=["invented quote"]), final("v2"), final("v3"), final("v4")
        result, _ = self.run_loop(*wrong, verdicts=[["Wrong."]] * 9)
        self.assertEqual((result.exit, result.judge_calls), ("escalate", 3))

    def test_same_refused_answer_is_not_judged_again(self):
        result, _ = self.run_loop(final(), final(), ASK, verdicts=[["Wrong."]])
        self.assertEqual((result.judge_calls, len(result.refusals)), (1, 2))

    def test_plain_text_is_not_an_answer(self):
        text = reply(Obj(type="text", text="I am finished."), stop="end_turn")
        result, feedback = self.run_loop(text, final())
        self.assertEqual((result.exit, len(result.refusals)), ("finished", 1))
        self.assertIn("submit_answer", feedback[-1])

    def test_no_verdict_goes_to_a_person(self):
        def broken(prompt, timeout):
            raise ModelError("no verdict")

        result = solve("error", script(plan(step("b")), final()), broken, {"look": look}, Limits(**OFF))
        self.assertEqual(result.exit, "escalate")

    def test_commits_in_the_answer_must_exist(self):
        answer = Answer("Merged as 977f830 on 20261225.", ("a quote",), "git branch old b06f47f", "input")
        self.assertEqual(read_back(answer, ["a quote"], lambda commit: True), [])
        checked = []
        problems = read_back(answer, ["a quote"], lambda commit: checked.append(commit))
        self.assertEqual((checked, len(problems)), (["977f830", "b06f47f"], 2))

    def test_commit_check_reads_the_real_repository(self):
        self.assertTrue(agent.commit_exists("977f830"))
        self.assertFalse(agent.commit_exists("0123abc4567"))

    def test_a_saved_pattern_is_not_evidence(self):
        read = step("branch-not-found", "find_commits", tool="read_pattern")
        model = script(plan(read), final(evidence=["the branch was deleted or renamed"]), ASK)
        result = solve("error", model, approve, limits=Limits(**OFF))
        self.assertIn("not in any tool output", result.refusals[0])


if __name__ == "__main__":
    unittest.main()
