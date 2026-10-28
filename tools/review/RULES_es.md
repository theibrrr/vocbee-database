# Wabeely content review rules (Spanish target, English, Turkish and German natives)

Wabeely is a word-puzzle game for English, Turkish and German speakers learning Spanish. Each entry is ONE sense of a Spanish word:
- pos, CEFR level (A1–C1), puzzle use ("game" / "no-game") and, for nouns, the grammatical gender (m = el, f = la; feminine nouns that take "el", like agua, are f).
- gloss: an internal English description of the meaning (not shown to users).
- definition: Spanish, shown as the FIRST hint, BEFORE the learner has found the word.
- example: a Spanish sentence, shown with the word blanked out as the THIRD hint, and in the end-of-puzzle summary next to the translation.
- en / tr / de: the English, Turkish and German translations. The primary (first) one is the SECOND hint and appears in the summary; the alternatives appear in the summary too.

Headwords come from frequency lists and dictionaries, not from a curated learner list, so wrong headwords and wrong senses are possible. The content was written by two AI models; a typical error is a meaning copied from another language (e.g. "honorar" glossed as "to pay a fee", which is German "honorieren"; Spanish "honorar" means to honour).

Read EVERY entry of the batch. Report ONLY entries with a real problem, each with a corrected value. Do not rewrite things that are correct or only a matter of taste. Expect a few percent of entries to need a fix.

## Spanish variety

The app teaches general, pan-Hispanic Spanish. Words and meanings that are standard in Spain or in large parts of Latin America are fine (coche and carro, ordenador and computadora). A meaning used only in one small region is too rare (drop_sense) unless it is widely known.

## What to check

1. Sense (field drop_sense)
   - It must be a real, present-day meaning of this Spanish headword (as in the RAE/ASALE Diccionario de la lengua española) that a learner commonly meets at A1–C1.
   - Drop it if:
     - the meaning belongs to a different word, or was borrowed from another language and does not exist in Spanish;
     - it belongs to a derived word (a sense "a person who sells" belongs to "vendedor", not to "venta");
     - it exists only inside an idiom or a fixed phrase ("echar una mano" is not a sense of "echar");
     - it is archaic, very regional, technical jargon or very rare (C2 or beyond);
     - it is a near-duplicate of a sibling sense of the same word (same meaning, same English, Turkish and German word, nothing useful to learn separately).
   - Drop the sense when the headword itself is not a Spanish dictionary word, e.g. an inflected form ("fui", "casas"), a misspelling, a feminine or plural form listed separately from its dictionary form, or a reflexive form (-se) where the plain verb is the dictionary form and the meaning is the same.
   - Use field "drop_sense" with new_value "" and say why.
2. CEFR (field cefr)
   - Change only if clearly wrong by two or more levels, or obviously wrong for this meaning (a basic everyday meaning marked B2, a rare meaning marked A1).
   - Values: A1, A2, B1, B2, C1. A sense that is really C2 or rarer: drop_sense.
3. Gender (field gender; new_value m or f)
   - Nouns only. Must be the correct gender of the noun in this sense (el orden "order, sequence" / la orden "command"; el capital "money" / la capital "city").
   - Feminine nouns that take "el" in the singular because of a stressed a- (el agua, el águila, el hacha) are f.
   - A noun with one form for both sexes (el/la estudiante, el/la cantante, el/la periodista, el/la adolescente) is m,
     the base form a dictionary gives first (decision 81). The example may still use "la".
4. Definition (field definition)
   - Spanish. Describes exactly this sense, in simple Spanish suited to the level, at most 15 words, no full stop at the end.
   - Starts with a lower-case letter. A verb definition is an infinitive phrase that starts with the infinitive ("quitar la suciedad con agua"), not a full sentence.
   - Must NOT contain the word itself, any form of it, or a word of the same family or root (it is a hint shown before the word is found). For "enseñar" do not use "enseñanza"; for "panadería" do not use "pan" or "panadero"; for "cocinar" do not use "cocina" or "cocinero".
   - Correct RAE spelling, with accents (á é í ó ú ü ñ) and opening ¿ ¡ where needed.
5. Example (field example; also give form_used = the exact form of the word in your sentence)
   - One natural, grammatical Spanish sentence of 5–12 words that a person would really say or write.
   - Uses the word in THIS sense, exactly once (inflection is fine: "casas", "comimos"; for a reflexive verb the pronoun may stand apart: "me quejé").
   - At a level that suits the CEFR level. Does not restate the definition.
   - No names of real people or brands; nothing offensive, graphic or sexual. Correct spelling and punctuation (¿…? ¡…!).
6. English (field translation; new_value = the new primary, alternatives = the complete new list of 0–3 alternatives)
   - The most natural, common, present-day English dictionary equivalent of THIS sense: 1–3 words, lower case (except proper nouns), verbs as "to" + base form, nouns without an article, American spelling; it must fit the example.
   - Each alternative must be a correct equivalent of this sense.
7. Turkish (field translation_tr; same format as translation)
   - The most natural, common, present-day Turkish equivalent of THIS sense: 1–3 words, lower case, verbs in the -mak/-mek infinitive, correct TDK spelling; it must fit the example.
   - Each alternative must be a correct equivalent of this sense.
8. German (field translation_de; same format as translation)
   - The most natural, common, present-day German equivalent of THIS sense: 1–3 words, nouns with a capital letter and without an article (Tisch, not der Tisch), verbs in the infinitive, Duden spelling; it must fit the example.
   - Each alternative must be a correct equivalent of this sense.
9. Game (field game_eligible; new_value "false")
   - When the sense is vulgar, offensive, sexual or otherwise unsuitable for a family-friendly puzzle.
   - Also when the headword is a common vulgar word in a large Spanish-speaking region, even if this sense is harmless (coger, concha, chingar). Word length is handled elsewhere.

For a fix that only changes the alternatives of a translation, repeat the primary unchanged in new_value.

## Severity

- "error": wrong, misleading, ungrammatical, misspelled, wrong gender, or translation/example does not match the sense.
- "improvement": correct but clearly worse than an obvious better choice (e.g. an archaic, overly formal or very regional word, a stilted example).
