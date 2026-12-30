"""Long-term memory of issue-solver: small facts that stay after a run (AG08).

One Memory object belongs to one user. The code sets the user, the source, and the date;
the model only chooses the key and the fact. Saving a known key replaces the old fact.
Credentials are refused here, so no caller can store them.

Look at or delete the facts of a user:
  uv run --no-project solution/resource/memory.py --user NAME list
  uv run --no-project solution/resource/memory.py --user NAME forget KEY
"""

import argparse
import getpass
import re
import sqlite3
import sys
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from plan import record, text

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "solution" / "data" / "memory.db"  # ignored by git
CONFIG_FILE = ROOT / "config.yml"

MAX_FACT = 500  # characters
MAX_FACTS = 200  # for one user
USER = re.compile(r"[\w.@-]{1,100}")
KEY = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")

SECRETS = [
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bsk-[\w-]{16,}",  # Anthropic and similar API keys
        r"\bgh[pousr]_\w{16,}|\bgithub_pat_\w{16,}",
        r"\bglpat-[\w-]{16,}|\bxox[a-z]-[\w-]{10,}|\bAIza[\w-]{30,}",
        r"\b(AKIA|ASIA)[A-Z0-9]{16}\b",
        r"\beyJ[\w-]{8,}\.[\w-]{8,}",  # JSON Web Token
        r"-----BEGIN [A-Z ]*PRIVATE KEY",
        r"\b(bearer|basic)\s+[\w.~+/=-]{12,}",
        r"://[^\s/:@]+:[^\s/@]+@",  # https://user:password@host
        r"(password|passwd|pwd|passphrase|secret|token|api[ _-]?key|credentials?|mật khẩu)[\"']?\s*[:=]\s*\S",
        r"(password|passwd|passphrase|mật khẩu)\s+(is|was|là)\s+\S",
    )
]
# A long text without spaces, or 40 characters that can include "/" (the form of an AWS key).
# It counts as random when it has small letters, capital letters, and digits. A commit id has
# no capital letters, and a link has parts that are shorter or have other characters.
LONG_TEXT = re.compile(r"[A-Za-z0-9+_=-]{32,}|(?<![\w/+=.-])[A-Za-z0-9/+]{40}(?![\w/+=.-])")


class MemoryRefused(ValueError):
    """The fact was not saved. The message says why, and never repeats a secret."""


@dataclass(frozen=True)
class Fact:
    key: str
    fact: str
    source: str
    updated: str


def config_values() -> list[str]:
    """The keys and tokens in config.yml, to find them even when they have an unknown form."""
    if not CONFIG_FILE.exists():
        return []
    lines = CONFIG_FILE.read_text(encoding="utf-8").splitlines()
    values = (line.partition(":")[2].strip().strip("\"'") for line in lines if not line.startswith("#"))
    return [value for value in values if len(value) >= 8]


def looks_random(value: str) -> bool:
    return all(re.search(kind, value) for kind in ("[a-z]", "[A-Z]", "[0-9]"))


def has_secret(value: str) -> bool:
    return (
        any(pattern.search(value) for pattern in SECRETS)
        or any(looks_random(part) for part in LONG_TEXT.findall(value))
        or any(secret in value for secret in config_values())
    )


