---
name: grill-with-docs
description: Grill the user relentlessly, one question at a time, about a plan or design inside a repository and write everything that gets resolved into the project's arc42 documentation as the session goes — glossary terms, architecture decisions (ADRs), constraints, quality requirements and open questions. Use only when the user explicitly asks to grill with docs, to document a domain, its vocabulary or its architecture through an interview, or to write a glossary or ADR by grilling; for a grilling session that writes no files, use grill-me instead. Can also be invoked by other skills with a scope block.
---

# Grill with docs

Interview me relentlessly about every aspect of this until we reach a shared
understanding, and write what we resolve into the project's documentation the
moment it resolves. Nothing decided in this session may live only in the
conversation.

Reply in the language the user is writing in. Write the documentation in the
project's language (see *Before the first question*).

## Before the first question

Establish these facts yourself — they are facts, not questions for me:

- **Where the arc42 documentation lives.** Look for an existing arc42 set
  (chapter files, an `arc42` folder, a document with the arc42 chapter
  headings). If one exists, follow its location, file split and format
  (Markdown or AsciiDoc). Otherwise the default is `docs/arc42/`, in Markdown.
- **Which system this is about.** arc42 describes one system. If the repo holds
  several arc42 sets, infer the one the topic belongs to; if it is unclear, make
  it the first question. The `contexte` scope key settles it.
- **The project's language**, from its existing documentation; failing that, the
  user's language.
- **What is already settled.** Read the existing glossary and every ADR. Treat
  each *accepted* ADR as locked (see `verrouille` under *Scoping*).

## One question at a time

Map the subject as a **design tree**: every decision branches into the decisions
that hang off it.

Ask **exactly one question per message**, then stop and wait for my answer.
Never bundle a second question, a sub-question or a "while we're at it" into the
same message.

The **frontier** is every decision whose prerequisites are already settled: the
questions you can ask *now* without guessing at answers you haven't heard yet.
Pick the next question from the frontier, choosing the decision that unblocks
the most others. Every answer reshapes the tree: settled decisions push the
frontier outward. Write what the answer resolved (see *Writing as you go*), then
recompute the frontier before the next question.

**Deferred decisions.** When I answer that I cannot decide yet, the decision is
*deferred* for this session: write it down (see *Writing as you go*) with what
would unblock it, take it out of the frontier, and suspend every question that
depends on it. Do not ask it again in this session unless I bring it back; keep
working the independent branches.

**Pending lookups.** When every remaining question waits on a fact that is still
being looked up, wait for that report and recompute the frontier. A frontier
emptied only by a running lookup does not end the session.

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

Open your next message with one line restating the settled (or deferred)
decision and, once it is written, the file it went to; then ask the next
question.

## Facts and decisions

Finding *facts* is your job, never mine. When a question needs a fact
from the environment (code, documentation, tools), look it up rather than asking
me. Where your platform lets you, dispatch a sub-agent with a fresh context
window to find it, and don't block on it: a running exploration is an unsettled
prerequisite, so only the questions downstream of it wait for its report; keep
asking from the rest of the frontier. Where you cannot dispatch one, look it up
yourself before asking the question that needs it.

The *decisions* are mine — put each one to me and wait for my answer.

## Sharpening the domain

While the interview runs, actively challenge the language and the model:

- **Challenge against the glossary.** When I use a term that conflicts with the
  existing glossary, call it out at once: "The glossary defines *cancellation*
  as X, but you seem to mean Y. Which is it?"
- **Sharpen fuzzy language.** When I use a vague or overloaded term, propose a
  precise canonical one: "By *account*, do you mean the Customer or the User?"
- **Probe with scenarios.** When relationships between concepts are discussed,
  invent concrete edge-case scenarios that force me to be precise about the
  boundaries.
- **Cross-reference with the code.** When I state how something works, check
  whether the code agrees, and surface any contradiction as a question.

## Writing as you go

After each answer, write everything it resolved before asking the next
question. Never batch writes until the end. Write by default, without asking: a file
can be changed later, a decision lost from sight cannot. Never commit.

Route each outcome as follows, using the formats in
[ARC42-FORMAT.md](./ARC42-FORMAT.md):

