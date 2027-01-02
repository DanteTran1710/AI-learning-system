# Changelog: problem-review

Written by the log-tracking skill. Do not edit by hand.

| Owner | Version | Decision | Updated |
|---|---|---|---|
| Dante Tran | 1.0.0 | Released | 2027-01-02 |

<!-- fingerprint: dd3cb5170a2e09a1 -->

## 1.0.0 (2027-01-02, initial)

**Changed by**: Claude, requested by Dante Tran

- First version: turns a request and its research into requirements.md and one file for each problem statement, each with a fixed form, then checks the result against the words of the request
- Used by the business-analysis agent, after the research and before the stories

**Release evaluation**: Released

| Check | Result | Evidence |
|---|---|---|
| structure | pass | Name, description (618 characters), length (78 lines), and links are valid |
| triggering | pass | Compared the description with 4 requests: 'define the problems behind these notes' and 'check this against what I asked' match; 'why does the import keep failing' (problem-analysis) and 'write user stories for checkout' (user-story-writing) are excluded by its last sentence. Not measured in live chats |
| behavior | pass | Ran business-analysis live once on short library notes (2027-01-02, $2.10): 6 requirements with quotes and labels, 3 problem files, and a check table for all statements. An unclear wish for a dashboard was left out with a reason. The evals in evals.json were not run |
| scripts | n/a | The skill has no scripts |
| compatibility | pass | It uses problem-analysis for causes and the file names that the hook and the reviewer expect; the live run passed both |
