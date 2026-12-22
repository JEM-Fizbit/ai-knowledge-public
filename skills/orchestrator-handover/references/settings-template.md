# Template: settings file and contract block

Two parts, committed together when a project adopts orchestration. Part 1 becomes `docs/ORCHESTRATOR.md`. Part 2 goes into the project's contract, as the skill's "Project settings" says.

## Part 1: `docs/ORCHESTRATOR.md`

````markdown
# Orchestrator settings: <project>

Read by the `orchestrator-handover` skill and by every new orchestrator. Facts only; live state belongs in the savepoint.

| Setting | Value |
|---|---|
| Project name (used in the session title) | <e.g. Website> |
| Checkout | <absolute path of the main checkout> |
| Marker | <absolute path, in a gitignored folder of the main checkout, e.g. …/runs/orchestrator.json> |
| Savepoint | <file, and which section is the top pickup> |
| Runs in | <Claude desktop app (Code tab), or Codex> |
| Model and effort | <e.g. Opus 5.5, high. One model, no "if unavailable" fallback> |
| Suggest a switch after | 24 hours |

## Optional companion auditor

Omit this section unless the owner adopts [paired review](https://github.com/JEM-Fizbit/ai-knowledge-public/blob/main/protocols/COMPANION_AUDITOR.md). Use [companion operations](https://github.com/JEM-Fizbit/ai-knowledge-public/blob/main/skills/orchestrator-handover/references/companion.md) for the startup block, scope, identity settings and private receipt location. Preserve any stronger local protocol. The auditor remains separate from all delivery children.

## Loop prompt

<"none" if the orchestrator runs no loop, otherwise the text below. In Codex it is the orchestrator's goal rather than a `/loop` prompt.>

```text
First run the orchestrator-handover skill's marker status on <marker>; if it does not name you, stand down as that skill says. <What this orchestrator does on each wake-up.>
```

## Standing rules

- <The project's limits that a new orchestrator must know before its first action, or a link to where the contract states them.>
````

## Part 2: the contract block

Fill the placeholders, fix the links to suit the contract's folder, and drop any line the contract already says.

```markdown
## Orchestration

One orchestrator session runs this project's child sessions, under [ORCHESTRATED_SESSIONS](<docs/protocols/ORCHESTRATED_SESSIONS.md, or the link to the shared copy>). Settings: [`docs/ORCHESTRATOR.md`](docs/ORCHESTRATOR.md).

- **One orchestrator, named by the marker.** Only the session named in `<marker path>` starts children or writes the shared records (<savepoint, decision log, this file>). It checks the marker first on every wake-up, or every turn if it runs no loop.
- **<User> calls the switch to a fresh orchestrator, in any wording; the orchestrator suggests it** when it drops a thread or has run over <24 hours>. The `orchestrator-handover` skill does the switch.
- **Child sessions are the default for delegated work, one task each.** A subagent needs a compelling reason, and must be work the orchestrator finishes and closes itself.
```
