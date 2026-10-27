# Full review of Spanish (ES) content (for Codex, 2026-10-26)

Same method as `tools/review/CODEX_DE_TRANSLATIONS.md` (decision 77). This task is larger: everything Spanish is reviewed.
- the Spanish words themselves (decision 78);
- their open review queue;
- the Spanish translations added to English, Turkish and German words.

Talk to the user (İbrahim) in short Turkish messages.

## Update 2026-10-26 (after batch 031): your scope is review only

Your usage limit will not cover all 217 batches. So:

- **Do only steps 2–3 (review and verify).** Do NOT do steps 4–6: no backups, no apply-fixes, no export, no puzzles, no decision, no commit. Claude takes over from the result files: it merges what you finished, checks it, applies it and finishes the rest.
- **Your record is the result files**, written right after each batch, never batched up for later:
  - `review_work_<x>/results/<batch>.review.json`;
  - `<batch>.verify.json` when there were proposals;
  - for the queue, `review_work_es_queue/results/<batch>.json`.

  Also update `review_work/es_2026-10-26/STATE.md` after every batch: last finished batch, totals, open questions. Keep `review_work_es/pos_issues.txt` (part-of-speech errors, see below) up to date. When the limit stops you, everything finished must already be on disk.
- **Field names: only these.** Anything else is rejected later.
  - `review_work_es` (Spanish words):
    - `definition`, `example` (+ `form_used`);
    - `translation` (= English), `translation_tr`, `translation_de` (each with the complete `alternatives` list);
    - `cefr`, `gender`, `game_eligible`, `drop_sense`.
    - Never `definition_es` or `example_es`.
  - `review_work_<en|tr|de>_es`: only `translation_es`.
  - Fix any already written proposals that used other names (batch_006: `definition_es`, `example_es` → `definition`, `example`) in their review and verify files.
- **Before writing each proposal**, re-read that key's lines in the batch file and make sure the value you change is under that key. In batch 032, the Turkish line of `egipcio` was attributed to `ecuatoriano`.
- **Read every entry carefully; your proposal rate is too low.** Batches 001–031 have 27 proposals in 4,784 senses (0.6 %).
  - The German review with the same rules found about 13 % (about 15–20 per 150-batch).
  - A blind check of 50 Spanish pilot senses found 2 real errors (4 %).
  - Typical misses to look for:
    - meanings borrowed from another language (honorar "pay a fee" from German honorieren; desenvolver "develop a project" is Portuguese/English, Spanish says desarrollar: the sense should be dropped, not given a new example);
    - a translation that is a country name for an adjective;
    - a definition that is too narrow or too vague;
    - an example that does not show THIS sense;
    - a wrong gender;
    - a translation narrowed to the example.

  Do not invent problems either: report what is really wrong.
- **Part of speech** stays out of scope. Keep listing errors in `review_work_es/pos_issues.txt` (key, current pos, correct pos, gender, reason). Claude fixes them.
- After batch 032, continue in the order of section 3.

## 0. Rules and context

All rules of `CLAUDE.md` apply to you as written ("Claude" means the agent):
- never read or print `.env`;
- no paid commands;
- never edit files in `prompts/`;
- never git-add anything in `build/`;
- tests after every code change;
- commit in meaningful steps, never push.

Read first:
- `docs/decisions.md` 69, 71, 77, 78: how DE was reviewed, how ES was produced.
- `docs/findings/es_pilot_worked_examples_2026-10-26.md`: known issues.
  - honorar (pay_fee): wrong sense.
  - coger: vulgar in Latin America, but marked suitable for the game.
- `tools/review/AGENT_REVIEW.md`, `AGENT_VERIFY.md`, `AGENT_QUEUE.md`: result formats.
- `tools/review/RULES_de.md` and `RULES_translation_de.md`: the models for the Spanish rules.
- `languages/es.yaml`: Spanish conventions.
  - Wheel: Ñ is a letter, accents dropped.
  - Definition: verb definitions start with an infinitive.
  - Gender: m/f.
  - Example: 5–12 words.
  - Translations: no article; verbs in the infinitive, with -se only when the meaning needs it.

