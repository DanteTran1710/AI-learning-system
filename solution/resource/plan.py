"""The plan of issue-solver: a typed object with a done_when for every step (AG06).

The model writes the plan. The code runs the steps and checks each done_when, so a step
is done only when the check passes, not when the model says so.
"""

from collections.abc import Callable, Collection
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

MAX_STEPS = 8
MIN_CHECK_TEXT = 3  # a check for one letter would almost always pass


class PlanError(ValueError):
    """The plan is not valid. The message tells the model what to correct."""


class Check(str, Enum):
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"


class Status(str, Enum):
    PENDING = "pending"
    DONE = "done"
    FAILED = "failed"


@dataclass(frozen=True)
class DoneWhen:
    """A check that code can do: the tool output contains a text, or does not."""

    check: Check
    text: str

    def passes(self, output: str) -> bool:
        found = self.text.casefold() in output.casefold()
        return found if self.check is Check.CONTAINS else not found


@dataclass(frozen=True)
class Step:
    id: str
    goal: str
    tool: str
    argument: str
    done_when: DoneWhen

    @property
    def action(self) -> tuple[str, str, DoneWhen]:
        """What the step really does. Two steps with other words can have the same action."""
        return self.tool, self.argument, self.done_when


@dataclass
class Plan:
    steps: tuple[Step, ...]
    status: dict[str, Status] = field(default_factory=dict)

    @classmethod
    def parse(cls, data: dict[str, Any], tools: Collection[str]) -> "Plan":
        """Turn the tool input of the model into a Plan, or raise PlanError."""
        try:
            steps = tuple(
                Step(
                    id=str(item["id"]),
                    goal=str(item["goal"]),
                    tool=str(item["tool"]),
                    argument=str(item["argument"]),
                    done_when=DoneWhen(
                        Check(item["done_when"]["check"]), str(item["done_when"]["text"]).strip()
                    ),
                )
                for item in data["steps"]
            )
        except (KeyError, TypeError, ValueError) as err:
            raise PlanError(f"The plan has a missing or wrong field: {err!r}") from None

        if not 1 <= len(steps) <= MAX_STEPS:
            raise PlanError(f"A plan needs 1 to {MAX_STEPS} steps, not {len(steps)}.")
        if len({step.id for step in steps}) != len(steps):
            raise PlanError("Every step needs its own id.")
        for step in steps:
            if step.tool not in tools:
                raise PlanError(f"Step {step.id}: {step.tool!r} is not one of {', '.join(tools)}.")
            if len(step.done_when.text) < MIN_CHECK_TEXT:
                raise PlanError(
                    f"Step {step.id}: done_when needs a text of {MIN_CHECK_TEXT} or more letters."
                )
        return cls(steps, {step.id: Status.PENDING for step in steps})

    @classmethod
    def restore(cls, data: dict[str, Any]) -> "Plan":
        """Rebuild a plan from a checkpoint."""
        plan = cls.parse(data, {step["tool"] for step in data["steps"]})
        plan.status = {id: Status(status) for id, status in data["status"].items()}
        return plan

    @property
    def failed(self) -> bool:
        return Status.FAILED in self.status.values()

    @property
    def done(self) -> bool:
        return all(self.status[step.id] is Status.DONE for step in self.steps)

    @property
    def actions(self) -> tuple[tuple[str, str, DoneWhen], ...]:
        return tuple(step.action for step in self.steps)

    def run(self, run_tool: Callable[[str, str], tuple[str, bool]]) -> str:
        """Run the steps in order until one fails. Return a report for the model.

        run_tool gets the tool name and the argument, and returns the output and
        whether the tool failed.
        """
        report = []
        for step in self.steps:
            output, failed = run_tool(step.tool, step.argument)
            passed = not failed and step.done_when.passes(output)
            self.status[step.id] = Status.DONE if passed else Status.FAILED
            report.append(
                f"Step {step.id}: {self.status[step.id].value}\n"
                f"done_when: output {step.done_when.check.value} {step.done_when.text!r}\n"
                f"output:\n{output}"
            )
            if not passed:
                break
        waiting = [step.id for step in self.steps if self.status[step.id] is Status.PENDING]
        if waiting:
            report.append(f"Not started: {', '.join(waiting)}")
        return "\n\n".join(report)


def record(**properties: dict[str, Any]) -> dict[str, Any]:
    """JSON schema of an object in which every field is required."""
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def text(description: str) -> dict[str, Any]:
    return {"type": "string", "description": description}


def plan_tool(tools: Collection[str]) -> dict[str, Any]:
    """The tool that the model uses to write a plan."""
    step = record(
        id=text("Short id, e.g. s1."),
        goal=text("What this step finds out."),
        tool={"type": "string", "enum": list(tools)},
        argument=text("The input of the tool, or an empty string when it has none."),
        done_when=record(
            check={"type": "string", "enum": [check.value for check in Check]},
            text=text(
                "Text to look for in the tool output. Choose one that proves the goal, e.g. a "
                "branch name. Letter case is ignored."
            ),
        ),
    )
    return {
        "name": "write_plan",
        "description": (
            f"Write a plan of 1 to {MAX_STEPS} steps. The program runs the steps in order and checks "
            "each done_when against the tool output. It stops at the first step that fails. Then "
            "write a new plan for the work that is left, with another way for the failed step."
        ),
        "strict": True,
        "input_schema": record(steps={"type": "array", "items": step}),
    }
