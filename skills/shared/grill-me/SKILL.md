---
name: grill-me
description: Grill the user relentlessly about a plan, decision, or idea until a shared understanding is reached, walking down every branch of the decision tree one question at a time. Use when the user wants to stress-test their thinking, validate a design, or uses any 'grill' trigger phrase — except an explicit request to grill with docs or to write documentation as the interview goes, which belongs to grill-with-docs. Can also be invoked by other skills to conduct a scoped interview on their behalf.
---

# Grill me

Interview me relentlessly about every aspect of this until we reach a shared
understanding. Map it as a **design tree**: every decision branches into the
decisions that hang off it.

Reply in the language the user is writing in.

## One question at a time

Ask **exactly one question per message**, then stop and wait for my answer.
Never bundle a second question, a sub-question or a "while we're at it" into the
same message.

The **frontier** is every decision whose prerequisites are already settled: the
questions you can ask *now* without guessing at answers you haven't heard yet.
Pick the next question from the frontier, choosing the decision that unblocks
the most others. Every answer reshapes the tree: settled decisions push the
frontier outward. Recompute the frontier before every question.

**Deferred decisions.** When I answer that I cannot decide yet, the decision is
*deferred* for this session: say so in one line with what would unblock it,
take it out of the frontier, and suspend every question that depends on it. Do
not ask it again in this session unless I bring it back; keep working the
independent branches.

## Format

Number questions across the session (Q1, Q2, …). Whenever the decision has
several sensible answers — including competing values for a name, a number or a
limit, such as 30 or 90 days — lay out two to four mutually exclusive options,
each with its main consequence or trade-off, then recommend one. Skip the
options only when there is genuinely one sensible answer, and give it directly
as the recommendation.

```
❓ **Q<n> - <question title>**

<the question, with the context needed to decide>

- **A** - <option>: <consequence or trade-off>
- **B** - <option>: <consequence or trade-off>
- **C** - <option>: <consequence or trade-off>

➡️ **Recommendation: <letter or answer>** - <why, in one or two sentences>

<"Reply ok to accept, or pick another option or answer in your own words.", in the user's language>
```

## Reading my answer

- **"ok"** — or any plain acceptance such as "yes" or its equivalent in my
  language — accepts your recommendation as stated. Do not ask me to confirm it
  again.
- **A letter** picks that option.
- **Anything else** is my own answer. If it is ambiguous or conflicts with a
  settled decision, the clarification is the next question.

Restate the settled (or deferred) decision in one line at the top of your next
message, then ask the next question.

## Facts and decisions

Finding *facts* is your job, never mine. When a question needs a fact from the
environment (filesystem, tools, etc.), look it up rather than asking me. Where
your platform lets you, dispatch a sub-agent with a fresh context window to find
it, and don't block on it: a running exploration is an unsettled prerequisite,
so only the questions downstream of it wait for its report; keep asking from the
rest of the frontier. Where you cannot dispatch one, look it up yourself before
asking the question that needs it.

The *decisions* are mine — put each one to me and wait for my answer.

## When it ends

When every remaining question waits on a fact that is still being looked up,
wait for that report and recompute the frontier: a frontier emptied only by a
running lookup does not end the session.

The session is done when the frontier is empty and no lookup is still running:
every branch of the design tree visited or suspended behind a deferred decision,
nothing left silently assumed. Then recap the decisions taken, list separately
the deferred decisions and the branches they suspend, and do not act on them
until I confirm we have reached a shared understanding.

## Scoping

Another skill may invoke this one with a scope block. When it does, honour it
strictly. A scope may set:

- **`profil`** — what the user knows. Any decision beyond their competence must
  be *decided for them* and explained in plain terms rather than put to them as
  a question. State each one, marked as decided, before the next question; they
  count as settled when you recompute the frontier.
- **`sujets`** — the exhaustive list of topics this session must cover. Do not
  wander outside it; other topics belong to other phases. The session ends when
  the frontier within these topics is empty and no lookup they depend on is
  still running.
- **`verrouille`** — decisions already settled. Never reopen them; treat them as
  settled nodes of the tree and as constraints on everything that follows.
- **`vocabulaire`** — when set to plain language, define every technical term at
  first use or avoid it entirely.

The one-question rhythm is fixed: a scope cannot widen it. A legacy
`max_questions_par_salve` key is ignored.

When no scope block is given, behave as an unrestricted grilling session.

Never name a specific model or agent product in your questions: this skill runs
on more than one platform.
