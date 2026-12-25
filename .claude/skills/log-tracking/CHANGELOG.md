# Changelog: log-tracking

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| Dante Tran | 1.0.0 | Released with notes | 2026-12-25 |

<!-- fingerprint: f33c529fd5b6a5c7 -->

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
