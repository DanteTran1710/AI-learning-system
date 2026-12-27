---
name: problem-analysis
description: >-
  Analyze a problem in any domain (software, data, process, research, people)
  and identify its possible root causes, ranked by evidence. Use this skill when
  the user asks why something happens, what is causing it, or wants a problem
  diagnosed before fixing it, even if they only describe a symptom ("it keeps
  failing", "results got worse") and never say "root cause".
---

# Problem analysis

Match the depth to the impact: a low-impact problem needs a few lines per step, not a full investigation.

## Steps

### 1. Frame the problem

Define the problem before looking for causes.

- State the expected and actual states.
- Identify where and when it happens, who is affected, and what changed.
- Separate observed facts from assumptions.
- Rate the impact:
  - **High**: blocks the goal.
  - **Medium**: degrades the result, but the goal is still reachable.
  - **Low**: minor, or has an easy workaround.

### 2. Classify it

Choose the approach by problem type. Use the impact rating to decide how urgently to act.

| Type | Approach |
|---|---|
| Clear | Apply the known fix, then check that it worked. |
| Complicated (default) | Analyze using steps 3 to 7. |
| Complex | Run small, safe experiments; expect several interacting causes. |
| Chaotic | Stabilize first, analyze afterwards. |

### 3. Go wide

List candidate causes across the relevant categories: people, process, tools/technology, data/inputs, environment, measurement. Include at least one cause outside the obvious category.

### 4. Go deep

Investigate the strongest candidates with the 5 Whys.

- Gather more information on each one: logs, data, documents, or questions to the user.
- Keep asking "why?" until you reach a cause that can be acted on.
- Support each answer with evidence, or mark it as an assumption.

### 5. Rank the causes

Order the candidates strongest first, and fill in every column of the cause table in the output template.

### 6. Find the discriminating test

Propose the cheapest test that separates the top causes.

### 7. Conclude and check

Give the immediate fix and the root-cause fix, and how to verify each. Before reporting, check the following and fix anything that fails:

- [ ] Every cause has evidence or is marked as an assumption.
- [ ] The top cause explains the observed facts, or the gap is stated.
- [ ] Each cause marked "confirmed" was actually tested.

## Best practices

### Do

- **Perspective**: Describe the problem from the side of the people affected: what they expected, and what they got.
- **Value**: Focus on a cause that someone can act on, not on the longest list of causes.
- **Clear criteria**: State how each cause can be confirmed or ruled out, in words the reader understands.
- **Consistency**: Use the same names for causes, and the same ratings, in the table, the test, and the actions.
- **Approval**: Let the owner of the problem approve the conclusion and the fix. Present causes as "possible" until they are tested.
- **Edge cases**: Check the exceptions: when the problem does not happen, who is not affected, and a similar case that works.
- **Traceability**: Link every cause to a fact, and the impact to the goal it blocks.
- **Learning**: Update the ranking when new evidence arrives, and say what changed it.
- **Testability**: Propose a test whose possible results point to different causes.

### Don't

- **Wording**: Do not use jargon, or blame a person. "Human error" ends the analysis; ask what allowed the error.
- **Over-detail**: Do not fill gaps with likely-sounding details. An invented fact makes a wrong cause look proven.
- **Long work**: Do not hold back the immediate fix until the full analysis is finished.
- **Quality needs**: Do not forget the side effects of a fix on security, cost, performance, and people.
- **Skipped criteria**: Do not recommend a fix without saying how to verify that it worked.
- **Dependencies**: Do not treat causes as linked, or as one cause, only because they happen together. Look for the mechanism.
- **Ignored errors**: Do not ignore evidence that does not fit the leading cause.
- **Size**: Do not combine several problems in one analysis. Separate them first.
- **Uncontrolled change**: Do not apply several fixes at once, or change the system during a test, without a decision by its owner.

## Gotchas

- A cause that fits the evidence is still only "possible". Mark it "confirmed" only after it has been tested.
- Five whys is a guide, not a fixed count. Stop at an actionable cause, whether that takes three or seven.
- The user's own explanation of the cause is a candidate, not a fact. Rank it with the others.

## Output

Use this template. Shorten it for low-impact problems.

```markdown
## Problem statement
<expected vs. actual, where/when, who is affected>
**Impact**: <High/Medium/Low>: <reason>

## Possible causes
| # | Cause | Status | Impact | Evidence for | Evidence against | Confidence | Does not explain |
|---|---|---|---|---|---|---|---|
| 1 | <cause> | <possible/confirmed> | <high/medium/low> | <facts> | <facts> | <high/medium/low> | <gaps> |

## Next test
<cheapest test, and what each result would mean>

## Recommended actions
- **Immediate fix**: <action>. Verify by <check>.
- **Root-cause fix**: <action>. Verify by <check>.
```
