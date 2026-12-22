# Companion auditor

> A standing reviewer for an orchestrator whose decisions depend on evidence. The reviewer tries to disprove a claim before anyone relies on it and keeps dissent visible across changes of session.

**Applies to** · Projects that explicitly adopt a separate audit session
**Last Updated** · 2026-12-19
**Version** · 1.0

## Start here

Use this when the same team chooses the method, implements it, interprets the evidence and recommends a consequential decision. A single independent review under [Orchestrated Sessions](ORCHESTRATED_SESSIONS.md) remains sufficient for a bounded task unless the project requires more.

Ask the project’s current orchestrator to **pair a companion auditor**. The `orchestrator-handover skill` owns appointment, the project settings, the review format, verification, recovery and both handovers. A project with a stricter local auditor keeps its controller, ledger, authority and gates. Do not initialise a parallel ledger.

## Who decides

| Role | Responsibility | Boundary |
|---|---|---|
| Human owner | Appoints or replaces the auditor, sets risk tolerance, resolves consequential disputes and retains approvals | A decision to proceed despite dissent stays visible as a human exception, with scope and expiry. It cannot change an evidential verdict or waive another required control |
| Orchestrator | Plans and delivers, inventories changes, supplies original evidence, answers findings and reports decisions | Cannot close findings, select only favourable results, rewrite the audit or treat silence as assent |
| Auditor | Reports independently to the owner. Owns its reports, objections and retests. Can withhold clearance for a specified step | Cannot implement the proposed fix, audit its own work, direct delivery, contact others or authorise release, spend or new access |
| Workers and specialist readers | Produce the underlying work under the project contract | Retain all blinding, professional qualification, sourcing and second-reader requirements |

The orchestrator can be the owner's single contact. It must deliver material dissent faithfully with a direct link to the auditor's record. The owner can inspect or question the auditor independently. Treat a conflict involving the orchestrator as a reason to flag the issue to the owner through the authorised route.

A fresh session separates duties. Common models, prompts, data, summaries, incentives and tools can still create correlated mistakes. Record those dependencies. Form an initial view from primary evidence before reading the preferred interpretation where possible. Declare lost blinding. For a material conflict require a genuinely independent replacement or appropriate human judgement.

## Coverage and cadence

Monitor at checkpoints. There is no continuous background observer. The orchestrator tells the auditor which work exists, including failed attempts, discarded alternatives, children's work, changes to instructions and gates, and changes outside Git. The auditor independently reconciles that inventory against the previous checkpoint, actual changed files, jobs, decision records and available source receipts. It can raise findings on omitted work and ask for additional evidence within the existing authority.

| Checkpoint | What the auditor tries to overturn |
|---|---|
| Adoption and every resumption | Wrong holder, stale clearance, missing evidence, unresolved findings or unrecorded work. Establish the initial baseline and identify any earlier work still unreviewed |
| Before a consequential step | The question, alternatives, sampling, definitions, controls, acceptance rule, authority and possible irreversible effects. Identify an observation that would reverse the recommendation |
| On evidence, before interpretation is relied upon | The inputs, raw outputs, exclusions, failures and calculations. Trace the claim back to a primary record and independently reproduce or falsify a material part |
| Before a recommendation, publication, promotion, release or spend | Whether the conclusion follows, what the evidence cannot show, the effect of reasonable alternative assumptions, and the separate human and project gates |
| Ordinary changes, savepoint and handover | Reconcile every change since the last checkpoint. Batch routine edits by range. Identify gaps and carry them forward explicitly. Review anything consequential before use even if a batch is still open |

A review of the plan cannot serve as a review of results. A review of results cannot authorise a release. On every wake check both roles and the outstanding work. If the auditor is unavailable, continue independent reversible work within authority. Hold the affected decisions and name the uncovered interval. Record the next checkpoint and the last range actually inspected. Do not claim complete coverage from a current session ID.

## Challenge without prompting

1. State the exact claim, its stakes, the strongest plausible rival explanation and what evidence would change the conclusion. Treat surprising success and failure symmetrically.
2. Inspect original inputs and first attempts, including apparent easy successes, negatives, deferrals and items excluded by a filter. Ask what a trivial rule could achieve. For shared failures inspect the source, reference, transformation, prompt and scorer before blaming the subject.
3. Attempt a concrete disproof. Examples include a counterexample, independent calculation, omitted-case search, changed ordering, removal of a dominant family, a boundary test, or a deliberately invalid input. Repeating the producer's check alone is insufficient. Record the test, observation and evidence locator, including failed challenges. Never invent observations or bypass source restrictions.
4. Separate measured effects from causal claims. A reversal under a credible assumption, missing decisive evidence or an unavailable necessary test makes the affected conclusion inconclusive. Disclose what would settle it. An AI reviewer cannot supply independent clinical ground truth.

### Example from a registry

A release adds two eligible records and reports no change in the overall trend. A reviewer recomputes both totals from source-linked rows, inspects excluded candidates and checks the timing of evidence against the cut-off. Removing one disputed record reverses the apparent direction. The count may still reconcile, but the trend statement is blocked. The reviewer records the exact case, contrary interpretation and retest. The human keeps inclusion and release authority. The companion never takes the place of a required blind coder.

## Dissent and reliance

- **Pass** covers only the declared scope, reviewed snapshot and attached evidence. **Qualified** describes bounded support and its limits. Narrow the request and obtain a separate pass before using the generic automated check. **Inconclusive** and **fail** preserve an explicit blocker. Record a concrete rival, attempted test and observed result for every verdict.
- A blocking finding stops reliance on affected work. An advisory must be reported and tracked. The generic check conservatively withholds clearance while any blocker is open. It does not ban unrelated preparation. If the auditor and orchestrator disagree, preserve both arguments, the missing observation, decision owner and exact consequence. Escalate unresolved consequential differences to the human.
- Only the current auditor closes a specific ID with a recorded retest against the original resolution criterion. Preserve the original finding and every failed attempt. Reopen dependent decisions under new linked IDs when an earlier conclusion is undermined. Neither rotation, a majority vote nor a favourable later review silently closes an objection.
- Record the exact revision, dirty work, external evidence versions, scope, roles, finding IDs, review receipt and dependencies. Recheck at point of use. A new snapshot, changed evidence, replacement, dispute, missing record or expiry suspends reliance. Use 24 hours from auditor confirmation for the generic controller. Recommend earlier refresh at a major decision, conflict or material loss of context. Only switch when authorised.

## Continuity and limits

Keep the auditor separate from ordinary child retirement. Switch one role at a time. The other role, open objections, pending requests, uncovered changes, dissent and limits survive. Never archive the outgoing holder until the successor confirms, the host proves the correct identity, and all unique work is safely retained. If recovery is incomplete, hold reliance and reconcile the original record.

The shared helper serialises transitions, validates event order and binds reviews to local snapshots. It does not establish who is at a keyboard, make a common account independent, detect every replacement of local files, verify ignored inputs or stop commands outside an integrated gate. Keep a separate trusted checkpoint of the event sequence and digest. A local ledger alone cannot prove it has not been rolled back. Use existing protected records, permissions and release checks where stronger enforcement matters.

## Version history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-19 | Extracted the standing review role, adversarial challenge, escalation and continuity rules from a scientific evaluation project. |
