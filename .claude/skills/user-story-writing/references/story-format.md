# Story format

## Titles

- Pattern: `US-<number>: <verb> <object>`, e.g. "US-01: Reset a forgotten password".
- Start with the user's action. Keep it under about 8 words.
- Describe the user's goal, not the screen or the technical task: "Track my thesis status", not "Status page" or "Build status API".
- Make each title unique. If two roles share an action, name the difference: "Submit a thesis topic", "Approve a submitted topic".
- Number stories in one sequence across all roles. Never reuse or change an ID.

## Template

> **US-<number>: <title>** (<Must/Should/Could/Won't>: <reason>)
>
> As a <specific role>, I want <goal>, so that <benefit>.
>
> **Acceptance criteria**
> 1. Given <context>, when <action>, then <observable result>.
>
> **Rules**: <business rules and non-functional needs>
> **Dependencies**: <other stories or services>
> **Assumptions**: <what needs confirmation>
> **Source**: <business goal, or problem and requirement IDs>

Leave out any field that has nothing to say, except Source. If a story has no known source, write "unknown" and add an open question.

## Example

> **US-01: Reset a forgotten password** (Must: users are locked out without it)
>
> As a registered student, I want to reset my password by email, so that I can get back into my account without contacting support.
>
> **Acceptance criteria**
> 1. Given a registered email, when I request a reset, then I receive a reset link by email.
> 2. Given an unregistered email, when I request a reset, then I see the same confirmation message and no email is sent.
> 3. Given a link older than 30 minutes, when I open it, then I am told it has expired and can request a new one.
> 4. Given a valid link, when I save a new password that meets the password rules, then I can log in with it and the old password no longer works.
>
> **Rules**: a reset link works only once.
> **Dependencies**: email service.
> **Assumptions**: the 30-minute expiry is proposed and needs confirmation.
> **Source**: P-01; R-02, R-05
