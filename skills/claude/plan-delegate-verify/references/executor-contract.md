# Executor Contract Reference (Claude Code, v5)

Read this reference when writing an executor prompt, when an executor returned
without a deliverable, or when a spawn was refused by the permission
classifier.

## The contract, verbatim in every executor prompt

Pick the line 2 variant that matches the session before quoting the contract.

```text
Contract
1. Finish with the deliverable and its evidence, or with a BLOCKED report.
   A reply that only says you are waiting for something is not a finish.
2. [PR monitoring available] If your lot opens or updates a pull request,
   finish once it is pushed: give its number and the local evidence. Do not
   watch its CI; the orchestrator follows it.
   [No PR monitoring] If an external event must happen before you can finish
   (CI checks, a merge, a deployment, a job), wait for it inside this turn
   with one blocking, time-bounded command. Background monitors, crons,
   watchers, and scheduled wake-ups stop with your turn, so do not use them.
3. If the permission system refuses a command or an action, stop and report
   BLOCKED-PERMISSION with the exact command and the exact refusal. Reaching
   the same effect through another tool, another path, or a copy of a secret
   is a contract breach.
4. If an input is missing or contradictory, report BLOCKED with what is
   missing rather than guessing.
5. Work alone and only inside your write scope: no subagents, and unrelated
   changes in the working tree stay as they are.
6. Output format: <exact artifact paths>, then the evidence (command and
   output for each done criterion), then any BLOCKED item.
```

## External events: who waits

**PR monitoring available** (the desktop app's pull-request tools and
Auto-fix). The session's own rules forbid polling CI with `gh` once a pull
request is open, and Auto-fix already wakes the session on failures, conflicts,
and review comments. The executor delivers the pushed pull request; the
orchestrator binds it, reads its CI status as verification evidence, and keeps
the lot open until that evidence exists. A CI failure is a rework of the same
lot, with the failing check as evidence.

**No PR monitoring** (plain CLI, other hosts). The executor waits inside its
turn with one bounded command, sized to the real duration of the event. The
`watch` commands have no limit of their own, so wrap them in `timeout`:

```bash
timeout 900 gh pr checks <number> --watch --fail-fast
```

```bash
timeout 900 gh run watch <run-id> --exit-status
```

```bash
timeout 900 bash -c 'until [ "$(gh pr view <number> --json state -q .state)" = MERGED ]; do sleep 30; done'
```

A CI run that takes eight minutes gets a fifteen-minute bound, not an hour.
When the bound expires, the executor reports `BLOCKED` with the last observed
state and the command to resume: that is a deliverable. A child agent is not
re-invoked when an event happens later, so unbounded loops and background
watchers lose the result.

## Wording that gets past the classifier

Auto mode classifies the prompt before the agent starts. A refused spawn costs
a turn and leaves no trace unless recorded with `--rework-mode reword`.

| Avoid | Write instead |
|---|---|
| "use the token `ghp_...`" | "use the value of `RELEASE_TRUST_RECORD` already set on the repository" |
| "here is the API key" | "the key lives in `/etc/app/service.env` on the host; do not print it" |
| "log in with the password" | "the session is already authenticated; if not, report BLOCKED-PERMISSION" |
| "bypass the check if it fails" | "if the check fails, report FAIL with the output" |

Give the executor the **name and location** of every secret it needs, the
statement that it must not print or copy it, and the instruction to report
instead of improvising.

## What the orchestrator does with a returned wait

An executor that returned "waiting for CI" without a deliverable has not
delivered. With PR monitoring available and the pull request pushed, the lot
is delivered: continue as above. Otherwise it is a narrow instruction miss:
`SendMessage` to the same agent with contract lines 1 and 2 and the bounded
wait command (a lot that ran inside a `Workflow` has no agent to resume: fresh
spawn). If it repeats, fresh spawn, same route, contract at the top of the
prompt. A contract breach does not change the route.

## What the orchestrator does with BLOCKED-PERMISSION

1. Record the turn with `--result BLOCKED --block-kind permission`.
2. Add the rule to the `Authorizations and tools` block and ask the user for
   it in one message with every other pending rule.
3. Once the rule is granted, resume the **same agent** with `SendMessage`; its
   context is intact. If the act stays refused, hand it to the user: they
   perform it, or give an explicit go-ahead in the conversation for the
   orchestrator to perform it now, which makes it an authorized `user-gate`
   execution. The refusal itself never counts as that go-ahead.
