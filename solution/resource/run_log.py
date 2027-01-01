"""One log entry for every agent run, with the type of its error.

The log is logs/agent_runs.md, with the same JSON style as the other logs. It goes to GitHub,
so a text that looks like a credential is hidden.

Count the runs by error type and by exit:
  uv run --no-project solution/resource/run_log.py
"""

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from checkpoint import RUNS
from memory import has_secret

LOG_FILE = Path(__file__).resolve().parents[2] / "logs" / "agent_runs.md"
MAX_TEXT = 300  # characters
ENTRY = re.compile(r"^```json\n(.*?)\n```$", re.DOTALL | re.MULTILINE)


def safe(value: str) -> str:
    if has_secret(value):
        return "[Hidden: looks like a credential]"
    value = " ".join(value.split())
    return value if len(value) <= MAX_TEXT else f"{value[:MAX_TEXT]}..."


def read_log(file: Path = LOG_FILE) -> list[dict[str, Any]]:
    if not file.exists():
        return []
    return [json.loads(entry) for entry in ENTRY.findall(file.read_text(encoding="utf-8"))]


def log_run(run_id: str, error: str, result: Any, file: Path = LOG_FILE) -> bool:
    """Add one entry. Return False when this run already has one, e.g. after a resume."""
    if any(entry["run_id"] == run_id for entry in read_log(file)):
        return False
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    entry = {
        "type": "agent_run",
        "run_id": run_id,
        "agent": "issue-solver",
        "timestamp": now,
        "error": safe(error),
        "error_type": result.error_type,
        "exit": result.exit,
        "detail": safe(result.detail),
        "steps": result.steps,
        "failed_plans": result.failed_plans,
        "refused_answers": len(result.refusals),
        "dollars": result.dollars,
        "seconds": result.seconds,
    }
    file.parent.mkdir(parents=True, exist_ok=True)
    title = "" if file.exists() else "# agent_runs\n"
    text = json.dumps(entry, indent=2, ensure_ascii=False)
    with file.open("a", encoding="utf-8") as log:
        log.write(f"{title}\n## {now} {run_id}\n\n```json\n{text}\n```\n")
    return True


def summary(entries: list[dict[str, Any]], run_ids: list[str]) -> str:
    """Count the runs. run_ids are all runs that were started, also those that crashed."""
    logged = {entry["run_id"] for entry in entries}
    unfinished = sorted(set(run_ids) - logged)
    lines = [f"Runs with a result: {len(entries)}, ${sum(entry['dollars'] for entry in entries):.2f}"]
    for title, field in (("Error type", "error_type"), ("Exit", "exit")):
        lines += ["", f"{title}:"]
        lines += [f"  {name:<12} {n}" for name, n in Counter(e[field] for e in entries).most_common()]
    if unfinished:
        lines += ["", "Started, but without a result (crashed or still active):"]
        lines += [f"  {run_id}" for run_id in unfinished]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(summary(read_log(), [file.stem for file in RUNS.glob("*.db")]))
