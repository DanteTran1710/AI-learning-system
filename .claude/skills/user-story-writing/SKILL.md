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
- In a case folder (`solution/analysis/<case>/`), start from its results: `requirements.md`, the problem files `P-*.md`, and `context.md`. Every problem leads to at least one story, or to a stated reason why not.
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

## Best practices

### Do

- **Perspective**: Write from the user's point of view, in the words the users themselves use.
- **Value**: Focus on the value of the result, not on how it will be built. If someone asks for a solution, record it, then look for the need behind it.
- **Clear criteria**: Define acceptance criteria that anyone on the team can understand. Give each one a single behavior and real values: "a 6 MB file, when the limit is 5 MB".
- **Consistency**: Use the same format, role names, and terms in every story.
- **Approval**: Treat the stories as drafts until the Product Owner approves them. Show conflicts between roles as open questions for the Product Owner.
- **Edge cases**: Include edge cases and error scenarios: invalid input, limits, missing permission, failure.
- **Traceability**: Link every story to a requirement or business goal in its Source field. If there is none, write "unknown" and add an open question.
- **Learning**: Update stories when feedback, a demo, or a test teaches something new. Keep the story's ID, and say what changed and why.
- **Testability**: Write stories that can be tested. The result must be something the user can observe, not "the database is updated".

### Don't

- **Wording**: Do not use technical words, or tell a long story. One sentence for the need is enough.
- **Over-detail**: Do not add details that are excessive, out of scope, or not confirmed. A wrong detail costs more than an open question.
- **Long work**: Do not write a story that needs more than one sprint.
- **Quality needs**: Do not forget non-functional requirements such as security, performance, and accessibility.
- **Skipped criteria**: Do not skip the acceptance criteria, even for a small story.
- **Dependencies**: Do not make stories depend on each other without need. Note the dependencies that cannot be avoided.
- **Ignored errors**: Do not describe only the main path. Most defects come from the cases nobody described.
- **Size**: Do not put several goals in one story. More than about 7 criteria is a sign that it should be split.
- **Uncontrolled change**: Do not change a story during a sprint without a decision by the Product Owner and the team.

## Gotchas

- Do not split a story into frontend, backend, and database. None of those parts is useful to the user alone.
- Do not put screen designs or technical solutions in a story. "I want a dropdown" hides the real need.
- The benefit must be a real reason, not the goal repeated: "I want to export grades, so that I can export them" says nothing.
- Replace vague words ("fast", "easy") with measurable values. If a value is unknown, propose one and mark it as an assumption.

## Output

**With a case folder**: save each story in its own file there, `US-<nn>-<short-name>.md`, as described in the story format. Do not write a status; the log does that. Then return only items 1, 3, and 4.

**Without one**: return all four items.

1. Summary table: ID, title, role, priority.
2. The stories, in the template's format.
3. Open questions.
4. Approval: state that the stories are a draft until the Product Owner approves them.
