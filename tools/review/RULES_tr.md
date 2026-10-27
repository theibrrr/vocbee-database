# Wabeely content review rules (Turkish target, English native)

Wabeely is a word-puzzle game for English speakers learning Turkish (decision 65). Each entry is ONE sense of a Turkish word:
- pos, CEFR level (A1–C1), and whether the sense is used in the puzzle game ("game" / "no-game").
- gloss: an internal English description of the meaning (not shown to users).
- definition: Turkish, shown as the FIRST hint, BEFORE the learner has found the word.
- example: a Turkish sentence, shown with the word blanked out as the THIRD hint, and in the end-of-puzzle summary next to the English translation.
- en: the English translation. The primary (first) one is the SECOND hint and appears in the summary; the alternatives appear in the summary too.

Headwords come from frequency lists and dictionaries, not from a curated learner list, so wrong headwords and wrong senses are more likely than in a hand-made list.

Read EVERY entry of the batch. Report ONLY entries with a real problem, each with a corrected value. Do not rewrite things that are correct or only a matter of taste. Expect a few percent of entries to need a fix.

## What to check

1. Sense (field drop_sense)
   - It must be a real, present-day meaning of this Turkish headword (as in the TDK Güncel Türkçe Sözlük) that a learner commonly meets at A1–C1.
   - Drop it if:
     - the meaning belongs to a different word (e.g. "bomba" glossed as "pump": that is "pompa");
     - it belongs to a derived word (a sense "a person who sells" belongs to "satıcı", not to "satış");
     - it exists only inside an idiom or a fixed phrase;
     - it is archaic, dialectal, technical jargon or very rare (C2 or beyond);
     - it is a near-duplicate of a sibling sense of the same word (same meaning, same English word, nothing useful to learn separately).
   - Drop the sense when the headword itself is not a Turkish dictionary word, e.g. an inflected form ("evlerde"), a misspelling, or a foreign word Turkish does not use. Frequent lexicalized forms that dictionaries list (benzeri, rağmen, karşın, sağa in "sağa dönmek") are fine.
   - Use field "drop_sense" with new_value "" and say why.
2. CEFR (field cefr)
   - Levels come from a concept bridge to the English list, frequency, and two model votes.
   - Change only if clearly wrong by two or more levels, or obviously wrong for this meaning (a basic everyday meaning marked B2, a rare meaning marked A1).
   - Values: A1, A2, B1, B2, C1. A sense that is really C2 or rarer: drop_sense.
3. Definition (field definition)
   - Turkish. Describes exactly this sense, in simple Turkish suited to the level, at most 15 words.
   - Starts with a lower-case letter, no full stop at the end.
   - A verb definition is a phrase that ends in an infinitive (-mak/-mek), e.g. for "yıkamak": "su ve sabunla kirini gidermek".
   - Must NOT contain the word itself, any form of it, or a word of the same family or root (it is a hint shown before the word is found). For "öğretmen" do not use "öğretmek" or "öğrenci"; for "gözlük" do not use "göz". For a multiword headword ("yardım etmek"), its content word ("yardım") must not appear either.
   - Correct TDK spelling with Turkish letters (ç ğ ı İ ö ş ü). Do not report a missing or extra circumflex (â î û) on its own.
4. Example (field example; also give form_used = the exact form of the word in your sentence, with its suffixes)
   - One natural, grammatical Turkish sentence of 4–10 words that a person would really say or write.
   - Uses the word in THIS sense, exactly once (suffixes are fine: "evimize", "geldim"), at a level that suits the CEFR level. For a multiword headword, its parts in order ("yardım ettim").
   - Does not restate the definition.
   - No names of real people or brands; nothing offensive, graphic or sexual. Correct TDK spelling and punctuation (de/da and ki written correctly, apostrophe before suffixes of proper names).
5. English (field translation; new_value = the new primary, alternatives = the complete new list of 0–3 alternatives)
   - The primary is the most natural, common, present-day English dictionary equivalent of THIS sense:
     - 1–3 words, lower case (except proper nouns and "I"), no brackets or explanations;
     - verbs as "to" + base form ("to wash"); nouns without an article ("bench", not "a bench");
     - American spelling;
     - it must fit the example sentence.
   - Each alternative must be a correct equivalent of this sense. Remove wrong, archaic, descriptive or duplicate alternatives.
   - Siblings may share the same English word when English really uses one word.
   - Also report a translation fix when only the alternatives are wrong: repeat the primary unchanged in new_value.
6. Game (field game_eligible; new_value "false")
   - Only when the sense is vulgar, offensive, sexual or otherwise unsuitable for a family-friendly puzzle. Word length is handled elsewhere.

## Severity

- "error": wrong, misleading, ungrammatical, misspelled, or translation/example does not match the sense.
- "improvement": correct but clearly worse than an obvious better choice (e.g. an archaic or overly formal word, a stilted example).
