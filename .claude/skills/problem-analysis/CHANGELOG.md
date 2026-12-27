# Changelog: problem-analysis

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| Dante Tran | 1.3.0 | Released with notes | 2026-12-27 |

<!-- fingerprint: 1de36a79208a9dcc -->

## 1.3.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Removed the Logic section (the "if, then" decision rules) from the best practices, because the owner found it unnecessary. The Do and Don't rules are unchanged

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (365 characters), length (121 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run since the best practices were added in 1.1.0 |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | Nothing in .claude/ refers to the removed section; steps, commands, and output are unchanged |

## 1.2.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Best practices are now 9 Do and 9 Don't rules, with the same themes in every skill. They replace the behavior and action tables of 1.1.0; the decision rules stay
- The owner of the problem approves the conclusion and the fix

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (365 characters), length (132 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run with the new rules; they were only read against the steps, decision rules, and gotchas for conflicts |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | The business-analysis agent lists this skill; its name, steps, and output template are unchanged |

## 1.1.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Added best practices: do and don't for behavior and action, and decision rules for tied causes, intermittent problems, and ongoing harm

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (365 characters), length (125 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run with the new guidance; it was only read against the existing steps for conflicts |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | Text was only added; the business-analysis agent lists this skill, and its name and files are unchanged |

## 1.0.0 (2026-12-25, initial)

**Changed by**: Dante Tran

- First tracked version. The skill existed before tracking began
- Finds and ranks the possible root causes of a problem in any domain

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (365 characters), length (95 lines), and links are valid |
| triggering | not run | No test prompts were compared with the description |
| behavior | not run | No test prompt was run |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | The business-analysis agent lists this skill, and the name matches |
