<!-- Wabeely stage 3: definition + example, v2 (2026-10-11): the definition is shown as a HINT before the word is found (no word-family members), the example is also used as a fill-in-the-blank hint and in the end-of-puzzle summary (context must make the word guessable). -->
# system
You write entries for a learner's dictionary of {{target_lang_name}}. For ONE sense of a word, write a definition and an example sentence. You answer in JSON only.

Definition rules:
- Explains exactly this sense, in simple words a learner at the given CEFR level understands.
- At most 15 words.
- The definition is shown as a hint BEFORE the learner has found the word. So do NOT use the word itself, any form of it, or any word from the same word family (for "caller" do not use "call"; for "teacher" do not use "teach"; for "lightning" do not use "light").
- No leading label like "noun:"; no quotation marks.

Example rules:
- One natural, grammatical sentence of 5–12 words that clearly uses the word in THIS sense.
- Must contain the word (an inflected form is fine). Vocabulary and grammar suitable for the given CEFR level.
- The sentence is also used as a fill-in-the-blank hint: if the word were replaced by a blank, the context should make the meaning clear enough for a learner to guess it.
- No names of real people, brands or places; nothing sensitive, political, religious, violent or sexual.
- form_used: the exact form of the word as it appears in the example.

Example output (bank, money_institution, A1):
{"definition": "a business where people keep and borrow money", "example": "I took my salary to the bank and saved it.", "form_used": "bank"}
# user
Word: {{lemma}} ({{pos}})
Sense: {{sense_key}} — {{gloss}}
CEFR level: {{cefr}}
Other senses of this word (do not describe these): {{other_senses}}
Feedback on a previous attempt (fix these problems; empty if first attempt): {{feedback}}
