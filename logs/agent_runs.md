# agent_runs (example)

> **Example data, not real runs.** It shows what `agent_runs.md` looks like. All errors, costs, and times are invented.

## 2027-01-04T14:19:05+07:00 example-01

```json
{
  "type": "agent_run",
  "run_id": "example-01",
  "agent": "issue-solver",
  "timestamp": "2027-01-04T14:19:05+07:00",
  "error": "GitHub returned 404 for commits (branch add-log-tracking)",
  "error_type": "input",
  "exit": "finished",
  "detail": "The branch was merged in pull request #2 and then deleted. Use main, or restore it: git branch add-log-tracking b06f47f",
  "steps": 5,
  "failed_plans": 0,
  "refused_answers": 0,
  "dollars": 0.06,
  "seconds": 24.8
}
```

## 2027-01-04T19:26:05+07:00 example-02

```json
{
  "type": "agent_run",
  "run_id": "example-02",
  "agent": "issue-solver",
  "timestamp": "2027-01-04T19:26:05+07:00",
  "error": "GitHub returned 403 for branches: API rate limit exceeded",
  "error_type": "temporary",
  "exit": "finished",
  "detail": "Wait until the limit resets, or add github_token to config.yml.",
  "steps": 4,
  "failed_plans": 0,
  "refused_answers": 0,
  "dollars": 0.05,
  "seconds": 19.3
}
```

## 2027-01-05T00:33:05+07:00 example-03

```json
{
  "type": "agent_run",
  "run_id": "example-03",
  "agent": "issue-solver",
  "timestamp": "2027-01-05T00:33:05+07:00",
  "error": "MCP server fetch-commits: Connection closed",
  "error_type": "setup",
  "exit": "escalate",
  "detail": "uv is not installed. Approve this command? winget install --id astral-sh.uv",
  "steps": 6,
  "failed_plans": 0,
  "refused_answers": 0,
  "dollars": 0.08,
  "seconds": 31.5
}
```

## 2027-01-05T05:40:05+07:00 example-04

```json
{
  "type": "agent_run",
  "run_id": "example-04",
  "agent": "issue-solver",
  "timestamp": "2027-01-05T05:40:05+07:00",
  "error": "delete_branch: main is the default branch, so it is not deleted.",
  "error_type": "refused",
  "exit": "escalate",
  "detail": "A safety rule protects main. Which branch did you want to delete?",
  "steps": 3,
  "failed_plans": 0,
  "refused_answers": 0,
  "dollars": 0.03,
  "seconds": 12.1
}
```

## 2027-01-05T10:47:05+07:00 example-05

```json
{
  "type": "agent_run",
  "run_id": "example-05",
  "agent": "issue-solver",
  "timestamp": "2027-01-05T10:47:05+07:00",
  "error": "model_decision.py: No Anthropic key found",
  "error_type": "code",
  "exit": "finished",
  "detail": "The path to config.yml is wrong after the file was moved. Change parent to parents[2].",
  "steps": 9,
  "failed_plans": 1,
  "refused_answers": 1,
  "dollars": 0.17,
  "seconds": 58.4
}
```

## 2027-01-05T15:54:05+07:00 example-06

```json
{
  "type": "agent_run",
  "run_id": "example-06",
  "agent": "issue-solver",
  "timestamp": "2027-01-05T15:54:05+07:00",
  "error": "git push failed: rejected (fetch first)",
  "error_type": "unknown",
  "exit": "no_progress",
  "detail": "find_commits [\"push\"] gave the same result 3 times.",
  "steps": 7,
  "failed_plans": 1,
  "refused_answers": 0,
  "dollars": 0.09,
  "seconds": 36.0
}
```

## 2027-01-05T21:01:05+07:00 example-07

```json
{
  "type": "agent_run",
  "run_id": "example-07",
  "agent": "issue-solver",
  "timestamp": "2027-01-05T21:01:05+07:00",
  "error": "Tests fail sometimes, but not always",
  "error_type": "unknown",
  "exit": "escalate",
  "detail": "3 plans failed. Last problem: no commit has the text 'flaky'.",
  "steps": 8,
  "failed_plans": 3,
  "refused_answers": 0,
  "dollars": 0.14,
  "seconds": 49.7
}
```

## 2027-01-06T02:08:05+07:00 example-08

```json
{
  "type": "agent_run",
  "run_id": "example-08",
  "agent": "issue-solver",
  "timestamp": "2027-01-06T02:08:05+07:00",
  "error": "fetch_commits is slow",
  "error_type": "unknown",
  "exit": "step_cap",
  "detail": "Stopped after 20 model calls.",
  "steps": 20,
  "failed_plans": 2,
  "refused_answers": 0,
  "dollars": 0.41,
  "seconds": 171.2
}
```
