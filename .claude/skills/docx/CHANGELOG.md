# Changelog: docx

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| Dante Tran | 1.3.0 | Released with notes | 2026-12-27 |

<!-- fingerprint: 788b0dd1bc50bfb0 -->

## 1.3.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Removed the Logic section (the "if, then" decision rules) from the best practices, because the owner found it unnecessary. The Do and Don't rules are unchanged

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (571 characters), length (134 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run since the best practices were added in 1.1.0 |
| scripts | n/a | No script changed |
| compatibility | pass | Nothing in .claude/ refers to the removed section; steps, commands, and output are unchanged |

## 1.2.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Best practices are now 9 Do and 9 Don't rules, with the same themes in every skill. They replace the behavior and action tables of 1.1.0; the decision rules stay
- A file is a draft until its owner approves it

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (571 characters), length (144 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run with the new rules; they were only read against the steps, decision rules, and gotchas for conflicts |
| scripts | n/a | No script changed |
| compatibility | pass | Commands, scripts, and output are unchanged; no agent or other skill uses this one |

## 1.1.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Added best practices: do and don't for behavior and action, and decision rules for tracked changes, templates, and repeated failures

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (571 characters), length (137 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run with the new guidance; it was only read against the existing steps for conflicts |
| scripts | n/a | No script changed. The new claims about fill.js were confirmed: it prints match counts, and text spanning two paragraphs is not found |
| compatibility | pass | Text was only added; no agent or other skill uses it |

## 1.0.0 (2026-12-25, initial)

**Changed by**: Claude, requested by Dante Tran

- First tracked version. The skill existed before tracking began
- Creates, reads, fills, edits, checks, and renders Word files, and saves results in documents/

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (571 characters), length (108 lines), and links are valid |
| triggering | not run | No test prompts were compared with the description |
| behavior | pass | Used for 3 real requests: p-01.docx, p-02.docx, and P05.docx passed check.js, and their pages were viewed after rendering. The prompts in evals.json were not run |
| scripts | pass | All scripts ran on sample files; a broken file, missing text, and an existing output were rejected. One Word process hung after parallel renders and could not be reproduced |
| compatibility | n/a | First tracked version; no other skill or agent uses it |
