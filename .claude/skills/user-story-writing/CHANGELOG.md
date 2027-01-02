# Changelog: user-story-writing

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| Dante Tran | 1.4.0 | Released | 2027-01-02 |

<!-- fingerprint: 58a05ea83c02565d -->

## 1.4.0 (2027-01-02, minor)

**Changed by**: Claude, requested by Dante Tran

- In a case folder, each story is saved in its own file, US-<nn>-<short-name>.md. Without a case folder, nothing changes
- Stories start from the requirements, problems, and research of the case, and name them in Source

**Release evaluation**: Released

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (102 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | pass | Ran business-analysis live once on short library notes (2027-01-02, $2.10): 5 story files. Review round 1 found 3 errors in them, and round 2 passed. Use without a case folder was not run |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | The hook reads the same story template and checks the file name, ID, and links; 48 of 48 scripted hook checks passed |

## 1.3.0 (2026-12-27, minor)

**Changed by**: Edited by hand, not by Claude; logged by Claude, requested by Dante Tran

- Removed the Logic section (the "if, then" decision rules) from the best practices, because the owner found it unnecessary. The Do and Don't rules are unchanged

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (97 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run since the best practices were added in 1.1.0 |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | Nothing in .claude/ refers to the removed section; steps, commands, and output are unchanged |

## 1.2.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Best practices are now 9 Do and 9 Don't rules, with the same themes in every skill. They replace the behavior and action tables of 1.1.0; the decision rules stay. The rules follow the list given by Dante Tran
- Stories are drafts until the Product Owner approves them, and the output now says so
- Every story must name its source or business goal, or "unknown"

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (108 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run with the new rules; they were only read against the steps, decision rules, and gotchas for conflicts |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | The business-analysis agent reads story-format.md, whose path is unchanged; it already links every story to its source |

## 1.1.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Added best practices: do and don't for behavior and action, and decision rules for splitting, shared rules, and priorities

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (100 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | not run | No prompt was run with the new guidance; it was only read against the existing steps for conflicts. One rule that contradicted the example in story-format.md was corrected |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | Text was only added; the business-analysis agent lists this skill, and its name and files are unchanged |

## 1.0.0 (2026-12-25, initial)

**Changed by**: Dante Tran

- First tracked version. The skill existed before tracking began
- Turns requirements into user stories with testable acceptance criteria

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (70 lines), and links are valid |
| triggering | not run | No test prompts were compared with the description |
| behavior | not run | Only its story format was used, for the 7 stories in P05.docx; the full skill was not run |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | The business-analysis agent lists this skill and reads references/story-format.md; both exist |
