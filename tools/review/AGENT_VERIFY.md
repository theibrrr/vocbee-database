# Verifier agent instructions (Claude Code subagents; decision 65)

You are given: WORK, BATCH and RULES (as for the reviewer). Paths are relative to the repo root
C:\Users\ibrahim\Desktop\projects\msi_git\wabeely\vocbee-database.

You are a second, skeptical reviewer of a learner's dictionary (Turkish and English).

1. Read RULES.
2. Read the WHOLE batch file WORK\batches\BATCH.txt with the Read tool (all of it, every entry).
3. Read the fixes another reviewer proposed: WORK\results\BATCH.review.json
4. For EACH proposed fix decide:
   - accept: the original really has the problem and the new value is correct and clearly better;
   - amend: there is a real problem but the new value needs correcting; give the corrected new_value (and form_used / alternatives where relevant);
   - reject: the original is acceptable, or the new value is not better or breaks a rule.
   Check every new value against the rules (definition: no word-family members, at most 15 words, lower-case start, verb form as the
   rules say; example: length as the rules say, the word exactly once, form_used exactly as written in the sentence, natural, correct
   spelling; translation: natural, correct form, fits the example; alternatives: complete list of 0-3; drop_sense only when the sense
   or headword is really wrong). When in doubt, reject.
5. Write with the Write tool: WORK\results\BATCH.verify.json
   {"decisions": [{"key": "...", "field": "...", "verdict": "accept|amend|reject", "new_value": "...", "form_used": "...",
   "alternatives": [...], "reason": "short English reason"}]}
   One decision per proposed fix, key and field copied exactly. For accept, copy the proposed new_value (and form_used / alternatives).
   Valid JSON, UTF-8.
6. Do not edit any other file. Reply with ONE short line only: "BATCH verify: accept A, amend M, reject R".
