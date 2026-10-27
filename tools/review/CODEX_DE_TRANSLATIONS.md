# Full review of the remaining German translations (for Codex, 2026-10-23)

You are reviewing and fixing the German translations of English and Turkish words in Wabeely's content database. This
file is the complete task. Follow it step by step and keep the user (İbrahim) informed in short Turkish messages.

## 0. Get to know the project first (read, do not change)

Read these before anything else:

1. `CLAUDE.md`: project rules. They apply to you exactly as written ("Claude" in the file means "the agent").
   Most important:
   - never read, print or commit `.env`;
   - never run paid commands (`python -m wabeely run`, `smoke`, `tools/deepseek_review.py` without `--estimate-only`);
   - never edit files in `prompts/`;
   - never delete or git-add anything in `build/`;
   - run the tests after code changes;
   - commit in meaningful steps; never push.
2. `docs/handoff_2026-10-21.md`: current state, review method (section 4), lessons (section 5).
3. `docs/decisions.md`: decisions 65–76, especially 69 and 71 (how the German review was done so far).
4. `tools/review/RULES_translation_de.md`: **the rules you apply**.
5. `tools/review/AGENT_REVIEW.md` and `AGENT_VERIFY.md`: the result file formats you must write.

What the data is:
- `dist/content.db` is the app's database. It is built by `python -m wabeely export` from the pipeline databases
  `build/pipeline_v2.db` (English words) and `build/pipeline_tr.db` (Turkish words).
- Each English or Turkish word sense has a German translation list. The first item is the primary German equivalent,
  shown to German speakers learning English or Turkish. Up to 3 alternatives follow.
- So far only a selected 7,954 of ~25,800 German translations were reviewed (decision 71):
  - every case where the two models disagreed;
  - everything an automatic check flagged;
  - a sample of the rest.
- **Your job is everything that was not reviewed:** about 17,900 senses.

Environment (Windows):
- Use `.venv\Scripts\python.exe`.
- Set `PYTHONIOENCODING=utf-8` for every Python command; Turkish and German letters fail otherwise.
- The shell may be PowerShell: `$env:PYTHONIOENCODING="utf-8"`.

## 1. Build the batches (no API, a few seconds)

```
python tools/review/select_translations.py en de review_work_en_de_full/keys.txt --sample 1000000 --exclude review_work_en_de/entries.json:batch_001-batch_012 --exclude review_work_en_de_cloud4/entries.json:batch_001-batch_004
python tools/review/select_translations.py tr de review_work_tr_de_full/keys.txt --sample 1000000 --exclude review_work_tr_de/entries.json:batch_001-batch_012
python tools/review/build_cloud_batches.py dist/content.db review_work_en_de_full --lang en --natives tr,de --check de --size 300 --keys review_work_en_de_full/keys.txt
python tools/review/build_cloud_batches.py dist/content.db review_work_tr_de_full --lang tr --natives en,de --check de --size 300 --keys review_work_tr_de_full/keys.txt
```

- Expected counts: EN about 8,945 senses and TR about 8,932 senses, each about 30 batches of 300.
- `--sample 1000000` means "all of the not yet reviewed rest". The `--exclude` options leave out what was reviewed before.
- If the counts are far off, stop and tell the user.
- `review_work*/` folders are git-ignored on purpose; leave them out of git.

## 2. Review every batch: reviewer pass, then verifier pass

For each batch `review_work_<x>_de_full/batches/batch_NNN.txt`:

### Reviewer

Follow `tools/review/AGENT_REVIEW.md` with:
- WORK = the folder;
- BATCH = `batch_NNN`;
- RULES = `tools/review/RULES_translation_de.md`.

Apply these as well:
- Read the **whole** batch file, every entry. Only the German line marked `<- CHECK` is reviewed.
- Use the rest of the entry to identify the sense: gloss, definition, example sentence, other translations, sibling senses.
- The **only allowed field is `translation_de`**:
  - `new_value` is the German primary (repeat it unchanged if only the alternatives change);
  - `alternatives` is the complete new list of 0–3.
- Report only real problems:
  - wrong meaning or opposite direction;
  - not the sense of the example;
  - not a dictionary form (article, lower-case noun, not an infinitive);
  - misspelled;
  - archaic, regional or overly formal when an everyday word exists;
  - a wrong alternative.
