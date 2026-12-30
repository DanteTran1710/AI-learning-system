"""Checkpoints of issue-solver: continue a run after a crash (AG09).

Each run has its own small database with the newest state. The database stays locked while
the run is active, and the system removes the lock when the process ends or crashes. So two
processes can never continue the same run at the same time.
"""

import json
import re
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

RUNS = Path(__file__).resolve().parents[1] / "data" / "runs"  # ignored by git
RUN_ID = re.compile(r"[a-z0-9-]{1,60}")


class RunError(Exception):
    """The run cannot start or continue. The message says why."""


class Run:
    """The saved state of one run."""

    def __init__(self, run_id: str, folder: Path, must_exist: bool) -> None:
        if not RUN_ID.fullmatch(run_id):
            raise RunError(f"{run_id!r} is not a run id.")
        self.id = run_id
        file = folder / f"{run_id}.db"
        if must_exist and not file.exists():
            raise RunError(f"There is no run {run_id}.")
        folder.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(file, timeout=0, isolation_level=None)
        try:
            self._connection.execute("PRAGMA locking_mode = EXCLUSIVE")
            self._connection.execute("BEGIN EXCLUSIVE")
            self._connection.execute("CREATE TABLE IF NOT EXISTS data (name TEXT PRIMARY KEY, value TEXT)")
            self._connection.execute("COMMIT")
        except sqlite3.OperationalError:
            self.close()
            raise RunError(f"The run {run_id} is still active in another process.") from None

    @classmethod
    def start(cls, settings: dict[str, Any], folder: Path = RUNS) -> "Run":
        """Create a run. The settings are needed to continue it later."""
        run = cls(f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}", folder, must_exist=False)
        run._write("settings", settings)
        return run

    @classmethod
    def resume(cls, run_id: str, version: str, folder: Path = RUNS) -> "Run":
        run = cls(run_id, folder, must_exist=True)
        settings = run.settings
        if not settings or settings.get("version") != version:
            run.close()
            raise RunError(f"The run {run_id} was made with another version of the agent. Start a new run.")
        return run

    @property
    def settings(self) -> dict[str, Any] | None:
        return self._read("settings")

    def load(self) -> dict[str, Any] | None:
        return self._read("state")

    def save(self, state: dict[str, Any]) -> None:
        """Replace the state in one transaction: a crash leaves the old or the new state."""
        self._write("state", state)

    def key(self, step: str) -> str:
        """The idempotency key of one side effect. It is the same after the run is resumed."""
        return f"{self.id}:{step}"

    def close(self) -> None:
        self._connection.close()

    def _read(self, name: str) -> dict[str, Any] | None:
        row = self._connection.execute("SELECT value FROM data WHERE name = ?", (name,)).fetchone()
        return json.loads(row[0]) if row else None

    def _write(self, name: str, value: dict[str, Any]) -> None:
        self._connection.execute(
            "INSERT INTO data VALUES (?, ?) ON CONFLICT (name) DO UPDATE SET value = excluded.value",
            (name, json.dumps(value, ensure_ascii=False)),
        )