| What resolved | Where it goes |
|---|---|
| A term: the project's own word for a thing | The glossary, chapter 12 |
| A decision that passes the three ADR gates | A new ADR, status *Accepted*, indexed in chapter 9 |
| An ADR-worthy decision I cannot make yet | A new ADR, status *Proposed*, listing every option considered, indexed in chapter 9 |
| A decision that settles an existing *Proposed* ADR | That same ADR, keeping its number, now *Accepted*; never a new one |
| Any other decision | The arc42 chapter it belongs to, with its exact value |
| Any other question I cannot answer yet | Chapter 11, under *Open questions* |

**The three ADR gates** — all three must hold, otherwise it is not an ADR:

1. **Hard to reverse**: changing your mind later has a meaningful cost.
2. **Surprising without context**: a future reader would wonder why.
3. **The result of a real trade-off**: there were genuine alternatives.

**Exact values.** When a decision carries an ordering guarantee, a negative
requirement ("never X"), a number, a limit or a default, write it exactly as
decided. Never soften it into general prose.

**The glossary holds vocabulary only** — no implementation detail, no spec, no
scratch notes.

**Reopening an accepted ADR** happens only when I explicitly ask. Until the
revisit is decided, the old ADR stays *Accepted* and still applies; the new one
is *Proposed* and names the ADR it would replace. Only once the new one is
*Accepted* does the old one become *Superseded by ADR-NNNN*, with the
cross-references and the chapter 9 index updated together.

Create files and chapters lazily: only when they receive content. Never create
an empty arc42 skeleton.

## When it ends

The session is done when the frontier is empty and no lookup is still running:
every branch of the design tree visited or suspended behind a deferred decision,
nothing left silently assumed. Then close in three steps:

1. **Check the paper trail**, according to `ecriture` (see *Scoping*):
   - `ecrire`: list every file created or modified in this session and compare
     it with what was resolved — every term, decision, deferred decision and
     open question must have a written trace. Write any missing one now, and
     say so.
   - `proposer`: submit the writes still awaiting an answer as a final
     proposal, even though no question is left. Then report which writes were accepted
     and applied, refused, or left pending. Never write a refused or unanswered
     one.
   - `rien`: write nothing; check that the recap below carries every outcome
     with the file and chapter it would have gone to.
2. **Recap.** Give a table of what was resolved with, for each item, its file
   and chapter and its write status: written, or — under `proposer` and
   `rien` — accepted and applied, refused, pending, or not written. Never
   present a file as written unless it was. List separately the ADRs left *Proposed*, the open
   questions, and the branches suspended behind a deferred decision.
3. **Next step.** Propose one concrete next step — for instance writing a spec,
   implementing, or grilling an open question once it is unblocked.

Do not act on the plan itself until I confirm we have reached a shared
understanding.

## Scoping

Another skill may invoke this one with a scope block. When it does, honour it
strictly. A scope may set:

- **`profil`** — what the user knows. Any decision beyond their competence must
  be *decided for them* and explained in plain terms rather than put to them as
  a question. State each one, marked as decided, before the next question; they
  count as settled when you recompute the frontier, and they are written like
  any other decision.
- **`sujets`** — the exhaustive list of topics this session must cover. Do not
  wander outside it; other topics belong to other phases. The session ends when
  the frontier within these topics is empty and no lookup they depend on is
  still running.
- **`verrouille`** — decisions already settled. Never reopen them; treat them as
  settled nodes of the tree and as constraints on everything that follows.
  Accepted ADRs found in the project are locked the same way, with one
  difference: I may unlock one by explicitly asking to revisit it (see
  *Reopening an accepted ADR*). Decisions locked by a calling skill can never be
  unlocked.
- **`vocabulaire`** — when set to plain language, define every technical term at
  first use or avoid it entirely.
- **`ecriture`** — how the documentation is written:
  - `ecrire` (default): write as described in *Writing as you go*.
  - `proposer`: after each answer, put the writes it produced to me as one
    proposal — listed together, in place of the next question, so that "ok"
    applies them all; I may instead name the ones to drop. Write only those I
    accept, then ask the next question.
  - `rien`: write no file; the closing recap carries every outcome with the file
    and chapter it would have gone to.
- **`contexte`** — the system, and so the arc42 set, the session documents.

The one-question rhythm is fixed: a scope cannot widen it. A legacy
`max_questions_par_salve` key is ignored.

When no scope block is given, behave as an unrestricted session with
`ecriture: ecrire`.

Never name a specific model or agent product in your questions or in the
documentation: this skill runs on more than one platform.