Environment (Windows):
- `.venv\Scripts\python.exe`.
- `PYTHONIOENCODING=utf-8` for every Python command.
- `review_work*/` folders are git-ignored on purpose.

## 1. The Spanish rules are ready (read them; do not change them)

The rules were written for you and approved by the user:
- `tools/review/RULES_es.md`: full review of Spanish words.
  - Fields: `translation` (English), `translation_tr`, `translation_de`, `gender` (m/f) and the usual ones.
  - Covers pan-Hispanic usage, words that are vulgar in a large region (`game_eligible` false), reflexive verbs and inflected headwords.
- `tools/review/RULES_translation_es.md`: only the Spanish line (`<- CHECK`) of English, Turkish and German words, field `translation_es`.

If a rule seems wrong or missing while you work, do not edit the file. Ask the user and say why.

## 2. Build the batches (no API)

```
python tools/review/build_cloud_batches.py dist/content.db review_work_es --lang es --natives en,tr,de --size 150
python tools/review/build_queue_batches.py es review_work_es_queue --native en,tr,de
python tools/review/select_translations.py en es review_work_en_es/keys.txt --sample 1000000
python tools/review/select_translations.py tr es review_work_tr_es/keys.txt --sample 1000000
python tools/review/select_translations.py de es review_work_de_es/keys.txt --sample 1000000
python tools/review/build_cloud_batches.py dist/content.db review_work_en_es --lang en --natives tr,de,es --check es --size 300 --keys review_work_en_es/keys.txt
python tools/review/build_cloud_batches.py dist/content.db review_work_tr_es --lang tr --natives en,de,es --check es --size 300 --keys review_work_tr_es/keys.txt
python tools/review/build_cloud_batches.py dist/content.db review_work_de_es --lang de --natives en,tr,es --check es --size 300 --keys review_work_de_es/keys.txt
```

Check the options of `build_queue_batches.py` with `--help` first.

Expected counts. If they are far off, stop and ask.

| Folder | Senses / items | Batches |
|---|---|---|
| `review_work_es` | ~13,300 senses | ~89 batches of 150 |
| `review_work_es_queue` | ~151 items | 2 batches |
| `review_work_en_es` | ~13,567 | ~46 batches |
| `review_work_tr_es` | ~12,269 | ~41 batches |
| `review_work_de_es` | ~11,595 | ~39 batches |

Total about 217 batches. Tell the user the total before you start, and progress in % after each batch.

## 3. Review

Order:
1. `review_work_es`
2. queue
3. `review_work_en_es`, `review_work_tr_es`, `review_work_de_es`

A batch whose result files exist is done (resumable).

**Senses** (`review_work_es`, RULES = `tools/review/RULES_es.md`):
- Reviewer per `AGENT_REVIEW.md`. Read the whole batch, every entry, with its siblings.
- Allowed fields:
  - `definition`, `example` (+ `form_used`);
  - `translation` (English), `translation_tr`, `translation_de` (each with the complete `alternatives` list);
  - `cefr`, `gender`, `game_eligible`, `drop_sense`.
- Report only real problems.
- Then a **separate skeptical verifier pass** per `AGENT_VERIFY.md`: a fresh context or sub-agent if you can; otherwise re-read the whole batch. Only if there are proposals.

**Queue** (`review_work_es_queue`, RULES = `RULES_es.md`): per `AGENT_QUEUE.md`, every item decided.
- The file says "German nouns" for GENDER items; for Spanish use m or f.
- No verifier.

**Translations** (`review_work_<x>_es`, RULES = `tools/review/RULES_translation_es.md`):
- Only the Spanish line marked `<- CHECK`. The only field is `translation_es`.
- Reviewer, then verifier, as in `CODEX_DE_TRANSLATIONS.md`.

