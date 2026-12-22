# Orchestrated Sessions — one parent, bounded children

> How one parent session runs a complex task through child sessions and subagents: what the
> brief must contain, who writes what, how shared resources are held, how results are judged,
> and how decisions reach the human. Invoke with "orchestrate this".

**Applies to:** Claude Code (desktop sessions, subagents), Codex, or any agent surface that can
start and message other sessions; any task too big or too parallel for one session
**Last Updated:** 2026-12-19
**Version:** 2.5

---

## Table of Contents

- [Overview](#overview)
- [When to Use](#when-to-use)
- [Quick Start — the sixteen rules](#quick-start--the-sixteen-rules)
- [The Brief](#the-brief)
- [Implementation](#implementation)
- [Kick-off Prompt](#kick-off-prompt)
- [Keeping the Parent Going — /loop and /goal](#keeping-the-parent-going--loop-and-goal)
- [Anti-Patterns](#anti-patterns)
- [Troubleshooting](#troubleshooting)
- [Resources](#resources)
- [Version History](#version-history)

---

## Overview

A human starting sessions by hand gets collisions: two sessions editing one checkout, two test
runs sharing one temp folder, a deploy refused because another session's files were dirty, and
the human as the only router between them. The fix is not fewer sessions but one owner of the
traffic. A single **parent** session holds the plan, briefs each **child**, owns the outcome, and is
the only channel to the human. Children land their own work through a gate that serialises itself:
the parent is never the integrator, because an integrator is the first bottleneck a long build hits.

This is the bounded, single-task counterpart of
`AGENTIC_TEAM_DESIGN.md`, which governs standing teams that persist for
months. Its rules 1 (single human interface), 4 (generator ≠ judge), 5 (single writer) and
8 (watch the watcher) apply here unchanged; this protocol adds the operating detail for a
parent that starts, briefs, checks and retires children within one piece of work.

**Scope: how the coding agents working with the human organise the development work, not how
the product they build runs.** A product that is itself agent-operated keeps its runtime in its own
architecture — workers, schedulers and their control surface — and a product step owned by "a
session" is a defect there, never a use of this protocol.

Distilled from a real project (Oct–Nov 2026): the 4 October "one stream only" rule that answered
manual-spawning collisions, the 4 November replacement by a parent-orchestrated model, and the
25 November move (2.0) to daily fresh parents, single-task children that land their own work, and a
fast proportionate gate, after a parent-as-integrator left 82 commits waiting behind one release for
12 hours.

---

## When to Use

| Scenario | Use this protocol? |
|---|---|
| A staged plan whose stages each need a fresh session | **Yes** |
| Two or more independent pieces of work that could run at once | **Yes** |
| The human says "orchestrate this", or asks you to run work in parallel or in the background | **Yes** |
| A wide read or search whose conclusion you need this turn | No — do it in the session, or one contained subagent |
| A handful of tool calls, one edit, one question | No — do it in the session |
| A standing team of agents over weeks | No — `AGENTIC_TEAM_DESIGN.md` |
| A child that runs on the other vendor's model (Codex driving Claude, Claude Code calling Codex, a visual unit in Claude Design) | **Yes** — a child like any other, with the same brief and rules; see [Cross-vendor children](#cross-vendor-children) |
| Handing finished or bounded work to a different project home or AI platform, with no parent in charge of it | No — [CROSS_AGENT_HANDOFF_BUS](CROSS_AGENT_HANDOFF_BUS.md) |
| Fan-out research to ground a decision | No — `AGENT_SWARM_RESEARCH.md` |
| Designing how an agent-operated product runs its own steps (workers, schedulers, pipelines) | No — that is the product's architecture; a standing agent estate is `AGENTIC_TEAM_DESIGN.md` |

---

## Quick Start — the sixteen rules

| # | Rule | Mechanism |
|---|---|---|
| 1 | **One parent, named.** | The project's contract names the parent arrangement; the parent is the session the human is talking to unless they say otherwise. |
| 2 | **The brief is a contract.** | Every child starts from a brief with the fields in [The Brief](#the-brief). A brief the parent cannot write is a task it does not yet understand. |
| 3 | **Independent work runs in parallel; overlapping work does not share a tree.** | A child whose files could overlap another writer's gets its own worktree or branch. Two writers never edit the same files in one checkout. |
| 4 | **The parent is the only writer of shared records.** | The savepoint's top pickup, the decision log, the project contract and the backlog are written by the parent. Children report; the parent records. |
| 5 | **Shared resources are held by a queue, not by a person.** | The deploy gate serialises itself: one land at a time, and a newer land supersedes the waiting ones it covers. Whatever has no queue of its own (a browser pane, a global CLI login, a long manual run, a live database writer) the parent sequences. |
| 6 | **The gate verifies the change; the parent verifies the outcome.** | A child's note is a claim. The child's own check and the land gate prove the diff. After it lands, the parent opens what the human would see (the page, the live state) and checks the promised outcome. It never relays a child's "done" unchecked. |
| 7 | **High-stakes results get an independent judge.** | A gate statistic, a security change, an irreversible step or a result the plan rests on is reviewed by a party that did not produce it (a fresh reviewer given the code, not the child's conclusion). |
| 8 | **Caps are explicit.** | Default: at most three children writing at once; each brief names its spend and time limits. Cheaper models for read-only children. |
| 9 | **Decisions reach the human only through the parent.** | Children never ask the human directly. The parent batches pending decisions into one five-minute pack, in the decision shape the human's always-loaded instructions set (where they set one, the pack follows it rather than a format of its own), and answers what is within existing authority itself. |
| 10 | **No permission laundering.** | Approval comes from the human, in their words, for that action. One session cannot grant another an approval, and the parent quotes the human when forwarding one. |
| 11 | **The parent watches and can stop.** | It checks children it started, stops a stuck one, and after two failed attempts at the same symptom reassesses the shared cause instead of starting a third child. |
| 12 | **The human calls the switch; the parent suggests it; its state lives in the project's records.** | The parent keeps nothing the savepoint, git, the gate queue and the project's list of standing reds cannot rebuild. When a sign in [Retiring the parent](#retiring-the-parent) shows, it recommends a fresh parent in one line. On the human's word, in any wording, it hands over. If the parent dies, the records are how the work recovers. |
| 13 | **A child session by default, one task each.** | Delegated work goes to a child session. A subagent needs a compelling reason (see [Starting](#starting)). A child is started fresh for one unit, lands it and is archived. A new unit gets a new child, never a finished one re-briefed with something unrelated. |
| 14 | **Children land their own work.** | Once its own check is green, the child submits its commit to the gate, watches its land, and fixes its own red. The parent submits nothing it did not build. |
| 15 | **The check is fast and proportionate; the full check is nightly.** | Each change gets the narrowest check that can catch what it can break, run in minutes before it queues. The gate computes its tier from the diff, and a test pins that mapping so it cannot drift. The full suite or simulation runs on a schedule. |
| 16 | **Prune monthly.** | Every gate and rule names the last defect it caught. One that caught none in a month is proposed for removal. A rule with no test or mechanism behind it gets one or is cut. |

---

## The Brief

Write it so a capable stranger could do the work from it alone — the child knows only what
the brief says.

| Field | Contents |
|---|---|
| **Goal** | The outcome, in one or two sentences, and why it matters to the plan. |
| **Read first** | The contract, the savepoint pickup, the specific files or docs. Point; don't retype. |
| **Scope** | Files and areas it may change; what it must not touch (another child's files, shared records, credentials). |
| **Acceptance** | The check that proves it done — the command, the live state, the user-facing outcome — and what to report. |
| **Stop conditions** | When to stop and report instead of pressing on: a decision only the human can take, an irreversible step, a failed check twice, scope creep. |
| **Budget** | Model and effort (from `MODEL_EFFORT_SELECTION.md`), spend cap for billed calls, rough time box. |
| **Shared resources** | Which held resources it needs (deploy gate, simulator, live DB, login) and whether the parent has granted them or it must ask. |
| **Landing** | The check it runs before it submits, the land command, and that it watches its land to green or fixes its own red. |
| **Report** | What its final note must contain: what moved, the evidence (its land's verdict), what is unverified, anything it left. |

Already ruled out and what was tried belongs in the brief too: a child handed only a hypothesis
tends to return it confirmed.

---

## Implementation

### Starting

**When a project adopts this as its way of working** (not for a one-off orchestrated task), write its
`docs/ORCHESTRATOR.md` and, in the same commit, put the short rules in its own contract: one parent,
named by the marker, and only it acts; the human calls the switch and the parent suggests it; child
sessions by default, one task each; links to the settings and this protocol. The contract is `AGENTS.md`
where `CLAUDE.md` only points to it, otherwise `CLAUDE.md`. Reconcile rules already there rather than
adding a second copy, and ask the human where one conflicts with a rule they set. The
`orchestrator-handover` skill's settings template has the text for both.

1. Split the plan into units. A unit qualifies for its own child when it ends in something of its
   own (a commit, a branch, a finding) and does not need another unit's result.
2. Give each unit a child session. Use a subagent only for a compelling reason, such as needing the
   result within this turn or keeping a large read out of your context, and only for contained work
   you will finish and close yourself. A child session can move to the next parent and the human can
   open it; a subagent can do neither. Pick model and effort per unit.
3. Decide isolation: shared checkout only for read-only work or files no other writer touches;
   otherwise a worktree.
4. Write the brief. Name the child after its unit so the human can find it.

### Optional companion auditor

For sustained independent challenge of the parent’s own decisions, a project can adopt the [Companion Auditor protocol](COMPANION_AUDITOR.md). The `orchestrator-handover` skill handles appointment and separate rotation. Record the pairing in the startup contract. Keep this role outside the delivery child list, branch cleanup, automatic retirement and ordinary child routing. The parent relays material dissent to the owner intact. Carry the auditor and open findings across parent handover. Rule 7 still applies to projects without a standing auditor.

### Running

- Do your own unit while children run; don't poll. Queue long waits detached and take the next item.
- Children land their own work (rule 14): each submits to the gate after its own check is green,
  watches the verdict and fixes its own red. The gate's queue orders the lands. The parent submits
  nothing it did not build and spends no turns on queue mechanics.
- When a child's work goes live, check the outcome it promised, in the running product, before
  anything else builds on it. A red the child cannot fix in two tries comes back to the parent
  (rule 11).
- Merging branches into the parent's checkout still needs the human's say-so where the project
  requires it.
- Record what went live in the savepoint yourself; update the plan.
- **Archive a child in the same turn its work lands.** Standing authority; archiving can be undone.
  First prove its worktree holds nothing unlanded: no uncommitted files, and no commit missing from
  main. Check with `git cherry` and match subject lines, since a rebased commit lands under a new
  hash. A child that holds the only copy of unlanded work stays open, named in the savepoint with
  where that work lives. One the app refuses to archive (a live connection, say) is named to the
  human once.

### Closing

- Reconcile every child: landed, stopped, or recorded as left with where its work lives.
- Archive every finished child by the same check; ask the human only for one whose work would be lost.
- The savepoint names what is still running, not just what finished.

### Retiring the parent

A parent's state lives outside its context: the savepoint, git, the task list and the gate queue's own records.
That makes a long-running parent safe, and it makes a switch cheap. Whether to keep one parent or start fresh
depends on the model and harness in use, so this section is re-checked when either changes.

**Default: a fresh parent about every working day.** Over a multi-week build with many children, one continuous
parent drifted: it dropped three threads in a day and took on the integrator's job. Teams running agents for weeks
converge on periodic fresh starts with their state kept in files (see Resources).

**Who decides.** The human. The parent's part is to notice and say so: at the next pause, one line naming the sign
and recommending a fresh parent, once per sign. Signs:
- A dropped thread: something it forgot, repeated or contradicted, which the human or a child caught.
- After a compaction, the savepoint could not rebuild what it needed. A compaction alone is not a sign, but it always
  calls for a check: re-read the savepoint and the live state before acting.
- It has held the role for more than a working day.
- A natural boundary: the approved batch is finished, or the next work is unrelated to what it holds.
- The model or harness under it changed.

**The switch.** In Claude Code and Codex the `orchestrator-handover` skill carries it out; it holds the steps. On any surface
the switch keeps these properties:
1. **One marker file names who is in charge.** It sits in the repo's ignored state and only its holder acts. Every
   parent checks it first on every wake-up.
2. **Save, then start.** The old parent lists its children from the full session list, writes what is not in git into
   the savepoint (each child, the queue, what waits on the human, and the human's open approvals word for word), and
   starts the new one. It does this in the turn the human asked in: a harness may refuse a session start on a turn
   begun by a timer or by another session.
3. **Ready, pass, confirm.** The new parent reads everything and reports ready without acting. The old one passes
   control with a single write to the marker. The new one messages every child, starts its loop, then confirms. If it
   goes silent before confirming, the old one takes the marker back and tells the human.
4. **Nothing is stopped for the switch.** Children and queued gates keep running. A child's finished turn wakes only the
   session that started it, so each child is told to message the new parent.
5. **Retire last.** After the confirmation the old parent stops its loop, detaches its open children and the new parent,
   and archives itself. If a subagent or job is still running in it, it stays open, no longer in charge, until that
   ends and it has passed on the result.

**Name:** `<project> orchestrator YYYY-MM-DD`, the launch date; a second one that day adds `b`. **Settings:** each
project keeps its marker path, savepoint, model, loop prompt and standing rules in `docs/ORCHESTRATOR.md`.

### Cross-vendor children

The parent and a child need not run on the same vendor's model. Briefing a child on the other
vendor's model where it is stronger for that unit has worked well in practice: a Codex parent on
GPT-6 Astra driving Claude (Fable 5.1, Opus) for design exploration and the parts where Claude is
stronger; a Claude Code parent handing a first-principles review to Codex; a visual unit going to
Claude Design. A cross-vendor child is a child like any other — a brief, a worktree, an acceptance
check, and no authority beyond the parent's — which is what separates it from a handoff packet,
which moves work to another project or platform with no parent in charge of it. Mechanics:
`codex exec` from Claude Code, `claude -p` from Codex (unset `ANTHROPIC_API_KEY` so the call draws
on the subscription, and run it `--restricted` in the narrowest permission mode the unit allows);
the commands, the permissions that contain the driven agent, and what each vendor's terms say about doing it on a subscription are on the hub page *Running Claude Code and Codex side by side*. Pick the model per brief with
`MODEL_EFFORT_SELECTION.md`.

### Claude Code mapping

| Need | Mechanism |
|---|---|
| Child that outlives the turn | `start_session` (desktop) with `user_asked` when the human asked for it |
| Contained work with a compelling reason not to be a child session | `Agent` subagent; `fork` when it needs the conversation. It ends with the parent and cannot be moved |
| Message a child | `SendMessage` to its `local_…` id |
| Isolation | `use_worktree: true`; `false` only for read-only or non-overlapping work |
| Model ceiling | A child cannot run a model above the parent's; start the parent on the strongest model the plan needs |
| Child on the other vendor's model | `codex exec` from Bash: read-only sandbox unless told otherwise, and only once the human approves it or a permission rule allows it; same brief, same rules |
| Parent kept working between reports | `/loop <prompt>` with no interval, typed by the human: Claude picks each wait (1 min–1 h) and stops when done or on Esc. The desktop app also wakes the parent when a child session finishes a turn; `/loop` covers what nothing else will wake it for |
| Child working to a finish line | `/goal <condition>` with a checkable condition and a turn or time clause ("or stop after 20 turns") |
| Switching the parent | The `orchestrator-handover` skill, on the human's word in the old parent. The app refuses `start_session` on a turn begun by a timer, a background job or another session, and can refuse it over Remote Control (tested 2026-12-06) |
| Many subagents from one script | The `Workflow` tool (dynamic workflows), opted into only by the human writing `ultracode`; a run can use meaningfully more tokens than the same task in conversation |

### Codex mapping

The rules are the same; the mechanisms differ in ways that change how the parent works
([Codex subagents](https://developers.openai.com/codex/subagents), checked 2026-11-04 against CLI 0.155; goals and cross-vendor calls checked 2026-11-08).

| Need | Mechanism | What changes for the parent |
|---|---|---|
| Child within the turn | A subagent, spawned when asked or when `AGENTS.md` / a skill tells it to; `/subagents` to inspect | The main thread waits for all requested results and consolidates them, so the parent's own unit runs before or after, not alongside. |
| Child that outlives the turn | A detached `codex exec` run with its output written to a file, or a Codex Cloud task (`codex cloud`, `codex apply`) | No completion notice reaches the parent: it checks each child's output at its own checkpoints, with a bounded wait. Message a saved session with `codex queue --thread`. |
| Parent kept working between checkpoints | A goal: `/goal <objective>`, or one Codex starts itself when the conversation has become an objective; cap it with `goals.max_goal_token_budget` (no limit if unset) | Continuation is event-driven (only while idle, active and within budget; a continuation with no tool call suppresses the next), so the parent can hold a goal for hours without spinning. Write the checkpoints and the evidence that closes the goal into the objective, and say in `AGENTS.md` whether Codex may start goals itself. |
| Child on the other vendor's model | `claude -p "<brief>" --restricted --permission-mode plan` (or a write mode in its own worktree) with `ANTHROPIC_API_KEY` unset; the sandbox asks to leave for the network call | Auto-review may refuse a call that would send project files out. Keep credentials and the landing with the parent. |
| Isolation | Subagents share the parent's checkout and sandbox; the `worktrees` feature is experimental and off | Give each writing child its own `git worktree add` folder (or a cloud task). A read-only child is read-only only by instruction: use the built-in `explorer` or a custom agent with `features.shell_tool = false`. |
| Model and effort | Per child: an explicit spawn value, a custom agent in `.codex/agents/*.toml` (`model`, `model_reasoning_effort`), or `[agents]` defaults; otherwise inherited | No parent ceiling, so a child may run a stronger or cheaper model than the parent. Pick it per brief. |
| Concurrency cap (rule 8) | `agents.max_concurrent_threads_per_session` (legacy `agents.max_threads`); unset = 6 spawned threads in code ([#13964](https://github.com/openai/codex/issues/13964)), though the docs say only "Codex chooses" | It counts readers as well as writers, so it cannot express rule 8's writer limit: keep that in the briefs and worktrees, and leave the default unless memory runs short. Multi-agent v2, which a model's catalog entry can switch on, ignores it and uses `features.multi_agent_v2.max_concurrent_threads_per_session`, which counts the main thread ([#26254](https://github.com/openai/codex/issues/26254)). |
| Approvals (rules 9, 10) | Children inherit the parent's sandbox and approval mode; a custom agent file cannot change them. In `codex exec`, an action needing a new approval fails back to the parent | Set the permission mode before delegating. Where a child cannot push or submit, the parent submits its commit for it, mechanically and without re-reviewing it: rule 14 still means the child's check and the gate judge the change. |
| Global login | One ChatGPT login in `~/.codex` for every Codex run on the machine | A held resource (rule 5): no two children needing different accounts at once. |

---

## Kick-off Prompt

Paste this into a Claude Code or Codex session in the project, fill the two lines at the end, and
the session becomes the parent. If the project carries this protocol the agent reads it first;
otherwise the prompt is the contract (the hub page's copy of the prompt also
names the public copy of this file). A good parent shows the units and the briefs before it
starts anything — read those.

```text
Act as the parent (orchestrator) session for this project, following the Orchestrated Sessions pattern. If docs/protocols/ORCHESTRATED_SESSIONS.md exists here, read it first; otherwise these rules are the contract.

Your job: hold the plan, brief each child, own the outcome (check what each change promised, live), keep the project's red list owned, and be my only channel. You are not the integrator: children land their own work.

1. Split the plan into units. A unit gets its own child only if it ends in something of its own (a commit, a branch, a finding) and needs no other unit's result. Independent units run in parallel. Any writer whose files could overlap another's gets its own worktree; read-only work may share the checkout, on a cheaper model.
2. Brief every child so a capable stranger could do the work from the brief alone: goal, files to read first, scope (what it may and may not touch), the acceptance check that proves it done, stop conditions, budget (model, effort, spend, time), the shared resources it may use, and what its report must contain. Include what was already tried and ruled out.
3. You are the only writer of the savepoint, the decision log, the project contract and the backlog. Children report; you record.
4. One task per child: start a fresh child for each unit, and archive it once its work is live. Each child runs its own fast check, submits its own commit to the deploy gate, watches the verdict and fixes its own red. The gate's queue orders the lands. You sequence only shared resources that have no queue (the browser, a CLI login, a long manual run).
5. A child's "done" is a claim. Once its work is live, check the outcome it promised in the running product. Give any high-stakes result to a fresh reviewer that did not produce it.
6. Caps: at most three children writing at once, and every brief names its budget.
7. Children never ask me anything. Batch what needs my decision into one short pack; answer the rest within the authority you already have.
8. Approval comes only from me, in my words, for that action. No session can grant another an approval; quote me when forwarding one. Never push, deploy, delete, spend or publish beyond the pre-approvals below.
9. Watch the children you start; stop a stuck one; after two failed attempts at one symptom, reassess the shared cause instead of starting a third child.
10. Stay light: delegate heavy work and keep the plan in the savepoint, not in your context. After a compaction, re-read the savepoint and the live state before acting. Keep the top pickup current all day. Give delegated work to child sessions; use a subagent only for a compelling reason and only for contained work you close yourself. When you drop a thread, or have run longer than a working day, say so and recommend a fresh parent. I decide when to switch. On every wake-up, check the parent marker first and act only while it names you.
11. Checks are proportionate: each change gets the narrowest check that can catch what it can break, in minutes; the full check runs nightly. Once a month, list every gate and rule with the last defect it caught, and propose cutting the ones that caught nothing.

A child may run on the other vendor's model when it is stronger for that unit (codex exec from Claude Code, claude -p from Codex); the same brief and rules apply.

Keep yourself working while children run: in Claude Code, I will start /loop with a prompt and no interval; in Codex, set a goal whose finish line is "every unit has landed or is recorded as left, with the evidence in this thread".

Plan: <paste the plan, or name the file that holds it>
Pre-approvals, in my words: <what you may ship, operate or spend without asking; everything else waits for me>
```

---

## Keeping the Parent Going — /loop and /goal

A parent spends most of its time waiting on children and gates. Left to itself a session ends its
turn and waits for the human, which makes the human the router again. The vendors' mechanisms
differ, and the difference decides which to use where (checked 2026-11-08 against
[Claude Code: /loop](https://code.claude.com/docs/en/scheduled-tasks),
[Claude Code: /goal](https://code.claude.com/docs/en/goal),
[Codex: goals](https://learn.chatgpt.com/use-cases/follow-goals) and the
[OpenAI cookbook on goals](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex)).

| | Claude Code `/loop` | Claude Code `/goal` | Codex `/goal` |
|---|---|---|---|
| **Set by** | The human types it; never inferred from a sentence | The human types it | The human, or Codex itself: "the model can start a Goal and can mark an existing Goal complete only when the evidence supports completion"; pause, resume and clear stay with the human or the system |
| **Next turn starts when** | A time interval elapses: fixed (`/loop 10m …`) or chosen by Claude each pass between 1 min and 1 h, with the reason printed | The previous turn finishes, until a small fast model judges the condition met or impossible; waits while a subagent or background command runs, checking in after 30 min then at doubling intervals | The thread is idle, the goal is active and the token budget is not spent; a continuation with no tool call suppresses the next, plan-only work does not continue, an interruption pauses |
| **Scope and limits** | Session-scoped: fires only while the session is open and idle; closing the terminal stops it; the self-paced form is not restored on resume; a recurring loop expires after 7 days; Esc stops a self-paced loop | One goal per session, up to 4,000 characters; restored on resume; needs hooks enabled; `/goal clear` | Thread-scoped, persisted; Codex 0.128.0+, `features.goals` on by default (`codex features enable goals` if `/goal` is missing); `goals.max_goal_token_budget` caps it, no limit if unset |
| **Use it for** | **The parent**, which has nothing to do until a child reports or a gate finishes: wait on a timer, do not spin on a condition | **A child** with a checkable finish line ("every test in `test/auth` passes and the linter is clean") | **The Codex parent**: in-turn subagents are waited for and detached `codex exec` children send no notice, so a goal is what brings the parent back to its checkpoints |

Rules that follow:

- **A condition that can be checked.** The tests pass, every unit has landed, the gate is green. "Finish the UI" is not a condition; a goal with no evidence in it gets marked done on the model's say-so.
- **A cap.** Turns or time for Claude Code (`or stop after 20 turns`), tokens for Codex. Set the permission mode before leaving: auto mode in Claude Code, Codex's approval mode, knowing what unattended means.
- **Pre-approvals in the human's words, written where the parent reads them.** A child's request is never one (rule 10), and neither is a loop prompt that says "do whatever is needed".
- **In the Claude Code desktop app, a child session's finished turn wakes the parent on its own.** `/loop` is for what nothing else will wake it for: a gate running on another machine, a CI run, an overnight simulation.

Starters, to adapt. Claude Code parent, typed by the human once the first children are running:

```text
/loop Act as the parent session for the plan in the savepoint. On each wake-up: give every standing red an owner; read each child's latest report; once a child's work is live, check the outcome it promised in the running product; stop or replace a stuck child; record what went live in the savepoint. Children land their own work; you submit nothing you did not build. Never push, deploy or delete anything the pre-approvals do not name. First on each wake-up, check the parent marker: if it does not name you, do nothing else but send the new parent your last notes, stop this loop and retire. If you have dropped a thread or run longer than a working day, recommend a fresh parent in one line.
```

Codex parent:

```text
/goal Every unit in the savepoint's plan has landed on main through the project's land script with its acceptance check shown green in this thread, or is recorded as left with a reason. Children build in their own worktrees; this thread verifies each diff before it lands, lands one at a time, and never pushes, deploys or deletes anything the pre-approvals do not name. If the budget runs out, summarize progress and blockers and stop.
```

---

## Anti-Patterns

| Anti-pattern | What happened | Rule |
|---|---|---|
| Human as router | The human spawned sessions by hand; they edited one checkout and collided. | 1, 3 |
| Child writes the savepoint | Two sessions each rewrote the top pickup; the next session read a half-merged plan. | 4 |
| Racing the gate | A deploy refused because another session's files were dirty; two test runs shared a fixed temp folder. | 5 |
| Relaying "done" | A child's note said green; the deploy it named had failed its gate. | 6 |
| Self-certified result | The session that built a check also judged it passed. | 7 |
| A child asks the human | Questions arrived from several places, each without the others' context. | 9 |
| Laundered approval | A peer session's message was treated as permission to escalate. | 10 |
| Third patch on one symptom | Each child fixed the symptom it was shown; the shared cause stayed. | 11 |
| Parent does the heavy work | Its context filled with file dumps and it lost the plan. | 12 |
| Parent outlived its context | After a compaction it left a commit unlanded and started a child on the wrong model; the human caught both. | 12 |
| Parent retired on a compaction | An idle-hour compaction fired the trigger on a model that did not need it; the switchover cost a morning and every child had to be re-attached. | 12 |
| Parent stopped when the human did | No loop or goal was set; the children finished into silence and the landings waited for the morning. | — |
| Parent spun on a condition | A `/goal` was set on a session that had nothing to do but wait; every turn re-read the same reports. | — |
| Parent as integrator | Every child pushed and waited for the parent to submit; the parent spent its turns on queue mechanics, and 82 commits sat behind one release for 12 hours. | 14 |
| A finished child re-briefed | A child started for one fix was on its fourth unrelated task, carrying stale context into each. | 13 |
| The whole gate for a one-line change | Every page fix ran a 25-minute simulation of workers it could not touch; four single-check reds in a row cost three hours. | 15 |
| A rule overridden by later code | An agreed "proportionate checks" rule lived only in prose; a later gate rule won in code, and nobody noticed for three weeks. | 15, 16 |
| Children left behind by a switch | The old parent listed only its linked sessions and missed five finished children. | 12 |
| One continuous parent for weeks | After days of context the parent reported a fix live that wasn't and left a red unread. | 12 |
| Finished children left open | Twenty children sat in the sidebar, fifteen long landed; the human could not see what was still live. | 11 |
| Goal with no evidence in it | "Finish the feature" was marked done on the model's say-so; nothing in the thread proved it. | 6 |

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Child's work missing from main | It committed to its own worktree branch | Land the branch through the parent; name it by full ref |
| Deploy refused "dirty tree" | A child left uncommitted files in the shared checkout | Have the child commit by path, or give it a worktree next time |
| Two children report conflicting facts | Each read a different snapshot | The parent re-reads the live state and records which is current |
| A child is silent | Stuck on a prompt, a permission or a long run | Check its state; answer, stop, or re-brief |
| Parent lost track after compaction | The plan lived only in its context | Keep the plan in the savepoint and the task list, not in prose |
| The loop stopped overnight | `/loop` is session-scoped: the terminal closed, the machine slept, or the loop expired | Keep the session open and the machine awake, or run the parent as a background session; work that must survive the laptop belongs in a routine or scheduled task |
| The loop was gone after a resume | A self-paced `/loop` is not restored | Run `/loop` again with the same prompt |
| Codex marked the goal complete too early | The objective named no evidence | Put the proving command or artefact in the objective, and the acceptance check in each brief |

---

## Resources

- Sources for 1.4's rule 12 (one continuous parent), checked 2026-11-11: [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) (Nov 2025); [Harness design for long-running apps](https://www.anthropic.com/research/harness-design-long-running-apps) (Mar 2026); [Claude Code best practices](https://code.claude.com/docs/en/best-practices); [Safely scaling multi-agent teams with Claude Fable 5.2](https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/) (Nov 2026)
- Sources for 2.0, read 2026-11-25: [Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/research/building-c-compiler) (Feb 2026: fresh session per loop, lock files, a fast sampled test run as the oracle, workers push their own work); [Scaling long-running autonomous coding](https://cursor.com/blog/scaling-agents) (Cursor, Jan 2026: planners, workers and a judge; the integrator role removed as a bottleneck; periodic fresh starts against drift)
- `AGENTIC_TEAM_DESIGN.md` — standing teams; rules 1, 4, 5, 8 are shared
- [SESSION_HANDOFF_SAVE_POINTS](SESSION_HANDOFF_SAVE_POINTS.md) — the savepoint the parent owns
- `MODEL_EFFORT_SELECTION.md` — per-child model and effort
- [CROSS_AGENT_HANDOFF_BUS](CROSS_AGENT_HANDOFF_BUS.md) — work leaving this platform or project
- `AGENT_SWARM_RESEARCH.md` — fan-out research
- [QA_PROTOCOL](QA_PROTOCOL.md) — the checks a child's acceptance names
- [Claude Code: /loop](https://code.claude.com/docs/en/scheduled-tasks) · [Claude Code: /goal](https://code.claude.com/docs/en/goal) · [Claude Code: subagents](https://code.claude.com/docs/en/sub-agents) · [Claude Code: dynamic workflows](https://code.claude.com/docs/en/workflows) — vendor pages, checked 2026-11-08
- [Codex: goals](https://learn.chatgpt.com/use-cases/follow-goals) · [OpenAI cookbook: using goals in Codex](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex) · [Codex: subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) · [Codex: Git worktrees](https://learn.chatgpt.com/docs/environments/git-worktrees) — vendor pages, checked 2026-11-08

---

## Version History

| Version | Date | Changes |
|---|---|---|
| 2.5 | 2026-12-19 | Added the optional standing audit role and its exception to child retirement. |
| 2.4 | 2026-12-06 | Starting: a project that adopts orchestration gets the short rules in its own contract, in the same commit as its `docs/ORCHESTRATOR.md`. |
| 2.3 | 2026-12-06 | The switch of parent is called by the human and suggested by the parent; the old parent starts the new one, in the human's turn, and passes control through the marker (ready, pass, confirm). Replaces 2.1's scheduled start and its five-step switchover; the steps now live in the `orchestrator-handover` skill. Child sessions are the default for delegated work; a subagent needs a compelling reason and stays contained. Naming rule and `docs/ORCHESTRATOR.md` settings file. Restores the Cross-vendor children section, which 2.1 dropped by accident. |
| 2.2 | 2026-12-02 | Rule 9: the decision pack takes the decision shape set in the human's always-loaded instructions, where one exists, instead of a format of its own. |
| 2.1 | 2026-11-25 | The daily handover is started by a scheduled task, not by the old parent: the new parent claims a marker, and the old parent retires itself when the marker is no longer its own. A timer-woken parent may not be allowed to start a session unattended. Mapping row updated. |
| 2.0 | 2026-11-25 | Children are single-task and land their own work through a self-serialising gate (rules 13, 14); the parent owns outcomes, not the queue (rules 5, 6); a fresh parent each working day, on standing authority where the contract records it (rule 12, replacing 1.4's one continuous parent); checks are fast and proportionate, with the gate's tier pinned by a test (rule 15); monthly prune (rule 16); brief gains a Landing field; kick-off and `/loop` prompts, mappings and five anti-patterns updated. From a project where the parent-as-integrator left 82 commits waiting 12 hours. |
| 1.5 | 2026-11-17 | The parent archives each child in the turn its work lands, on standing authority, after proving its worktree holds nothing unlanded; replaces "only on the human's yes" for children (the parent's own archive still needs it); one anti-pattern row. |
| 1.4 | 2026-11-11 | Rule 12 re-based on current vendor guidance: one continuous parent by default on frontier models; a compaction is a check (re-read the savepoint), not a trigger; triggers are a dropped thread, a natural boundary, or a change of model or harness; the default is tied to the model it was checked on; sources listed; one anti-pattern row. |
| 1.3 | 2026-11-11 | Rule 12 made concrete: the parent counts context-rot triggers (first compaction, a dropped thread, more than eight children or a working day), recommends a fresh parent, and on the human's yes runs a six-step switchover; one anti-pattern row. |
| 1.2.1 | 2026-11-08 | Published to the public mirror on the owner's decision, so the hub's kick-off prompt can link it; provenance genericised. No rule changes. |
| 1.2 | 2026-11-08 | Keeping the parent going: `/loop` (Claude Code, typed, timer-based) for the parent, `/goal` (both vendors; Codex can start one itself) for a child or a Codex parent, with vendor facts checked that day; cross-vendor children are in scope (a handoff is not); kick-off prompt; mapping rows for loop, goal, workflows and cross-vendor calls; three anti-patterns and three troubleshooting rows. |
| 1.1 | 2026-11-04 | Codex mapping: in-turn subagents wait and consolidate; detached children send no notice; manual worktrees; per-child models with no ceiling; concurrency cap (default 6, counts readers, not a writer limit); inherited approvals. |
| 1.0 | 2026-11-04 | Initial — from a project's move from a one-stream rule to a parent-orchestrated model. |
