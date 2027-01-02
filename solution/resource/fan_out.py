# /// script
# requires-python = ">=3.10"
# ///
"""Bounded fan-out: several workers at once, with limits that the code enforces (AG11).

  concurrency   only a few workers run at the same time, the others wait
  timeout       each worker has its own time limit, which starts when it gets a place
  step cap      each worker may take only a few steps
  summary       a worker returns a short summary with sources, never its full work
  synthesis     the code writes it, and names every subtask that failed

One failed worker never stops the others. A worker is an async function that does one step:
    async def step(task, notes) -> Note | Summary
It gets its own earlier notes. Notes stay with the worker; only the summary leaves it.

Demo (simulated workers, no key, no cost): uv run --script solution/resource/fan_out.py
Tests: uv run --no-project solution/test_sample/test_fan_out.py
"""

import asyncio
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    concurrency: int = 3
    seconds: float = 120  # for each worker
    steps: int = 8  # for each worker
    summary_chars: int = 400
    tasks: int = 10  # more subtasks than this is a planning mistake

    def __post_init__(self):
        for name, value in vars(self).items():
            if value <= 0:
                raise ValueError(f"{name} must be more than 0.")


@dataclass(frozen=True)
class Task:
    id: str
    question: str


@dataclass(frozen=True)
class Note:
    """The worker is not ready yet."""

    text: str


@dataclass(frozen=True)
class Summary:
    """The worker is ready."""

    text: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class Outcome:
    task: Task
    status: str  # ok, timeout, step_cap, or error
    steps: int
    seconds: float
    summary: Summary | None = None
    reason: str = ""


Step = Callable[[Task, Sequence[Note]], Awaitable[Note | Summary]]


def one_line(text: str) -> str:
    """Worker text is data: without line breaks it cannot add a heading to the synthesis."""
    return " ".join(text.split())


def problem_in(summary: Summary, limits: Limits) -> str:
    size = len(one_line(summary.text))
    if not size:
        return "The summary is empty."
    if size > limits.summary_chars:
        return f"The summary has {size} characters. Shorten it to {limits.summary_chars}."
    if not any(source.strip() for source in summary.sources):
        return "The summary names no source."
    return ""


async def fan_out(tasks: Sequence[Task], step: Step, limits: Limits = Limits()) -> list[Outcome]:
    """Run one worker for each task. Return one outcome for each task, in the same order."""
    if len(tasks) > limits.tasks:
        raise ValueError(f"{len(tasks)} subtasks, but at most {limits.tasks} are allowed.")
    if len({task.id for task in tasks}) != len(tasks):
        raise ValueError("Each subtask needs its own id.")
    places = asyncio.Semaphore(limits.concurrency)

    async def worker(task: Task) -> Outcome:
        async with places:
            start = time.monotonic()
            steps = 0

            def outcome(status: str, **more) -> Outcome:
                return Outcome(task, status, steps, time.monotonic() - start, **more)

            async def loop() -> Outcome:
                nonlocal steps
                notes: list[Note] = []
                refused = ""
                while steps < limits.steps:
                    steps += 1
                    try:
                        result = await step(task, tuple(notes))
                        refused = problem_in(result, limits) if isinstance(result, Summary) else ""
                    except Exception as error:  # a worker may fail in any way
                        return outcome("error", reason=f"{type(error).__name__}: {error}")
                    if isinstance(result, Summary) and not refused:
                        return outcome("ok", summary=result)
                    # A refused summary costs a step, and the worker learns what to correct.
                    notes.append(Note(refused) if refused else result)
                return outcome("step_cap", reason=f"no result after {steps} steps. {refused}".strip())

            try:
                return await asyncio.wait_for(loop(), limits.seconds)
            except asyncio.TimeoutError:
                return outcome("timeout", reason=f"no result after {limits.seconds:g} seconds")

    return list(await asyncio.gather(*(worker(task) for task in tasks)))


def synthesis(outcomes: Sequence[Outcome]) -> str:
    """Combine the summaries. The code adds the failed subtasks, so no model can leave them out."""
    good = [o for o in outcomes if o.status == "ok"]
    bad = [o for o in outcomes if o.status != "ok"]
    result = "Complete" if not bad else "Partial" if good else "No result"
    lines = [f"**Result**: {result}, {len(good)} of {len(outcomes)} subtasks answered", "", "## Findings"]
    for o in good:
        sources = ", ".join(one_line(source) for source in o.summary.sources if source.strip())
        lines.append(f"- **{o.task.id}**: {one_line(o.summary.text)} ({sources})")
    lines += [] if good else ["None."]
    lines += ["", "## Not answered"]
    lines += [f"- **{o.task.id}** ({o.status}): {o.task.question} Reason: {one_line(o.reason)}" for o in bad]
    lines += [] if bad else ["None."]
    return "\n".join(lines)


# ---------- demo ----------

DEMO_TASKS = [
    Task("P-01", "Who can reverse a payment with a wrong reference?"),
    Task("P-02", "What happens when a payment is recorded on the wrong account?"),
    Task("P-03", "Which dates matter between payment and posting?"),
    Task("P-04", "How do repeated debits happen?"),
    Task("P-05", "How long may a bank take to correct an error?"),
]
# From context-research.md of the bill payment case.
DEMO_ANSWERS = {
    "P-01": Summary("In one Australian scheme, only the biller decides on a reversal.", ("C-07",)),
    "P-02": Summary("In US auto loans, wrong posting led to late fees and extra interest.", ("C-04",)),
}


async def demo_step(task: Task, notes: Sequence[Note]) -> Note | Summary:
    await asyncio.sleep(0.1)
    if task.id == "P-03":
        await asyncio.sleep(60)  # hangs
    if task.id == "P-05":
        raise ConnectionError("the page refused access")
    if task.id == "P-04" or not notes:
        return Note("searched again")  # P-04 never stops searching
    return DEMO_ANSWERS[task.id]


async def demo() -> None:
    limits = Limits(concurrency=2, seconds=1, steps=4)
    print(f"{len(DEMO_TASKS)} subtasks, {limits}\n")
    running = 0

    async def watched(task: Task, notes: Sequence[Note]) -> Note | Summary:
        nonlocal running
        running += 1
        print(f"{task.id} step {len(notes) + 1}   working now: {running}")
        try:
            return await demo_step(task, notes)
        finally:
            running -= 1

    outcomes = await fan_out(DEMO_TASKS, watched, limits)
    print()
    for o in outcomes:
        print(f"{o.task.id}  {o.status:<9} {o.steps} steps  {o.seconds:.1f} s")
    print(f"\n{synthesis(outcomes)}")


if __name__ == "__main__":
    asyncio.run(demo())
