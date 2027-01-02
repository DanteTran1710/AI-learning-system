# Problem statement format

One problem for each file: `P-<nn>-<short-name>.md`, with a short name of 2 to 5 lowercase words joined by "-".

## Template

```markdown
# P-01: <who cannot do what, or what goes wrong>

**Unclear**: "<the original words>"
**Clear**: <who is affected> <what happens> <when or where>, so <the effect>.
**Expected**: <what should happen instead>
**Impact**: <High | Medium | Low>: <reason, with a number if the source gives one>
**Source**: <requirement IDs>; <finding IDs>

## Possible causes
| Cause | Evidence | Confidence |
|---|---|---|
| <cause> | <fact with its source, or "assumption"> | <high/medium/low> |

## Solved when
<what can be observed when the problem is gone>

## Open questions
<question, and who can answer it>
```

Leave out **Open questions** when there are none. If no cause is known, write "unknown" and say how to find it.

## Rules

- State the problem, not the missing solution: "Buyers cannot see where their order is", not "There is no tracking page".
- A cause is "possible" until someone has tested it.
- Do not write numbers that the source does not give.

## Example

```markdown
# P-01: Buyers cannot see where their order is

**Unclear**: "half our calls are people asking where their parcel is"
**Clear**: Buyers cannot see the status of an order after they pay, so they call support.
**Expected**: Buyers find the current status themselves.
**Impact**: High: about half of all support calls
**Source**: R-01, R-04; C-03

## Possible causes
| Cause | Evidence | Confidence |
|---|---|---|
| The carrier's status is not shown to buyers | Support looks it up by hand (notes.txt, line 9) | medium |

## Solved when
A buyer can name the current status of an order without contacting support.
```
