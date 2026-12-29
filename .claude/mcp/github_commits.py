# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2.4,<3", "httpx2>=2.10,<3", "pyyaml>=6,<7"]
# ///
"""Custom MCP server that declares one read-only tool: fetch_commits.

Run:  uv run --script .claude/mcp/github_commits.py
Env:  GITHUB_REPO  owner/name of the repository (required)
Token: github_token in config.yml at the project root (optional for a public repository)
"""

import asyncio
import os
from pathlib import Path
from typing import Any

import httpx2
import yaml
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

REPO = os.environ.get("GITHUB_REPO", "")
CONFIG_FILE = Path(__file__).resolve().parents[2] / "config.yml"
PAGE_SIZE = 100

mcp = MCPServer("fetch-commits", version="1.0.0", log_level="WARNING")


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
async def fetch_commits(branch: str | None = None, since: str | None = None) -> dict[str, Any]:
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


if __name__ == "__main__":
    mcp.run()
