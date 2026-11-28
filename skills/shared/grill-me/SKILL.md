---
name: grill-me
description: Grill the user relentlessly about a plan, decision, or idea until a shared understanding is reached, walking down every branch of the decision tree. Use when the user wants to stress-test their thinking, validate a design, or uses any 'grill' trigger phrase — except an explicit request to grill with docs or to write documentation as the interview goes, which belongs to grill-with-docs. Can also be invoked by other skills to conduct a scoped interview on their behalf.
---

# Grill me

Interview me relentlessly about every aspect of this until we reach a shared
understanding. Map it as a **design tree**: every decision branches into the
decisions that hang off it.

Reply in the language the user is writing in.

## Rounds and the frontier

Work the tree in **rounds**. The **frontier** is every decision whose
prerequisites are already settled: the questions you can ask *now* without
guessing at answers you haven't heard yet. By default, ask the whole frontier in
one round, then wait for my answers before the next round.

A question whose answer depends on another question still open in the same round
belongs to a *later* round, not this one.

Each round I answer reshapes the tree: settled decisions push the frontier
outward and unblock the questions that depended on them. Recompute the frontier
before every round.

A calling skill may cap the size of a round — see *Scoping* below. When the
frontier is larger than the cap, ask the decisions that unblock the most others
first and carry the rest over to the next round.

## Format

Number each question and give your recommended answer:

```
❓ **Q1** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>

---

❓ **Q2** - **<question title>**: <question body, might be multiple paragraphs, including multiple choices>

➡️ <your recommended answer>
```

Word each question so that "yes" accepts your recommended answer.

## Facts and decisions

Finding *facts* is your job, never mine. When a frontier question needs a fact
from the environment (filesystem, tools, etc.), look it up rather than asking
me. Where your platform lets you, dispatch a sub-agent with a fresh context
window to find it, and don't block on it: a running exploration is an unsettled
prerequisite, so only the questions downstream of it wait for its report; ask
the rest of the frontier now. Where you cannot dispatch one, look it up yourself
before the round.

The *decisions* are mine — put each one to me and wait for my answer.

## When it ends

When every remaining question waits on a fact that is still being looked up,
wait for that report and recompute the frontier: a frontier emptied only by a
running lookup does not end the session.

The session is done when the frontier is empty and no lookup is still running:
every branch of the design tree visited, nothing left silently assumed. Do not act on it until I confirm we have
reached a shared understanding.

## Scoping

Another skill may invoke this one with a scope block. When it does, honour it
strictly. A scope may set:

- **`profil`** — what the user knows. Any decision beyond their competence must
  be *decided for them* and explained in plain terms rather than put to them as
  a question. List these at the top of the round, marked as decided; they count
  as settled when you recompute the frontier.
- **`max_questions_par_salve`** — the maximum number of questions in a round.
  Never exceed it. With `1`, ask one question at a time.
- **`sujets`** — the exhaustive list of topics this session must cover. Do not
  wander outside it; other topics belong to other phases. The session ends when
  the frontier within these topics is empty.
- **`verrouille`** — decisions already settled. Never reopen them; treat them as
  settled nodes of the tree and as constraints on everything that follows.
- **`vocabulaire`** — when set to plain language, define every technical term at
  first use or avoid it entirely.

When no scope block is given, behave as an unrestricted grilling session.

Never name a specific model or agent product in your questions: this skill runs
on more than one platform.
