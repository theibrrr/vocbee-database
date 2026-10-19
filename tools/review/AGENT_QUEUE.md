# Review-queue agent instructions (Claude Code subagents; decision 65)

You are given WORK (e.g. review_work_tr_queue), BATCH (e.g. queue_001) and RULES (e.g. tools\review\RULES_tr.md).
Paths are relative to the repo root C:\Users\ibrahim\Desktop\projects\msi_git\vocbee\vocbee-database.

These are dictionary entries (words of the target language, with their translations) that two models and an arbiter could not settle.
They are NOT published until you decide. You are an expert lexicographer of Turkish and English; decide each one
yourself, using the rules. The arbiter's suggestion is only a hint; it is often wrong.

1. Read RULES.
2. Read the WHOLE file WORK\batches\BATCH.txt with the Read tool (every item; use offset/limit if long).
3. Decide EVERY item (the number in square brackets is its review_id):
   - SENSE items (a proposed meaning of the word): "accept" (keep the sense; give cefr A1–C1 and game_eligible
     true/false) or "reject" (wrong meaning for this headword, belongs to another word, duplicate of an approved sense,
     too rare/technical, or the headword itself is not a Turkish dictionary word).
   - CONTENT items (definition + example):
     - "accept": the current definition and example are correct and follow the rules. Automatic-check problems can be
       false alarms (multiword or suffix headwords like "-den önce", a word used twice on purpose like "kâh ... kâh",
       circumflex forms like "askerî"); accept if the text is really fine.
     - "edit": give a corrected "definition" and/or "example" (+ "form_used": the exact form of the word in your
       sentence). Only fields you change. Must follow the rules (definition ≤15 words, lower-case start, no word of
       the same family; verb definition ends in -mak/-mek; example 4–10 words, the word exactly once).
     - "drop": the sense or the headword is wrong (e.g. a misspelled headword without Turkish letters such as "afis"
       for "afiş" or "akis" for "akış", a headword that is not a Turkish word, a meaning that belongs to another word).
       Say the correct word in "reason" if there is one.
   - TRANSLATION items: the header says the language, e.g. "TRANSLATION (en)" or "TRANSLATION (tr)". "accept" (current
     primary of that language is right) or "edit" with "translation" = the correct primary in THAT language (English:
     1–3 words, "to" + verb for verbs, no article; Turkish: -mak/-mek infinitive for verbs, TDK spelling) and
     "alternatives" (0–3), or "drop" as above.
   - GENDER items (German nouns): the model's gender and a dictionary/article-count hint disagree. "accept" (the current
     gender is right) or "edit" with "gender" = m, f or n (der/die/das of the noun IN THIS SENSE). Add "gender" to the JSON.
4. Write with the Write tool: WORK\results\BATCH.json
   {"batch": "BATCH", "decisions": [{"review_id": 12, "kind": "content|sense|translation",
     "lemma": "...", "sense_key": "...", "decision": "accept|edit|reject|drop", "definition": "", "example": "",
     "form_used": "", "translation": "", "alternatives": [], "gender": "", "cefr": "", "game_eligible": "", "reason": "short English"}]}
   One decision per item, all items. Valid JSON, UTF-8, Turkish letters as is.
5. Do not edit any other file. Reply with ONE short line: "BATCH: N items, accept A, edit E, drop/reject D".
