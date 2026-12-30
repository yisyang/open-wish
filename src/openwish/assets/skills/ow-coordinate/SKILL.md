---
name: ow-coordinate
description: Coordinate several authorized OW changes or investigations at once through worker sessions in isolated worktrees, with one round record, independent review, serialized integration and close-out. Use when the human asks for parallel or coordinated work. Honor OW opt-outs.
---

# Coordinate

Load `ow-core` and read `openwish/policy.md`. A round runs named changes side by
side; each still follows the ordinary skills. Coordination adds isolation,
integration and a record, never authority.

1. **Propose the round.** From `ow ready`, name each change and the tasks in scope
   (delivery, investigations, or previews that settle screens before a later round
   builds them), what can run concurrently, the base revisions and the integration
   targets. First
   find the questions the round would otherwise raise later (Discover ahead of
   delivery in `ow-plan`) and preview each unseen surface (Commit progressively in
   `ow-plan`). Ask only material questions, in one batch, then wait for an explicit
   instruction to begin. That authority covers the named scope only; fast-forward
   applies per named change (`ow mode fast-forward C-001`). Before launch a fresh
   reader (`ow-review`) goes through the plan, the coordinator's brief and one worker
   brief of each kind.
2. **Keep one round record** outside the repository: the human's brief verbatim,
   agreed scope and authority, bases, integration order and decisions. Read
   sessions, worktrees, branches, task states and check results from their own
   stores; copies in the record go stale. Re-read
   the record and brief after compaction, interruption or resumption; never ask the
   human to resend them. Keep the round's evidence where it survives a restart, and
   restart nothing its sessions depend on until the record says the round is
   complete.
3. **Set up workers.** One worktree and branch per change, and per component in a
   submodule project, from the agreed base; one writer each. Verify directories,
   roots, branches and bases before sending work. Brief each worker with its task,
   the files and interfaces to start from, the checks to run, and the duty to report
   every choice made on the human's behalf (Writing instructions below). A brief that
   quotes the linked needs' acceptance and names the rule-doc sections replaces the worker's `ow context`. A
   worker verifies its own task (step 4 of `ow-implement`), submits its result and
   stops. Only the coordinator runs `ow mode`, `ow record-review`, `ow close` and
   `ow clean`.
4. **Run and review.** Keep independent work moving; serialize shared-interface and
   migration conflicts. A successor task may start on its predecessor's submitted
   work before review, and reconciles if review changes it. Wait for whichever
   session finishes first and act on its result; never let one slow session hold
   finished results, and never pause the round to report progress. Each change gets
   one independent review, when its tasks are done, from a fresh session that
   implemented and corrected none of it. A task is reviewed earlier only when other work builds on a commitment point it sets
   (Commit progressively in `ow-plan`); previews, static mocks and tasks that only
   add tests or records get no review of their own. Blocking findings (`ow-review`)
   go back to a worker, then to re-review. Keep your context for coordination: you
   fix plans and instructions, and product work goes to workers. A small, obvious edit
   that costs less to make than to explain you make yourself, once no worker is writing
   there; it stays inside the change's review.
   - **Objections.** Anyone may object to an instruction or design, with evidence and the
     design they would use; only dependent work waits. Read the code before you answer.
   - **Gate questions.** Answer a worker's question from needs, rule docs, recorded
     decisions or code when they settle it, and decide a reversible choice without
     asking (Reversible choices in `ow-plan`). An unseen surface found during the
     round is built on its proposal and shown as a first look; it holds no work.
     Only a commitment-point decision, or a contradiction the rules' own sections do
     not settle, reaches the human, as one question with its cases; other work
     continues.
   - **Loops and stalls.** When a check fails three times, a review blocks twice, a
     change outgrows its plan or nothing integrates for an hour, stop retrying and apply
     Diagnose before retrying (`ow-implement`) yourself. Without a known cause, or when
     intent would change, tell whoever directs the round what failed, what was tried and
     the options; other work continues.
   - **Look at the whole.** After a few hours a fresh reader asks whether this is still the
     right work: what users gained for the time, what returns under different names,
     which costly part is a want.
5. **Integrate one change at a time** on an integration branch; changes that overlap
   only in generated or data files may go together, regenerated and checked once,
   with a failure traced to its change. Reconcile with the current target and rerun
   affected checks. Then, in this order: commit component revisions and their pins,
   record or refresh each review (`ow-review`), publish. It is ready to
   release once its CI passes. Never merge the target into a worker's branch. Hold
   effects that could disturb running checks (deploys, restarts, large transfers on
   a shared host) until those checks finish.
6. **Learn from the round.** Sort what went wrong by cause, not by case, and compare it and
   the time spent with earlier rounds. Take the strongest prevention worth its cost:
   remove the cause (a design, type, tool or default), else catch it in a check that
   already runs, else a rule where the one who needs it reads it, else a memory note. A
   cause that returned despite a rule or note needs one of the first two, and the failed
   text goes. For the largest avoidable cost, preferably remove a step, and name the
   measure it should move; the next round keeps it only if that moved and no defect
   escaped. No lesson weakens the quality bar, reviews, needed checks or these measures;
   a project policy may reserve lessons for the human. With memory on, note it as a
   `round-lesson`, and earlier ones' verdicts (`--refers`); a lesson a newer one now says is
   rated `merged --into` it, never `wrong`.
7. **Report and close out.** Report each change as in `ow-review` step 7, choices
   made on the human's behalf first, then the round's lessons. Closed changes wait
   for the human's response (Dispose closed changes in `ow-consolidate`). Once integrated work is published,
   update local default branches, remove each worktree and branch after confirming
   its content is integrated, delete what only the round needed (scripts,
   fixtures, resources, evidence nothing retained cites),
   and mark the record complete.

## Writing instructions

For briefs, task acceptance, project rules and lessons.

- **Give** the intent and why, the facts with file and line, the boundary, and what you
  did not check. Leave out what the receiver already has and steps they would choose well.
- **Say what is wanted,** with the reason, rather than a list of forbidden cases. A number
  becomes the goal: state it only as a limit whose crossing does harm.
- **Read it literally** as its receiver would: what does following it produce? Two rules
  that disagree cost more than either.
- **Correct it in place.** A rule that failed is replaced, not joined by a second one;
  delete text whose absence would change nothing. Prefer a check, type or default to a
  sentence.
