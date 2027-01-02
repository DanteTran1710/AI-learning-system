# Changelog: context-research

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| Dante Tran | 1.1.0 | Released | 2027-01-02 |

<!-- fingerprint: 9b18fed768f30d79 -->

## 1.1.0 (2027-01-02, minor)

**Changed by**: Claude, requested by Dante Tran

- In a case folder, the result is saved as context.md, and only a short handoff is returned. Without a case folder, nothing changes
- It starts from the request and the handoff it was given
- The output starts with a title line

**Release evaluation**: Released

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (532 characters), length (137 lines), and links are valid |
| triggering | n/a | The description did not change |
| behavior | pass | Ran business-analysis live once on short library notes (2027-01-02, $2.10): context.md was saved with 15 findings. The reviewer found one summary line that did not match its own findings. Use without a case folder was not run again |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | context-researcher can now write, but its hook allows only context.md; tested with 2 blocked writes |

## 1.0.0 (2026-12-27, initial)

**Changed by**: Claude, requested by Dante Tran

- First version: researches the background of a feature or problem, inside the project first and then on the web, and returns findings with an ID, an opened source, a quote, and a confidence rating
- Used by the context-researcher agent, which works for the business-analysis agent

**Release evaluation**: Released

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (532 characters), length (131 lines), and links are valid |
| triggering | pass | Compared the description with 4 requests: 'what are the rules for returns in Vietnam' and 'what do we already know about skill versions' match; 'why does the export keep failing' (problem-analysis) and 'write user stories for checkout' (user-story-writing) are excluded by its last sentence. Not measured in live chats |
| behavior | pass | Ran evals 2 and 3 live. Eval 2 answered from project files with line numbers and no web search. Eval 3 opened 3 pages, reported 1 that failed, and kept the client's name out of all searches. Eval 1 was not run |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | business-analysis started context-researcher live and used its findings; its hook blocked a general-purpose agent. No existing skill was changed |
