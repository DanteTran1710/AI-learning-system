# Requirement format

All requirements of a case are in one file, `requirements.md`. Number them in one sequence, and never reuse or change an ID.

## Template

```markdown
# Requirements: <subject>

## R-01: <short title>
**Requirement**: <one sentence: who needs what>
**Stakeholder**: <role>
**Label**: <Stated | Implied: how it follows | Assumed: who must confirm it>
**Quote**: "<exact words>" (<file and location>)
**Context**: <finding IDs, such as C-02>
**Left out**: <reason, only if it leads to no problem or story>

## Stakeholders
| Role | Goal | Main pain point |
|---|---|---|

## Conflicts
<who disagrees with whom, and who can decide>

## Open questions
| Question | Who can answer | Affects |
|---|---|---|

## Check against the request
| The request says | Result | Covered by |
|---|---|---|
| "<statement or question>" | <yes / partly / left out: reason> | <R and P IDs> |
```

Leave out **Context**, **Left out**, and **Conflicts** when they have nothing to say.

| Label | Meaning |
|---|---|
| Stated | Said directly |
| Implied | Follows from what was said |
| Assumed | Your own inference. It has no quote, and needs confirmation |

## Example

```markdown
## R-01: See the order status without calling
**Requirement**: Buyers need to see where their order is without contacting support.
**Stakeholder**: Buyer
**Label**: Stated
**Quote**: "half our calls are people asking where their parcel is" (notes.txt, line 4)
**Context**: C-03
```
