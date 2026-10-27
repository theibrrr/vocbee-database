# Wabeely content review rules (German target, English and Turkish natives)

Wabeely is a word-puzzle game for English and Turkish speakers learning German. Each entry is ONE sense of a German word:
- pos, CEFR level (A1–C1), puzzle use ("game" / "no-game") and, for nouns, the grammatical gender (m = der, f = die, n = das).
- gloss: an internal English description of the meaning (not shown to users).
- definition: German, shown as the FIRST hint, BEFORE the learner has found the word.
- example: a German sentence, shown with the word blanked out as the THIRD hint, and in the end-of-puzzle summary next to the translation.
- en / tr: the English and the Turkish translation. The primary (first) one is the SECOND hint and appears in the summary; the alternatives appear in the summary too.

Headwords come from frequency lists and dictionaries, not from a curated learner list, so wrong headwords and wrong senses are possible.

Read EVERY entry of the batch. Report ONLY entries with a real problem, each with a corrected value. Do not rewrite things that are correct or only a matter of taste. Expect a few percent of entries to need a fix.

## What to check

1. Sense (field drop_sense)
   - It must be a real, present-day meaning of this German headword (as in Duden) that a learner commonly meets at A1–C1.
   - Drop it if:
     - the meaning belongs to a different word;
     - it belongs to a derived word (a sense "a person who sells" belongs to "Verkäufer", not to "Verkauf");
     - it exists only inside an idiom, a fixed phrase or with a separable-verb particle;
     - it is archaic, regional, technical jargon or very rare (C2 or beyond);
     - it is a near-duplicate of a sibling sense of the same word (same meaning, same English and Turkish word, nothing useful to learn separately).
   - Drop the sense when the headword itself is not a German dictionary word, e.g. an inflected form, a misspelling, a wrongly capitalized or wrongly separated form.
   - Use field "drop_sense" with new_value "" and say why.
2. CEFR (field cefr)
   - Change only if clearly wrong by two or more levels, or obviously wrong for this meaning (a basic everyday meaning marked B2, a rare meaning marked A1).
   - Values: A1, A2, B1, B2, C1. A sense that is really C2 or rarer: drop_sense.
3. Gender (field gender; new_value m, f or n)
   - Nouns only. Must be the correct gender of the noun in this sense (die Bank, das Schloss, der See / die See depend on the sense).
4. Definition (field definition)
   - German. Describes exactly this sense, in simple German suited to the level, at most 15 words, no full stop at the end.
   - Starts with a lower-case letter unless its first word is a noun. A verb definition is an infinitive phrase ("etwas mit Wasser sauber machen").
   - Must NOT contain the word itself, any form of it, or a word of the same family or root (it is a hint shown before the word is found). For "Lehrer" do not use "lehren" or "Lehre"; for "Klassenzimmer" not "Klasse" or "Zimmer"; for "fahren" not "Fahrt" or "Fahrer".
   - Correct standard spelling (Duden), capitalized nouns, ß/ss and umlauts correct.
5. Example (field example; also give form_used = the exact form of the word in your sentence)
   - One natural, grammatical German sentence of 5–12 words that a person would really say or write.
   - Uses the word in THIS sense, exactly once (inflection is fine), at a level that suits the CEFR level. A separable verb may be split as German requires; form_used is then the part that carries the stem.
   - Does not restate the definition.
   - No names of real people or brands; nothing offensive, graphic or sexual.
6. English (field translation; new_value = the new primary, alternatives = the complete new list of 0–3 alternatives)
   - The most natural, common, present-day English dictionary equivalent of THIS sense: 1–3 words, lower case (except proper nouns), verbs as "to" + base form, nouns without an article, American spelling; it must fit the example.
   - Each alternative must be a correct equivalent of this sense.
7. Turkish (field translation_tr; same format as translation)
   - The most natural, common, present-day Turkish equivalent of THIS sense: 1–3 words, lower case, verbs in the -mak/-mek infinitive, correct TDK spelling; it must fit the example.
   - Each alternative must be a correct equivalent of this sense.
8. Game (field game_eligible; new_value "false")
   - Only when the sense is vulgar, offensive, sexual or otherwise unsuitable for a family-friendly puzzle. Word length is handled elsewhere.

## Severity

- "error": wrong, misleading, ungrammatical, misspelled, wrong gender, or translation/example does not match the sense.
- "improvement": correct but clearly worse than an obvious better choice (e.g. an archaic or overly formal word, a stilted example).
