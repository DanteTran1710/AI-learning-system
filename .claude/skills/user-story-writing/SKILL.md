---
name: user-story-writing
description: >-
  Capture requirements from the user's perspective and write clear user stories
  with detailed, testable acceptance criteria. Use this skill when the user asks
  for user stories, acceptance criteria, or a product backlog, or wants a feature
  idea, notes, or requirements turned into stories, even if they only ask to
  "write up" or "break down" a feature and never say "user story".
---

# User story writing

## Steps

### 1. Understand the need

Capture the need before writing any story.

- Identify the user roles, what each wants to achieve, and the problem they have today.
- Use the material available: notes, documents, interviews, existing features.
- Separate stated requirements from assumptions.
- Ask the user only about gaps that would change the stories; list the rest as open questions.

### 2. Write the stories

Read [references/story-format.md](references/story-format.md) before writing the first story. It defines the title rules, the story template, and a full example.

- Write one story per user goal: As a <specific role>, I want <goal>, so that <benefit>.
- Name a real role ("student", "librarian"), not just "user".

### 3. Split large stories

Break up a story that is too large for one iteration or covers several goals. Split by workflow step, role, business rule, or data type. Each part must still deliver something useful to the user.

### 4. Add acceptance criteria

Define when the story is done: Given <context>, when <action>, then <observable result>.

- Cover the main path, then the cases that apply: invalid input, empty or boundary values, permissions, failures.
- Give each criterion one behavior with a clear pass or fail result.
- List business rules and non-functional needs (security, performance, accessibility) separately when they matter.

### 5. Prioritize

Rate each story Must, Should, Could, or Won't (for now), with a short reason. Note dependencies.

### 6. Validate

Check each story against INVEST. Fix any story that fails, then check it again. Deliver only when every story passes.

- [ ] **Independent**: can be delivered without waiting on another story, or the dependency is noted.
- [ ] **Negotiable**: describes the need, not a fixed solution.
- [ ] **Valuable**: the benefit matters to the named role.
- [ ] **Estimable**: no open question blocks sizing it.
- [ ] **Small**: fits in one iteration.
- [ ] **Testable**: every criterion can clearly pass or fail.

## Gotchas

- Do not split a story into frontend, backend, and database. None of those parts is useful to the user alone.
- Do not put screen designs or technical solutions in a story. "I want a dropdown" hides the real need.
- The benefit must be a real reason, not the goal repeated: "I want to export grades, so that I can export them" says nothing.
- Replace vague words ("fast", "easy") with measurable values. If a value is unknown, propose one and mark it as an assumption.

## Output

1. Summary table: ID, title, role, priority.
2. The stories, in the template's format.
3. Open questions.
