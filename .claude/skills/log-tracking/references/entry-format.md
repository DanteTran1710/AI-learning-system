# Entry format

```json
{
  "type": "minor",
  "changedBy": "Claude, requested by Lan Nguyen",
  "changes": [
    "Added a script that converts documents to PDF",
    "Fixed the page number in the footer"
  ],
  "evaluation": {
    "triggering": { "result": "n/a", "evidence": "The description did not change" },
    "behavior": { "result": "pass", "evidence": "Ran eval 1; the report opened in Word with all sections" },
    "scripts": { "result": "pass", "evidence": "Converted 2 files; a damaged file gave a clear error" },
    "compatibility": { "result": "pass", "evidence": "Only business-analysis uses this skill; its paths are unchanged" }
  }
}
```

| Field | Rule |
|---|---|
| `type` | `major`, `minor`, or `patch`. Ignored for the first entry, which is always 1.0.0 |
| `owner` | Optional. Give it only to set or change the owner. The default is the current owner, or the Git user name for the first entry |
| `changedBy` | Who made the change, and who asked for it. Use names only, no email addresses |
| `changes` | What is different for someone who uses the skill, one item per change |
| `evaluation` | All four checks. Each needs a `result` (`pass`, `fail`, `not run`, `n/a`) and `evidence` |

Write evidence that someone else could check: what was run, and what happened. "Works" is not evidence.

The script adds the version, the date, the `structure` check, and the decision.
