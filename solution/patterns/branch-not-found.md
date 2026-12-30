# Branch not found

- Match: fetch_commits, "GitHub returned 404 for commits"
- Type: Input
- Cause: the branch was deleted or renamed, or its name is misspelled
- Steps:
  1. Call list_branches and look for a similar name.
  2. Call find_commits with the branch name to find its merge into main.
  3. Report where the code is now, and the command to restore the branch.
- Allowed without asking: steps 1 to 3, they only read
- Check: the report names an existing branch or commit
- Stop when: no similar branch or commit is found