After each batch, one short Turkish line, for example: `ES batch_012: 150 kontrol, 11 öneri, doğrulama 10 kabul / 1 red (toplam %9)`.

## 4. Collect, check, apply

1. Back up first. These copies may stay in `build/`; never git-add them.

   ```
   copy build\pipeline_es.db build\pipeline_es.backup_before_review_<date>.db
   copy build\pipeline_v2.db build\pipeline_v2.backup_before_es_trans_<date>.db
   copy build\pipeline_tr.db build\pipeline_tr.backup_before_es_trans_<date>.db
   copy build\pipeline_de.db build\pipeline_de.backup_before_es_trans_<date>.db
   ```

2. **Senses:**

   ```
   python tools/review/merge_agent_results.py review_work_es
   python tools/collect_review.py review_work_es/results.json review_work_es/entries.json reports/claude_fixes_es.jsonl review_work_es/fixes_bad.jsonl es en
   python -m wabeely --target es apply-fixes reports/claude_fixes_es.jsonl
   ```

3. **Queue:**

   ```
   python tools/review/apply_queue_decisions.py review_work_es_queue reports/claude_fixes_es_queue.jsonl review_work_es_queue/queue_es.csv
   python -m wabeely --target es apply-fixes reports/claude_fixes_es_queue.jsonl
   python -m wabeely --target es review --import review_work_es_queue/queue_es.csv
   ```

   apply-fixes first, then `review --import`.
4. **Translations** (target, first native):
   - `en tr` → `reports/claude_fixes_en_trans_es.jsonl`, `--target en apply-fixes`
   - `tr en` → `reports/claude_fixes_tr_trans_es.jsonl`, `--target tr apply-fixes`
   - `de en` → `reports/claude_fixes_de_trans_es.jsonl`, `--target de apply-fixes`

   Each with `merge_agent_results.py` and `collect_review.py` as above.
5. **`fixes_bad.jsonl`** (failed the deterministic checks; lessons in `docs/handoff_2026-10-21.md` section 5):
   - Rewrite what can be written in a valid form into `reports/claude_fixes_<...>_manual.jsonl` and apply it.
   - Skip values that need `?`, `/`, `…` or a comma.
   - Spanish verb definitions must start with an infinitive.
   - Report what was skipped.
6. **Rebuild:**

   ```
   python -m wabeely export
   python -m wabeely puzzles --force --lang es
   python -m unittest discover -s tests
   ```

   - The ES puzzles are regenerated from the reviewed data. They are unpublished, so their IDs may change. Do not touch the other languages' puzzle files.
   - Export must show `integrity=ok`, `foreign_key_check=0` and "atlanan 0" for every language. Stop and ask if not.
   - Compare the new `dist/content.db` with a copy made before step 4: rows of EN/TR/DE words may change only in `native_lang='es'` translations and hints.

## 5. Record and commit (no push)

- `docs/decisions.md`: decision 79 in the style of 77.
  - Counts per folder (reviewed, proposed, accepted / amended / rejected, applied, skipped), the queue result, typical errors, new puzzle counts per level.
  - Update the counter in `CLAUDE.md`, and the ES line in its status section.
- `docs/progress_multilang.md`: entry "devam 22".
- Commit with a Turkish message:
  - `reports/claude_fixes_*es*.jsonl`;
  - `data/puzzles/es.json`, `data/id_registry.tsv`;
  - the docs.
- Do not touch or commit `tools/publish_to_app.py`, `tools/add_upcoming_langs.py`, `tools/add_dev_samples.py`, `review_inbox/`.
- Do not run `publish_to_app.py`.

## 6. Final report (Turkish, short)

- Counts per folder.
- Queue result.
- 5–10 typical real errors.
- Anything skipped or unfinished.
- Reminder: `python tools/publish_to_app.py`. The next planned step is adding FR (decision 78).
