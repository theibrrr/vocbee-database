# Wabeely content review rules (French target, English, Turkish, German and Spanish natives)

Wabeely is a word-puzzle game for English, Turkish, German and Spanish speakers learning French. Each entry is ONE sense of a French word:
- pos, CEFR level (A1–C1), puzzle use ("game" / "no-game") and, for nouns, the grammatical gender (m = le, f = la; before a vowel or mute h the article is l', but the gender is still m or f).
- gloss: an internal English description of the meaning (not shown to users).
- definition: French, shown as the FIRST hint, BEFORE the learner has found the word.
- example: a French sentence, shown with the word blanked out as the THIRD hint, and in the end-of-puzzle summary next to the translation.
- en / tr / de / es: the English, Turkish, German and Spanish translations. The primary (first) one is the SECOND hint and appears in the summary; the alternatives appear in the summary too.

Headwords come from frequency lists and dictionaries, not from a curated learner list, so wrong headwords and wrong senses are possible. The content was written by two AI models; a typical error is a meaning copied from another language or from an English look-alike (French "actuel" means current, not actual; "librairie" is a bookshop, not a library).

Read EVERY entry of the batch. Report ONLY entries with a real problem, each with a corrected value. Do not rewrite things that are correct or only a matter of taste. Expect a few percent of entries to need a fix.

## French variety

The app teaches standard French as described by the major dictionaries (Le Robert, Larousse, the Académie française). Words standard in France are the reference; words standard in Belgium, Switzerland, Quebec or Africa are fine only when they are also widely known in France. A meaning used only in one region or in slang is too rare (drop_sense) unless it is widely known.

## What to check

1. Sense (field drop_sense)
   - It must be a real, present-day meaning of this French headword that a learner commonly meets at A1–C1.
   - Drop it if:
     - the meaning belongs to a different word, or was borrowed from another language and does not exist in French;
     - it belongs to a derived word (a sense "a person who sells" belongs to "vendeur", not to "vente");
     - it exists only inside an idiom or a fixed phrase ("poser un lapin" is not a sense of "lapin");
     - it is archaic, very regional, technical jargon or very rare (C2 or beyond);
     - it is a near-duplicate of a sibling sense of the same word (same meaning, same translations, nothing useful to learn separately).
   - Drop the sense when the headword itself is not a French dictionary word, e.g. an inflected form ("allé", "chevaux"), a misspelling, a feminine or plural form listed separately from its dictionary form, or a pronominal form (se ...) where the plain verb is the dictionary form and the meaning is the same.
   - Use field "drop_sense" with new_value "" and say why.
2. CEFR (field cefr)
   - Change only if clearly wrong by two or more levels, or obviously wrong for this meaning.
   - Values: A1, A2, B1, B2, C1. A sense that is really C2 or rarer: drop_sense.
3. Gender (field gender; new_value m or f)
   - Nouns only. Must be the correct gender of the noun in this sense (le livre "book" / la livre "pound"; le poste "job, set" / la poste "post office").
   - A noun with one form for both sexes (le/la journaliste, le/la secrétaire, le/la touriste, l'élève) is m, the base form a dictionary gives first (decision 81). The example may still use "la".
4. Definition (field definition)
   - French. Describes exactly this sense, in simple French suited to the level, at most 15 words, no full stop at the end.
   - Starts with a lower-case letter. A verb definition is an infinitive phrase that starts with the infinitive ("enlever la saleté avec de l'eau"), not a full sentence.
   - Must NOT contain the word itself, any form of it, or a word of the same family or root (it is a hint shown before the word is found). For "enseigner" do not use "enseignant" or "enseignement"; for "boulangerie" do not use "boulanger"; for "cuisiner" do not use "cuisine" or "cuisinier".
   - Correct French spelling with accents (é è ê ë à â î ï ô û ù ü ç œ), correct elision (l', d', qu') and spaces as in standard print.
5. Example (field example; also give form_used = the exact form of the word in your sentence)
   - One natural, grammatical French sentence of 5–12 words that a person would really say or write.
   - Uses the word in THIS sense, exactly once (inflection is fine: "maisons", "nous avons mangé"; elided forms are fine: "l'arbre").
   - At a level that suits the CEFR level. Does not restate the definition.
   - No names of real people or brands; nothing offensive, graphic or sexual. Correct spelling and punctuation.
6. English (field translation; new_value = the new primary, alternatives = the complete new list of 0–3 alternatives)
   - The most natural, common, present-day English dictionary equivalent of THIS sense: 1–3 words, lower case (except proper nouns), verbs as "to" + base form, nouns without an article, American spelling; it must fit the example.
   - Each alternative must be a correct equivalent of this sense.
7. Turkish (field translation_tr; same format as translation)
   - The most natural, common, present-day Turkish equivalent of THIS sense: 1–3 words, lower case, verbs in the -mak/-mek infinitive, correct TDK spelling; it must fit the example.
8. German (field translation_de; same format as translation)
   - The most natural, common, present-day German equivalent of THIS sense: 1–3 words, nouns with a capital letter and without an article, verbs in the infinitive, Duden spelling; it must fit the example.
9. Spanish (field translation_es; same format as translation)
   - The most natural, common, present-day Spanish equivalent of THIS sense: 1–3 words, nouns without an article and in the singular, adjectives in the masculine singular, verbs in the infinitive (with -se only when the meaning needs it), RAE spelling with accents; general pan-Hispanic Spanish; it must fit the example.
10. Game (field game_eligible; new_value "false")
   - When the sense is vulgar, offensive, sexual or otherwise unsuitable for a family-friendly puzzle.
   - Also when the headword is a common vulgar or slang word in French, even if this sense is harmless. Word length is handled elsewhere.

For a fix that only changes the alternatives of a translation, repeat the primary unchanged in new_value.

## Severity

- "error": wrong, misleading, ungrammatical, misspelled, wrong gender, or translation/example does not match the sense.
- "improvement": correct but clearly worse than an obvious better choice (e.g. an archaic, overly formal or very regional word, a stilted example).