- Do not rewrite what is correct or only a matter of taste.
- Expected: a few percent of entries. Earlier batches had 5–13 % proposals, nearly all accepted.
- Write `WORK/results/batch_NNN.review.json` exactly in the AGENT_REVIEW.md format:

  ```json
  {"batch": "batch_NNN", "reviewed": N, "fixes": [{"key": "...", "field": "translation_de", "new_value": "...", "alternatives": [...], "severity": "error|improvement", "reason": "..."}]}
  ```

  The key is copied exactly from the square brackets.

### Verifier

Only if the reviewer proposed at least one fix. Do a **separate, skeptical second pass**:
- If you can run a sub-agent or a fresh context for it, do so.
- Otherwise re-read the whole batch and the proposals as if someone else wrote them.

Follow `tools/review/AGENT_VERIFY.md` with the same WORK, BATCH and RULES:
- Give a verdict for every proposed fix: accept, amend or reject. When in doubt, reject.
- Write `WORK/results/batch_NNN.verify.json`.

### Rules of the run

- A batch whose result files already exist is done: skip it. The run can be stopped and resumed at any time.
- After each batch, write the user one short line, for example:
  `EN-DE batch_007: 300 kontrol, 14 öneri, doğrulama 13 kabul / 1 red (EN %23, TR %0)`.
- Never write anywhere except the `results/` folders during this step.
- Order: all EN-DE batches, then all TR-DE batches.

## 3. Collect, check and apply

When all batches of a folder are done (do EN and TR separately):

1. Merge:

   ```
   python tools/review/merge_agent_results.py review_work_en_de_full
   ```

   It lists batches without a review or verification. Finish those first.
2. Collect and run the deterministic checks:

   ```
   python tools/collect_review.py review_work_en_de_full/results.json review_work_en_de_full/entries.json reports/claude_fixes_en_trans_de_full.jsonl review_work_en_de_full/fixes_bad.jsonl en tr
   ```

   For TR: `... review_work_tr_de_full/... reports/claude_fixes_tr_trans_de_full.jsonl review_work_tr_de_full/fixes_bad.jsonl tr en`.
3. Look at `fixes_bad.jsonl`. These fixes failed the alphabet or length check (handoff section 5):
   - A value with `?`, `/`, `-`, `…` or a comma that cannot be expressed otherwise: skip it, the current value stays.
   - A value that can be written as a valid dictionary form: rewrite it by hand into an extra file `reports/claude_fixes_<en|tr>_trans_de_full_manual.jsonl` (same format) and say so.
4. Back up the pipeline database before applying. ~700 MB each; this is the only copy that may be added in `build/`:

   ```
   copy build\pipeline_v2.db build\pipeline_v2.backup_before_de_full_2026-10-23.db
   copy build\pipeline_tr.db build\pipeline_tr.backup_before_de_full_2026-10-23.db
   ```

5. Apply:

   ```
   python -m wabeely --target en apply-fixes reports/claude_fixes_en_trans_de_full.jsonl
   python -m wabeely --target tr apply-fixes reports/claude_fixes_tr_trans_de_full.jsonl
   ```

   Then apply the `_manual` files if any.
6. Rebuild and check:

   ```
   python -m wabeely export
   python -m unittest discover -s tests
   ```

   Export must report `integrity=ok`, `foreign_key_check=0`, "atlanan 0" for every puzzle language and no new IDs. If anything is skipped or fails, stop and tell the user.

## 4. Record and commit (no push)

- `docs/decisions.md`: add decision 77 in the same style as 71.
  - Include the scope, the counts per side (reviewed, proposed, accepted / amended / rejected, applied, skipped), the output files and the date.
  - Update the "(şu an 76)" counter in `CLAUDE.md`.
- `docs/progress_multilang.md`: add a "devam 20" entry.
- Commit only these, with a Turkish message:
  - the two `reports/claude_fixes_*_trans_de_full*.jsonl` files;
  - `docs/decisions.md`, `docs/progress_multilang.md`, `CLAUDE.md`.
- Do **not** touch or commit these uncommitted user files: `tools/publish_to_app.py`, `tools/add_upcoming_langs.py`, `tools/add_dev_samples.py`, `review_inbox/`.
- Do not run `tools/publish_to_app.py`; the user copies the database to the app.

## 5. Final report to the user (Turkish, short)

- Senses reviewed per side.
- Fixes proposed / accepted / amended / rejected / applied / skipped.
- 5–10 typical examples of real errors found.
- Any batch that could not be finished.
- Remind the user to run `python tools/publish_to_app.py` and that the next planned step is ES (decision 76 / handoff).
