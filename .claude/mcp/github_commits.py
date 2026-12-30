# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2.4,<3", "httpx2>=2.10,<3", "pyyaml>=6,<7"]
# ///
"""Custom MCP server with four tools.

fetch_commits  read-only, reads commits from the GitHub API
push_changes   commits all local changes and pushes the current branch
list_branches  lists local and GitHub branches
delete_branch  deletes one merged branch, locally and on GitHub

Run:  uv run --script .claude/mcp/github_commits.py
Env:  GITHUB_REPO  owner/name of the repository (required)
Token: github_token in config.yml at the project root (optional for a public repository).
       Only fetch_commits logs in with it. The other tools use the login saved in git.
Logs:  every tool call is added as a JSON entry to a file in logs/ (ignored by git):
       tool_result.md    calls that worked
       is_error_tool.md  calls that failed
"""

import asyncio
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import httpx2
import yaml
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

REPO = os.environ.get("GITHUB_REPO", "")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_FILE = PROJECT_ROOT / "config.yml"
LOG_DIR = PROJECT_ROOT / "logs"
PAGE_SIZE = 100

# Every tool has this argument. Only the log uses it.
PromptDescription = Annotated[
    str, Field(description="One sentence that says what the user asked for. It is saved in the log.")
]


def write_log(kind: str, tool: str, prompt_description: str, result: Any) -> None:
    """Add one JSON entry to logs/<kind>.md. A log problem never stops the tool."""
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    entry = {
        "type": kind,
        "tool": tool,
        "prompt_description": prompt_description,
        "timestamp": now,
        "result": result,
    }
    try:
        text = json.dumps(entry, indent=2, ensure_ascii=False, default=str)
        try:
            token = read_token()
        except ToolError:
            token = ""
        if token:
            text = text.replace(token, "[REDACTED]")
        LOG_DIR.mkdir(exist_ok=True)
        file = LOG_DIR / f"{kind}.md"
        title = "" if file.exists() else f"# {kind}\n"
        with file.open("a", encoding="utf-8") as log:
            log.write(f"{title}\n## {now} {tool}\n\n```json\n{text}\n```\n")
    except (OSError, ValueError) as err:
        print(f"Could not write the {kind} log: {err}", file=sys.stderr)


class LoggedMCPServer(MCPServer):
    """MCP server that logs the result or the error of every tool call."""

    async def call_tool(self, name: str, arguments: dict[str, Any], context: Any = None) -> Any:
        prompt = str(arguments.get("prompt_description", ""))
        try:
            result = await super().call_tool(name, arguments, context)
        except Exception as err:
            write_log("is_error_tool", name, prompt, str(err))
            raise
        write_log("tool_result", name, prompt, result.structured_content)
        return result


mcp = LoggedMCPServer("fetch-commits", version="1.3.0", log_level="WARNING")


def read_token() -> str:
    """Read github_token from config.yml, or return "" when it is not set."""
    if not CONFIG_FILE.exists():
        return ""
    try:
        config = yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        # The parser error can quote the file, so do not pass it on.
        raise ToolError("config.yml is not valid YAML.") from None
    return str((config or {}).get("github_token") or "")


async def get_all(client: httpx2.AsyncClient, route: str, **params: str) -> list[dict[str, Any]]:
    """Read every page of a GitHub list endpoint."""
    items: list[dict[str, Any]] = []
    page = 1
    while True:
        try:
            res = await client.get(route, params={**params, "per_page": PAGE_SIZE, "page": page})
        except httpx2.HTTPError as err:
            raise ToolError(f"Could not reach GitHub: {err!r}") from err
        if res.is_error:
            raise ToolError(f"GitHub returned {res.status_code} for {route}: {res.text[:300]}")
        batch = res.json()
        items += batch
        if len(batch) < PAGE_SIZE:
            return items
        page += 1


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True))
async def fetch_commits(
    prompt_description: PromptDescription, branch: str | None = None, since: str | None = None
) -> dict[str, Any]:
    """Fetch every commit of the configured GitHub repository, newest first.

    Reads GitHub directly, so commits that were not pushed are not included.

    Args:
        branch: Only this branch. Default: all branches.
        since: Only commits after this ISO 8601 time, e.g. 2026-12-01T00:00:00Z.
    """
    if not REPO:
        raise ToolError("GITHUB_REPO is not set. Use the form owner/name.")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "fetch-commits-mcp"}
    if token := read_token():
        headers["Authorization"] = f"Bearer {token}"

    async with httpx2.AsyncClient(
        base_url=f"https://api.github.com/repos/{REPO}/", headers=headers, timeout=30
    ) as client:
        names = [branch] if branch else [b["name"] for b in await get_all(client, "branches")]
        extra = {"since": since} if since else {}
        limit = asyncio.Semaphore(5)  # at most 5 branches at the same time

        async def branch_commits(name: str) -> list[dict[str, Any]]:
            async with limit:
                return await get_all(client, "commits", sha=name, **extra)

        results = await asyncio.gather(*(branch_commits(n) for n in names))

    commits: dict[str, dict[str, Any]] = {}
    for name, found in zip(names, results):
        for c in found:
            entry = commits.setdefault(
                c["sha"],
                {
                    "sha": c["sha"],
                    "date": c["commit"]["committer"]["date"],
                    "author": c["commit"]["author"]["name"],
                    "message": c["commit"]["message"],
                    "branches": [],
                },
            )
            entry["branches"].append(name)

    ordered = sorted(commits.values(), key=lambda c: c["date"], reverse=True)
    return {"repo": REPO, "count": len(ordered), "commits": ordered}


