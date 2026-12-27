# Changelog: log-tracking

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| Dante Tran | 1.3.0 | Released | 2026-12-27 |

<!-- fingerprint: de6302c99aea9013 -->

## 1.3.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Removed the Logic section (the "if, then" decision rules) from the best practices, because the owner found it unnecessary. The Do and Don't rules are unchanged

**Release evaluation**: Released

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (109 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | pass | Followed without the Logic section to evaluate and log this update |
| scripts | n/a | No script changed |
| compatibility | pass | Nothing in .claude/ refers to the removed section; steps, commands, and output are unchanged |

## 1.2.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Best practices are now 9 Do and 9 Don't rules, with the same themes in every skill. They replace the behavior and action tables of 1.1.0; the decision rules stay
- The skill's owner approves a new version; "Released" means only that the checks passed

**Release evaluation**: Released

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (120 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | pass | Followed to evaluate and log this update of the other 3 skills |
| scripts | n/a | No script changed |
| compatibility | pass | Commands, entry format, and the hook in settings.json are unchanged |

## 1.1.0 (2026-12-27, minor)

**Changed by**: Claude, requested by Dante Tran

- Added best practices: do and don't for behavior and action, and decision rules for failed checks, undone changes, and unclear version types

**Release evaluation**: Released

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (113 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | pass | Followed to evaluate and log this update of the other 3 skills |
| scripts | n/a | No script changed. Restoring the old docx SKILL.md in a copy returned its status to up to date, as the new rule says |
| compatibility | pass | Text was only added; the hook in settings.json still points to the same script |

## 1.0.0 (2026-12-25, initial)

**Changed by**: Claude, requested by Dante Tran

- New skill: records the owner, version, changes, and release evaluation of each skill in its CHANGELOG.md
- Added a Stop hook that asks Claude to log skill changes that have no entry

**Release evaluation**: Released with notes

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (376 characters), length (83 lines), and links are valid |
| triggering | not run | No test prompts were compared with the description |
| behavior | not run | Used to log the first version of 3 other skills, but the hook has not yet been seen firing in a live session |
| scripts | pass | Tested on a sample skill: version types, owner change, broken link, bad input, line-ending changes, and the hook asking only once for the same changes |
| compatibility | n/a | New skill; nothing depends on it |
