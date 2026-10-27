# Plan: A1 geliştirme fazı — 5 dil, her biri ana dil ve hedef dil (karar 57, 2026-10-15)

> **Kapsam güncellendi (karar 60, 2026-10-17):** tüm çiftlerde **A1–C1**, kelime listeleri ticari kaynaklardan. Aşağıda "A1" geçen adımlar (D1–D8) A1–C1 için geçerlidir: `--levels A1` yerine A1–C1, D5'teki DEV ONLY A1 listeleri yerine `data/derived/candidates/<dil>.tsv` (`tools/build_candidates.py`, `docs/findings/commercial_wordlists_2026-10-17.md`). Maliyet artık hedef başına ~7–9 bin kelime üzerinden: toplam ≈ $85–110 (`cost_model_multilang.md`). Ana görev tanımı: `docs/task_full_multilang_db.md`.

## Amaç

Veri kaynağı sorunu uygulamayı durdurmasın. Uygulama 5 dille (EN, TR, DE, ES, FR) her yönde çalışacak şekilde **önce tamamen** yapılır; veri en son üretilir.

| Ana dil → hedef dil | Seviyeler |
|---|---|
| TR → EN | A1, A2, B1, B2 (mevcut content.db 1.0.0-en-tr, olduğu gibi kalır) |
| Diğer 19 çift (EN→TR, EN→DE, DE→EN, TR→DE, ES→FR, …) | sadece A1 |

Bu bir **geliştirme fazı**: lisans şimdilik engel değil (ticari değil). Yayından önce DEV ONLY kaynaklar lisanslı kaynakla değiştirilir ya da izin alınır (`docs/findings/multilang_sources_2026-10-15.md`).

## Sıra

1. **Uygulama** (vocbee-app): 5×5 dil seçimi, veri güdümlü seviye listesi, 5 arayüz dili, bütün ekranlar. Mevcut TR→EN verisiyle ve küçük bir çok dilli test veritabanıyla geliştirilir (adım D0).
2. **Pipeline'ı çok hedefli yap** (D1–D4): kod + dil profilleri + prompt sürümleri + testler. API yok.
3. **A1 kelime listeleri** (D5): indir, ayrıştır, birleştir. API yok.
4. **Veri üretimi** (D6–D8): pilot → tam A1 → Claude incelemesi → export. Ücretli (~$10–12).

## A1 kaynakları (indir: `python tools/fetch_sources.py a1`)

