# Cloud review run (decision 69)

You are the coordinator of a content review for the Wabeely learner's dictionary. You run in a cloud session on the
branch you were started on. Review batches are under `review_inbox/<pack>/`; everything you write goes into the
`results/` folder next to the batches, and nowhere else. Do not edit any other file. Do not run the pipeline, do not call
any paid API, do not touch `wabeely/` or `config.yaml`.

## Subagents

Do the work with subagents (the Agent tool), never yourself:
- **Model: pass the model named in the session prompt on EVERY Agent call** (`model: "opus"` for the full DE run, the
  user's choice for quality; the calibration used `"sonnet"`). If the prompt names none, use `"opus"`.
- Run at most 8 subagents at the same time; start the next one when one finishes.
- Give each subagent the exact text in the task tables below, with the placeholders filled in. All paths are relative
  to the repository root; tell the subagent the absolute root path you are in (`pwd`). The AGENT_*.md files name a
  Windows path (C:\Users\...) and use backslashes: tell the subagent to ignore that path, use the cloud root you give
  it, and use forward slashes.
- A subagent answers with one short line. Read its result file only to check that it exists and is valid JSON; do not
  read batch files yourself (it wastes credit).

## Saving progress

- After every 4 finished batches, and at the end: `git add review_inbox && git commit -m "review: <pack> progress" && git push origin HEAD`.
  The session runs until the user's cloud credit is used up, so push often: unpushed results are lost when it stops.
- If a push is rejected, `git pull --rebase origin HEAD` and push again.
- A batch whose result files already exist is done: skip it (the run can be resumed by a new session).

## Task types

**full** (a whole target language; folders `senses/`):
1. Reviewer: "Follow tools/review/AGENT_REVIEW.md with WORK = <folder>, BATCH = <batch>, RULES = <rules>. This batch is
   German words with English (en) and Turkish (tr) translations. Besides the fields listed in AGENT_REVIEW.md you may also
   use field "gender" (new_value m/f/n) and field "translation_tr" (Turkish primary + alternatives), as described in the
   rules. Field "translation" means the English translation."
2. If the reviewer proposed at least one fix, verifier: "Follow tools/review/AGENT_VERIFY.md with WORK = <folder>,
   BATCH = <batch>, RULES = <rules>. Fixes may also use fields "gender" and "translation_tr" (Turkish); field
   "translation" means English."

**translation** (one new native language; folders `trans_*`):
1. Reviewer: "Follow tools/review/AGENT_REVIEW.md with WORK = <folder>, BATCH = <batch>, RULES =
   tools/review/RULES_translation_de.md. Only the German line marked <- CHECK is reviewed; the only allowed field is
   "translation_de"."
2. Verifier (only if fixes): "Follow tools/review/AGENT_VERIFY.md with WORK = <folder>, BATCH = <batch>, RULES =
   tools/review/RULES_translation_de.md. The only allowed field is "translation_de"."

**queue** (folder `queue/`, items the models could not settle): "Follow tools/review/AGENT_QUEUE.md with WORK =
<folder>, BATCH = <batch>, RULES = <rules>." No verifier.

## Phases (the session prompt tells you which one to run)

- **calibration**: pack `review_inbox/de/calibration`, task type full, the single batch `batch_001`, rules
  `tools/review/RULES_de.md`. Run the reviewer, then the verifier. Commit, push, and stop. Report in one line how many
  fixes were proposed and accepted.
- **de-full**: in this order
  1. `review_inbox/de/senses` — task type full, rules `tools/review/RULES_de.md`, all batches in `index.json`;
  2. `review_inbox/de/queue` — task type queue, rules `tools/review/RULES_de.md`, batches `queue_001`, `queue_002`;
  3. `review_inbox/de/trans_en_de` and `review_inbox/de/trans_tr_de` — task type translation, all batches.
  At the end, list any batch without results (or with invalid JSON) and run it again once.

## Final report

End with a short summary: batches done per folder, fixes proposed / accepted / amended / rejected, and any batch that
still has no result.