class Memory:
    """The memory of one user. It cannot read or change the facts of another user."""

    def __init__(self, user: str, database: Path = DATABASE) -> None:
        if not USER.fullmatch(user):
            raise ValueError("The user name can have letters, digits, and . _ @ - only.")
        self._user = user.casefold()
        self._database = database

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self._database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self._database, timeout=5)) as connection, connection:
            # The primary key makes it impossible to have two facts for one key.
            connection.execute(
                "CREATE TABLE IF NOT EXISTS facts (user TEXT, key TEXT, fact TEXT NOT NULL, "
                "source TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY (user, key))"
            )
            # The keys of the changes that are done, so that a resumed run does not repeat them.
            connection.execute("CREATE TABLE IF NOT EXISTS applied (id TEXT PRIMARY KEY, answer TEXT)")
            yield connection

    def facts(self) -> list[Fact]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT key, fact, source, updated FROM facts WHERE user = ? ORDER BY key", (self._user,)
            ).fetchall()
        return [Fact(*row) for row in rows]

    def save(self, key: str, fact: str, source: str, once: str | None = None) -> str:
        """Add a fact, or replace the fact that has this key.

        once is an idempotency key. A second call with it changes nothing and returns the
        first answer.
        """
        if once:
            with self._connect() as connection:
                row = connection.execute("SELECT answer FROM applied WHERE id = ?", (once,)).fetchone()
            if row:
                return row[0]
        key, fact, source = key.strip(), " ".join(fact.split()), " ".join(source.split())
        # First, so that no other message can repeat a secret.
        if has_secret(f"{key}\n{fact}\n{source}"):
            raise MemoryRefused("This looks like a credential. Credentials are never saved.")
        if not KEY.fullmatch(key) or len(key) > 60:
            raise MemoryRefused("The key needs small letters, digits, and hyphens, e.g. main-branch.")
        if not fact or len(fact) > MAX_FACT:
            raise MemoryRefused(f"The fact needs 1 to {MAX_FACT} characters.")
        if not source:
            raise MemoryRefused("The fact has no source.")

        known = {item.key: item.fact for item in self.facts()}
        same = [old for old, value in known.items() if old != key and value.casefold() == fact.casefold()]
        if same:
            raise MemoryRefused(f"This fact is already saved as {same[0]}.")
        if key not in known and len(known) >= MAX_FACTS:
            raise MemoryRefused(f"The memory is full ({MAX_FACTS} facts). Update a fact instead.")

        answer = f"Updated {key}." if key in known else f"Saved {key}."
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # One transaction: after a crash, the fact and its idempotency key are both there or
        # both missing.
        with self._connect() as connection:
            if once:
                connection.execute("INSERT INTO applied VALUES (?, ?)", (once, answer))
            connection.execute(
                "INSERT INTO facts VALUES (?, ?, ?, ?, ?) ON CONFLICT (user, key) DO UPDATE SET "
                "fact = excluded.fact, source = excluded.source, updated = excluded.updated",
                (self._user, key, fact, source, now),
            )
        return answer

    def recall(self, query: str = "") -> str:
        """Return the facts that contain one of the words, or all facts."""
        words = query.casefold().split()
        found = [
            f"- {item.key}: {item.fact} (source: {item.source}; date: {item.updated})"
            for item in self.facts()
            if not words or any(word in f"{item.key} {item.fact}".casefold() for word in words)
        ]
        if not found:
            return "Nothing found."
        return "\n".join(["Facts from earlier runs. They can be old, so check them first.", *found])

    def forget(self, key: str) -> bool:
        """Delete a fact. Only for people: the model has no tool for it."""
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM facts WHERE user = ? AND key = ?", (self._user, key))
            return cursor.rowcount > 0


MEMORY_TOOLS: list[dict[str, Any]] = [
    {
        "name": "recall_memory",
        "description": "Read facts that were saved in earlier runs.",
        "strict": True,
        "input_schema": record(query=text("Words to look for, or an empty string for all facts.")),
    },
    {
        "name": "save_memory",
        "description": (
            "Save one fact that will help to solve later issues in this project. When a fact changed, use "
            "its existing key: this replaces the old fact. Never save credentials or personal data."
        ),
        "strict": True,
        "input_schema": record(
            key=text("Short name in small letters with hyphens, e.g. main-branch."),
            fact=text(f"One fact in one or two sentences, at most {MAX_FACT} characters."),
            quote=text("The text that proves the fact, copied exactly from a tool output of this run."),
        ),
    },
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Look at or delete the saved facts of one user.")
    parser.add_argument("--user", default=getpass.getuser())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("forget").add_argument("key")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    memory = Memory(args.user)
    if args.command == "list":
        print(memory.recall())
    elif memory.forget(args.key):
        print(f"Deleted {args.key}.")
    else:
        sys.exit(f"There is no fact {args.key!r}.")


if __name__ == "__main__":
    main()
