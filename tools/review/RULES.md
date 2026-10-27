# Wabeely content review rules (English target, Turkish native)

Wabeely is a word-puzzle game for Turkish speakers learning English. Each entry is ONE sense of an English word:
- pos, CEFR level (A1–C1), and whether the sense is used in the puzzle game ("game" / "no-game").
- gloss: an internal description of the meaning (not shown to users).
- definition: shown as the FIRST hint, BEFORE the learner has found the word.
- example: shown with the word blanked out as the THIRD hint, and in the end-of-puzzle summary next to the Turkish translation.
- tr: the Turkish translation. The primary (first) one is the SECOND hint and appears in the summary; the alternatives appear in the summary too.

Read EVERY entry of the batch. Report ONLY entries with a real problem, each with a corrected value. Do not rewrite things that are correct or only a matter of taste. Expect a few percent of entries to need a fix.

## What to check

1. Sense (field drop_sense)
   - It must be a real meaning a learner commonly meets at A1–C1 (C2-only, archaic, technical-jargon or very rare meanings: drop).
   - Not a meaning that exists only inside a phrasal verb or idiom.
   - Not a near-duplicate of a sibling sense of the same word (same meaning, same Turkish word, nothing useful to learn separately).
   - If wrong, too niche or a duplicate, use field "drop_sense" with new_value "" and say why.
2. CEFR (field cefr)
   - Levels come from the CEFR-J list plus two model votes.
   - Change only if clearly wrong by two or more levels, or obviously wrong for this meaning (a basic everyday meaning marked B2, a rare meaning marked A1).
   - Values: A1, A2, B1, B2, C1. (Since decision 65, C1 is shown too; a sense that is really C2 or rarer: drop_sense.)
3. Definition (field definition)
   - Describes exactly this sense, in simple English suited to the level, at most 15 words.
   - Starts with a lower-case letter, no full stop at the end; a verb definition starts with "to".
   - Must NOT contain the word itself, any form of it, or a word of the same family or root (it is a hint shown before the word is found).
   - American spelling.
4. Example (field example; also give form_used = the exact form of the word in your sentence)
   - One natural, grammatical sentence of 5–12 words that a person would really say or write.
   - Uses the word in THIS sense, exactly once (inflection is fine), at a level that suits the CEFR level.
   - Does not restate the definition.
   - No names of real people or brands; nothing offensive, graphic or sexual; American spelling.
5. Turkish (field translation; new_value = the new primary, alternatives = the complete new list of 0–3 alternatives)
   - The primary is the most natural, common, present-day Turkish dictionary equivalent of THIS sense:
     - 1–3 words, lower case, verbs in the -mak/-mek infinitive, no brackets or explanations;
     - correct TDK spelling;
     - it must fit the example sentence.
   - Each alternative must be a correct equivalent of this sense. Remove wrong, archaic, pejorative, descriptive or duplicate alternatives.
   - Siblings may share the same Turkish word when Turkish really uses one word.
   - Also report a translation fix when only the alternatives are wrong: repeat the primary unchanged in new_value.
6. Game (field game_eligible; new_value "false")
   - Only when the sense is vulgar, offensive, sexual or otherwise unsuitable for a family-friendly puzzle. Word length is handled elsewhere.

## Severity

- "error": wrong, misleading, ungrammatical, misspelled, or translation/example does not match the sense.
- "improvement": correct but clearly worse than an obvious better choice (e.g. archaic or overly formal Turkish, a stilted example).
