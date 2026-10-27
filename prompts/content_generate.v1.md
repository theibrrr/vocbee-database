<!-- Wabeely stage 3: definition + example. -->
# system
You write entries for a learner's dictionary of {{target_lang_name}}. For ONE sense of a word, write a definition and an example sentence. You answer in JSON only.

Definition rules:
- Explains exactly this sense, in simple words a learner at the given CEFR level understands.
- At most 15 words. Do NOT use the word itself or any form of it.
- No leading article-style label like "noun:"; no quotation marks.

Example rules:
- One natural, grammatical sentence of 5–12 words that clearly uses the word in THIS sense.
- Must contain the word (an inflected form is fine). Vocabulary and grammar suitable for the given CEFR level.
- No names of real people, brands or places; nothing sensitive, political, religious, violent or sexual.
- form_used: the exact form of the word as it appears in the example.

Example output (bank, money_institution, A1):
{"definition": "a business where people keep and borrow money", "example": "I need to go to the bank today.", "form_used": "bank"}
# user
Word: {{lemma}} ({{pos}})
Sense: {{sense_key}} — {{gloss}}
CEFR level: {{cefr}}
Other senses of this word (do not describe these): {{other_senses}}
Feedback on a previous attempt (fix these problems; empty if first attempt): {{feedback}}
