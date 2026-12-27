---
name: log-tracking
description: >-
  Track the owner, version, and release evaluation of the project's skills in a
  changelog for each skill. Use this skill every time a file under
  .claude/skills/ is created, edited, renamed, or removed, and when the user
  asks who owns a skill, which version it is, what changed, or whether it is
  ready to release, even if they only say "update the skill" and never mention
  a log.
compatibility: Node.js 18+. The automatic reminder is a Stop hook in .claude/settings.json.
---

# Log tracking

Each skill has a `CHANGELOG.md` beside its `SKILL.md`. It records the owner, the version, what changed, and whether that version is ready to use. The script writes this file, so the format, version numbers, and decisions stay consistent.

Run the commands from the project root.

## Steps

### 1. Find the changes

```bash
node .claude/skills/log-tracking/scripts/log.js status
```

- **up to date**: nothing to do.
- **modified**: files changed since the last entry.
- **not tracked**: no changelog yet. The first entry becomes version 1.0.0.

For each skill that is not up to date, use `git diff` and `git status` on its folder to see what changed. Log once, when the work on the skill is finished, not after every edit.

### 2. Choose the version type

| Type | Use when | Example |
|---|---|---|
| major | Existing use can break | A script argument is renamed, or the output format changes |
| minor | Something new works, and existing use is unaffected | A new step, script, or trigger |
| patch | The behavior stays the same or is corrected | A bug fix, clearer wording |

If several apply, use the highest.

### 3. Evaluate the release

Run the checks before writing the entry. Record what you observed, not what you expect.

| Check | Question | How to check |
|---|---|---|
| structure | Is the skill well formed? | The script checks this itself |
| triggering | Does the description match the right requests, and only those? | Compare it with 2 requests that should trigger it and 2 similar ones that should not |
| behavior | Does the skill give the expected result? | Run a prompt from `evals/evals.json`, or a realistic request |
| scripts | Do the changed scripts work, including on bad input? | Run them |
| compatibility | Do existing uses, links, and agents still work? | Search `.claude/` for the skill's name and changed paths |

Results are `pass`, `fail`, `not run`, or `n/a`. Match the effort to the change: for a wording fix, `not run` or `n/a` with a reason is fine.

The script sets the decision from the results:

- **Released**: every check is `pass` or `n/a`.
- **Released with notes**: something was `not run`.
- **Held**: something failed. Fix it and log again, or tell the user not to rely on this version.

### 4. Write the entry

Write a JSON file in a temporary folder, following [references/entry-format.md](references/entry-format.md), then run:

```bash
node .claude/skills/log-tracking/scripts/log.js add <skill> <temp>/entry.json
```

Run `status` again to confirm that the skill is up to date.

## Best practices

### Do

- **Perspective**: Write each change for the people who use the skill: what they will notice.
- **Value**: Focus on the effect of the change, not on the edit. Git already shows which lines changed.
- **Clear criteria**: Give evidence that is clear and easy to check: what was run, and what happened.
- **Consistency**: Use the same version rules, check names, and results for every skill.
- **Approval**: Ask the skill's owner to approve a new version. "Released" means that the checks passed, not that the owner approved it.
- **Edge cases**: Test the skill on bad input and unusual requests, not only on the normal case.
- **Traceability**: Link the change to its reason: the request, the defect, or the goal behind it.
- **Learning**: When a released version turns out to have a problem, fix it and log a new version that says what was learned.
- **Testability**: Choose checks that could fail because of this change. A test that is sure to pass shows nothing.

### Don't

- **Wording**: Do not use vague or technical descriptions such as "refactored" or "various fixes".
- **Over-detail**: Do not list every small edit, or claim more than was tested.
- **Long work**: Do not collect weeks of changes in one entry. Log when a piece of work is finished.
- **Quality needs**: Do not forget the effects on compatibility, security, and speed.
- **Skipped criteria**: Do not skip the evaluation, or reuse the evidence of an earlier version.
- **Dependencies**: Do not copy one entry to several skills. Each has its own version, risks, and evidence.
- **Ignored errors**: Do not hide a failed check or one that was not run.
- **Size**: Do not put unrelated changes in one version when they can be released separately.
- **Uncontrolled change**: Do not change the owner, or edit an old entry, without the owner's decision.

## Gotchas

- The owner is the person responsible for the skill, not whoever made the last edit. It stays the same until an entry names a new one. Change it only when the user says so.
- Never record `pass` for a check that you did not run. A false pass is worse than `not run`, because nobody will look again.
- A deleted skill takes its changelog with it. The history stays in Git; mention the removal in the commit message.
- The changelog covers skills only, not agents or documents.

## Output

Report one line for each skill: name, old version to new version, and decision. List every check that failed or was not run.