async def git(*args: str, stdin: str = "", ok: tuple[int, ...] = (0,)) -> str:
    """Run git in the project and return its output. Never waits for a login prompt."""
    try:
        res = await asyncio.to_thread(
            subprocess.run,
            ["git", *args],
            cwd=PROJECT_ROOT,
            input=stdin,  # also keeps git away from the MCP stdin stream
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
        )
    except FileNotFoundError:
        raise ToolError("git is not installed or not on PATH.") from None
    except subprocess.TimeoutExpired:
        raise ToolError(f"git {args[0]} took longer than 120 seconds.") from None
    if res.returncode not in ok:
        raise ToolError(f"git {args[0]} failed: {(res.stderr or res.stdout).strip()[-1000:]}")
    return res.stdout.strip()


@mcp.tool(
    annotations=ToolAnnotations(
        read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True
    )
)
async def push_changes(message: str, prompt_description: PromptDescription) -> dict[str, Any]:
    """Commit ALL local changes, including new files, and push the current branch to origin.

    Use only when the user asks to push. Review git status and the diff first.
    Files ignored by git are not included. Never force-pushes. When there is
    nothing to commit, it pushes the commits that were not pushed yet.

    Args:
        message: Commit message that describes the changes.
    """
    if not message.strip():
        raise ToolError("The commit message is empty.")
    branch = await git("branch", "--show-current")
    if not branch:
        raise ToolError("No branch is checked out (detached HEAD).")

    await git("add", "--all")
    if token := read_token():
        # The token goes through stdin so that it does not show in the process list.
        leaks = await git("grep", "--cached", "-l", "-F", "-f", "-", stdin=token + "\n", ok=(0, 1))
        if leaks:
            raise ToolError(f"Stopped before the commit: github_token is in {leaks}. Remove it first.")

    files = (await git("diff", "--cached", "--name-only")).splitlines()
    if files:
        await git("commit", "--file=-", stdin=message)
    try:
        await git("push", "--set-upstream", "origin", f"HEAD:refs/heads/{branch}")
    except ToolError as err:
        raise ToolError(f"{err}\nThe changes are committed locally but not pushed.") from None
    return {"branch": branch, "commit": await git("rev-parse", "HEAD"), "committed_files": files}


async def read_branches() -> tuple[str, dict[str, dict[str, Any]]]:
    """Return the default branch and every branch, after updating from origin."""
    await git("fetch", "--prune", "origin")
    head = await git("ls-remote", "--symref", "origin", "HEAD")
    prefix = "ref: refs/heads/"
    if not head.startswith(prefix):
        raise ToolError("Could not find the default branch of origin.")
    default = head.splitlines()[0].removeprefix(prefix).split("\t")[0]
    current = await git("branch", "--show-current")

    branches: dict[str, dict[str, Any]] = {}
    for side, root in (("local", "refs/heads/"), ("remote", "refs/remotes/origin/")):
        for line in (await git("for-each-ref", "--format=%(refname) %(objectname)", root)).splitlines():
            ref, sha = line.split(" ")
            name = ref.removeprefix(root)
            if side == "remote" and name == "HEAD":
                continue
            branch = branches.setdefault(
                name,
                {
                    "name": name,
                    "default": name == default,
                    "current": name == current,
                    "local": None,
                    "remote": None,
                    "unmerged_commits": 0,
                },
            )
            branch[side] = sha
            missing = int(await git("rev-list", "--count", ref, f"^refs/remotes/origin/{default}"))
            branch["unmerged_commits"] = max(branch["unmerged_commits"], missing)
    return default, branches


@mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=True))
async def list_branches(prompt_description: PromptDescription) -> dict[str, Any]:
    """List every branch, both on this computer and on GitHub (origin).

    "local" and "remote" are the latest commit on each side, or null when the
    branch is not there. "unmerged_commits" counts the commits that are not in
    the default branch on GitHub.
    """
    default, branches = await read_branches()
    ordered = sorted(branches.values(), key=lambda b: (not b["default"], b["name"]))
    return {"default_branch": default, "count": len(ordered), "branches": ordered}


@mcp.tool(
    annotations=ToolAnnotations(
        read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=True
    )
)
async def delete_branch(branch_name: str, prompt_description: PromptDescription) -> dict[str, Any]:
    """Delete one branch, both on this computer and on GitHub (origin).

    Use only when the user asks to delete this branch. Refuses the default
    branch, the current branch, and a branch with commits that are not in the
    default branch. The result has the commit needed to restore the branch.

    Args:
        branch_name: Exact name from list_branches, without "origin/".
    """
    default, branches = await read_branches()
    branch = branches.get(branch_name)
    if branch is None:
        raise ToolError(f"There is no branch {branch_name!r}. Branches: {', '.join(sorted(branches))}")
    if branch["default"]:
        raise ToolError(f"{branch_name} is the default branch, so it is not deleted.")
    if branch["current"]:
        raise ToolError(f"{branch_name} is checked out. Switch to another branch first.")
    if branch["unmerged_commits"]:
        raise ToolError(
            f"{branch_name} has {branch['unmerged_commits']} commit(s) that are not in {default}, "
            "so it is not deleted."
        )

    # Local first: if it fails, GitHub is not changed.
    if branch["local"]:
        await git("branch", "-D", "--", branch_name)
    if branch["remote"]:
        ref = f"refs/heads/{branch_name}"
        try:
            # The lease stops the delete when somebody pushed to the branch in the meantime.
            await git("push", f"--force-with-lease={ref}:{branch['remote']}", "origin", f":{ref}")
        except ToolError as err:
            done = "The local branch is deleted, but" if branch["local"] else "Nothing is deleted:"
            raise ToolError(f"{err}\n{done} the branch is still on GitHub.") from None
    return {
        "deleted": branch_name,
        "deleted_local_commit": branch["local"],
        "deleted_remote_commit": branch["remote"],
    }


if __name__ == "__main__":
    mcp.run()
