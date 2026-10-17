# Attributions

The data sources used to build `content.db`. The `export` step also writes this list into the `attributions` table.

| Source | Used for | License | Status |
|---|---|---|---|
| [CEFR-J Vocabulary Profile 1.5](https://github.com/openlanguageprofiles/olp-en-cefrj) — Tono Laboratory, Tokyo University of Foreign Studies | A1–B2 lemma, POS, source CEFR | Free for research and commercial use, provided the source is cited | In use |
| [Openjam](https://github.com/amirj4m/openjam) | C1 candidates | Labeled MIT, but its CEFR levels are derived from wordfreq frequency data, which is CC BY-SA 4.0 | **In use for testing** — to be re-evaluated before release |

Required citation:

> The CEFR-J Wordlist Version 1.5. Compiled by Yukio Tono, Tokyo University of Foreign Studies. Retrieved from http://www.cefr-j.org/download.html on 1/20/2020.

Not used on purpose: *Octanove Vocabulary Profile C1/C2* (CC BY-SA 4.0, share-alike risk). It is in the same repository as CEFR-J.

Definitions, example sentences and translations are written from scratch. No dictionary text is used.

## Çok dilli genişleme için planlanan kaynaklar (2026-10-15, güncelleme 2026-10-17)

Ayrıntı: `docs/findings/multilang_sources_2026-10-15.md`, `docs/findings/commercial_wordlists_2026-10-17.md` (Openjam C1'in yerine ticari kaynaklar; karar 60). Henüz content.db'ye girmedi; kullanılınca `export` attributions tablosuna eklenmeli.

| Source | Used for | License | Shipped in content.db? |
|---|---|---|---|
| [Tatoeba](https://tatoeba.org) sentences (deu, spa, fra, tur, eng) | Word frequency for new target languages | CC BY 2.0 FR (part CC0) | No (only as a selection signal); attribution in credits |
| [Mozilla Common Voice](https://github.com/common-voice/common-voice) sentence text (de, es, fr, tr, en) | Word frequency (selection signal) | CC0 1.0 | No; credit optional |
| [Google Books Ngram Viewer](https://books.google.com/ngrams) 1-grams, version 20200217 (eng, ger, spa, fre) | Word frequency (selection signal) | CC BY 3.0 Unported | No; **attribution in credits required** |
| [Wikidata Lexemes](https://www.wikidata.org/wiki/Wikidata:Lexicographical_data) | Lemma validation, POS, noun gender (de/es/fr), inflected forms | CC0 1.0 | Gender may be shipped (`senses.grammar`); no attribution required |
| [Zemberek](https://github.com/ahmetaa/zemberek-nlp) Turkish lexicon (via zeyrek) | Turkish lemma validation, proper-noun filter | Apache 2.0 | No (build-time) |
| [UniMorph](https://unimorph.github.io) deu / spa / fra / tur | Inflection tables for cloze and word-family checks | CC BY-SA 3.0 | No (build-time checks only) |
| Wiktionary via [wiktextract / kaikki.org](https://kaikki.org) | Gender and inflection checks | CC BY-SA 3.0/4.0, GFDL | No (build-time checks only) |
| [simplemma](https://github.com/adbar/simplemma) | Lemmatization of frequency counts | MIT (data: ODbL, CC BY 4.0, …) | No (tool) |
| [zeyrek](https://github.com/obulat/zeyrek) (Zemberek port) | Turkish morphological analysis | MIT (Zemberek: Apache 2.0) | No (tool) |