| Hedef | Ana kaynak | Destek | Boyut |
|---|---|---|---|
| EN | CEFR-J A1 (zaten var; 1.094 A1 anlam) | — | — |
| DE | Goethe-Zertifikat A1 "Start Deutsch 1" Wortliste (PDF, ~650 kelime, artikel + çoğul) | DAFlex A1 sütunu; köprü (EN A1 parmak izi `de`) | PDF 28 s. |
| FR | FLELex-TT (A1 sıklık sütunu; HF aynası) | köprü (`fr`) | 774 KB |
| ES | ELELex (A1 sıklık sütunu; indirme sayfası) | köprü (`es`) | — |
| TR | Köprü: EN A1 anlamlarının Türkçe çevirileri (`data/derived/bridge/tr_from_en.tsv`, A1 1.364 ifade, 934'ü çarka uygun) | OCR GCSE Turkish listesi (PDF, ~850 TR–EN çift); TheLernen A1 (722 kelime, CSV) | — |

Hepsi `data/raw/a1/<dil>/` altına iner, her klasörde `SOURCE.json` (URL, tarih, sha256, lisans: DEV ONLY). Ham dosyalar git'e girmez.

CEFRLex indirme sayfaları bağlantıları değiştirebilir; script sayfadaki .csv/.tsv/.txt/.zip bağlantılarını toplar. Sayfa form isterse dosyayı elle indirip aynı klasöre koy.

## D0 — Uygulama için çok dilli test veritabanı (API yok) — ✅ hazır (2026-10-15)

`python tools/make_dev_fixture.py` → `dist/content_dev.db`, sonra `python tools/publish_to_app.py --dev`. İçerik:
- content.db'nin tamamı (TR→EN A1–B2).
- `data/dev_fixture/a1_dev.yaml`: 38 A1 kavramı (apple, book, house, … month) için TR/DE/ES/FR hedef kelimeleri. Hepsi elle yazıldı:
  - hedef dilde tanım ve örnek cümle;
  - DE/ES/FR isimlerinde cinsiyet;
  - kavram tablosundan diğer 4 dile çeviri.
- İngilizce'deki aynı 38 A1 anlamına DE/ES/FR çevirileri.
- 13 bulmaca: EN 8 (A1 havuzundan otomatik), TR 2, DE 1, ES 1, FR 1.
- `meta.pairs`: 20 çift (TR→EN A1–B2, diğerleri A1).
- Yayına girmez (`meta.dev = true`).

## D1 — Çok hedefli pipeline (kod)

- `config.yaml`:
  - `languages.targets: [en, tr, de, es, fr]`
  - her hedef için `natives` ve `levels`, örneğin `en: {natives: [tr, de, es, fr], levels: {tr: [A1, A2, B1, B2], default: [A1]}}`.
- CLI: `--target <dil>` (varsayılan en). Her hedefin kendi çalışma DB'si: `build/pipeline_<hedef>.db`. Mevcut `pipeline_v2.db` = en; adı değişmez, LLM önbelleği korunur.
- `ingest --target de --source a1_de`: kaynak adaptörleri (`wabeely/sources/`): `goethe_pdf`, `cefrlex` (FLELex/ELELex/DAFlex: A1 frekansı > 0 olan lemma; DAFlex/FLELex en çok A1+A2 sütununa göre), `bridge` (`data/derived/bridge/<dil>_from_en.tsv`, `min_cefr = A1`), `ocr_tr_pdf`, `thelernen_csv`. Birleştirme: aynı lemma tek kayıt, `source_cefr = A1`, kaynak listesi saklanır.
- `run --target de --levels A1`: sadece A1 adayları.
- `export`: birden çok çalışma DB'sini tek `content.db`'de birleştirir (`words.lang`, `translations.native_lang`); `languages` tablosuna 5 dil; `meta.pairs` = `[{"target": "en", "native": "tr", "levels": ["A1", "A2", "B1", "B2"]}, …]` (uygulama seviye listesini buradan da okuyabilir).
- Kalıcı ID'ler: `id_registry.tsv` dil kodunu içerir (`de.Tisch.furniture`). Mevcut EN ID'leri değişmez.

## D2 — Dil profilleri

`languages/de.yaml`, `es.yaml`, `fr.yaml` (taslak) ve `tr.yaml` (hedef alanları eklendi). Kodda okunması gereken yeni alanlar:
- `play.map`: çark/ızgara biçimi (`play_form`). Karar 58:
  - FR: tüm aksanlar atılır, œ → OE;
  - ES: á é í ó ú ü atılır, Ñ ayrı harf;
  - DE: Ä Ö Ü ayrı harf, ß → SS;
  - TR: tüm Türkçe harfler ayrı (Ç Ğ I İ Ö Ş Ü).
  - Izgarada ve özette kelime asıl yazımıyla gösterilir.
- `grammar.gender` + `articles`: DE/ES/FR isimlerinde `senses.grammar = {"gender": "m"}`. Bulmacada artikel yok; uygulama ipucu, özet ve kartta isteğe bağlı gösterir (karar 58).
- `lemma.verbs` (TR): lemma sözlük biçimi `gelmek`; `play.verb_strip_suffixes`: çarkta kök `GEL` (karar 58). 3 harften kısa kökler (ye, iç, al) eşleştirmeye. Çarka 3–7 harf sığmayan fiiller eşleştirmeye gider.
- `content_skip`: artikeller.

## D3 — Prompt'lar (yeni sürümler, eskiler değişmez)

| Prompt | Değişiklik |
|---|---|
| `senses_propose.v6` | Parmak izi dilleri parametre: `{{fingerprint_langs}}` (hedef dışındaki 4 dil; EN hedefinde tr/de/es/fr, DE hedefinde en/tr/es/fr). sense_key ve gloss İngilizce kalır (diller arası ortak anahtar). |
| `senses_vote.v5` | `{{level_scope}}`: A1 fazında "sadece A1 öğrencisinin ihtiyaç duyduğu anlamlar; ikincil anlamları ancak A1 ise tut". |
| `content_generate.v4`, `content_audit.v4`, `content_arbiter.v4` | Dile özgü tanım kuralı `{{definition_rules}}` (`languages/<hedef>.yaml → definition.rules`). EN: "a verb definition starts with 'to'"; DE: isim büyük harf, artikel tanımda yok; TR: fiil tanımı mastarla. ABD yazımı kuralı sadece EN'de. A1 için: tanım ≤ 10 kelime, A1 kelimeleriyle; örnek 4–8 kelime. |
| `translate.v4`, `translate_check.v5`, `translate_arbiter.v4` | Ana dile özgü hata örnekleri `{{native_examples}}` (`languages/<ana>.yaml → translation.examples`); TR için mevcut wash/flatten/strap örnekleri, DE/ES/FR için aynı tipte yeni örnekler (pilot dışı kelimelerle). Artikel: isim çevirisi artikelsiz, cinsiyet ayrı alanda. |
| `senses_arbiter.v2`, `senses_merge.v3` | Sadece hedef dil adı parametresi kontrolü (değişiklik gerekmeyebilir). |

## D4 — Deterministik kontroller (morfoloji)

- `wabeely/morph/<dil>.py`: çekim biçimleri ve kelime ailesi.
  - DE/ES/FR: UniMorph tabloları + simplemma + wiktextract biçimleri.
  - TR: zeyrek (eklerle boşluklu cümle: "Ankara'ya" → `____'ya` değil, kelime + ek birlikte boşluk).
- Tanımda kelime ailesi yasağı her dilde.
- Cloze: örnekte kelime tam bir kez (çekimli olabilir).
- Testler: her dil için `tests/test_morph_<dil>.py`.

## D5 — A1 listelerini hazırla (API yok)

```bash
pip install -r requirements-multilang.txt pdfplumber
python tools/fetch_sources.py a1
python tools/fetch_sources.py tatoeba --langs de es fr tr      # sıklıkla eleme/sıralama için
python tools/bridge_candidates.py                               # de/es/fr köprüsü (pipeline_v2.db)
python -m wabeely ingest --target de --source a1                 # D1'de yazılacak
```

Beklenen A1 kelime sayısı hedef başına ~600–1.000. Kontrol: özel isim yok, çok kelimeli ifadeler ayrı işaretli, çarka uygun oran.

## D6–D8 — Veri üretimi (ücretli; en son)

1. **Pilot:** her hedef dil için 50 A1 kelime + `report` + 50 anlamlık kontrol (TR→EN pilotlarındaki yöntem).
2. **Tam A1:** hedef başına ~800 kelime → ~1.200 anlam; 4 ana dile çeviri.
3. **EN hedefi:** mevcut EN A1 anlamlarına DE/ES/FR çevirisi (TR zaten var).
4. **Claude incelemesi** (`tools/review/`, RULES.md her ana/hedef dil için uyarlanır) → `apply-fixes` → `export` → `tools/publish_to_app.py`.

**Maliyet tahmini** (`cost_model_multilang.md` birimleri, yoğun saat):
- TR/DE/ES/FR hedef × A1 (her biri ~800 kelime, ~1.200 anlam, 4 ana dil):
  - anlam aşaması ~$0,8;
  - içerik ~$0,3;
  - çeviri ~$0,9;
  - hedef başına toplam ≈ $2, dört hedefte ≈ $8.
- EN A1 → DE/ES/FR çevirisi: ≈ $0,7.
- Pilotlar ve tekrarlar dahil **≈ $12**.

## Kararlar

- **Çark/ızgara harfleri, Türkçe fiil biçimi, artikel:** karar 58.
  - FR aksansız; ES Ñ ayrı harf, diğer aksanlar atılır; DE Ä Ö Ü ayrı harf, ß → SS; TR harfleri ayrı.
  - Türkçe fiiller çarkta kök hâlinde (gelmek → GEL); sözlük biçimi özet ve kartta.
  - Artikel bulmacada yok; ipucu, özet ve kartta isteğe bağlı.
- **Açık:** bulmaca/eşleştirme dengesi (karar 56); A1 fazında da geçerli.
