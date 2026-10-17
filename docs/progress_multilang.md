# İlerleme: 5 dilli son veritabanı (`docs/task_full_multilang_db.md`)

> Her oturumda güncellenir. Yeni oturum buradan devam eder. En üstte güncel durum, altta günlük.

## Güncel durum (2026-10-17)

- **Görev 1 (ticari kelime listeleri): tamam (2026-10-17).** Rapor: `docs/findings/commercial_wordlists_2026-10-17.md`; izin e-postaları: `docs/findings/permission_emails_2026-10-17.md` (kullanıcı gönderir).
- Çekirdek adaylar (Ngram + 2. tur düzeltmeler, son): TR 9.859, DE 9.133, ES 8.989, FR 8.712, EN C1 1.500 → `data/derived/candidates/<dil>.tsv`.
- Repo `git init` ile açıldı (kullanıcı isteği, 2026-10-17); ilk commit `a1d4f76`.
- **Görev 2 (çok hedefli üretim): kod kısmı sürüyor (~%25).** Adım listesi aşağıda. **Onaysız ücretli kısma geçilmez.** Ücretli hiçbir komut çalışmadı.
- Karar 60 (kapsam A1–C1 tüm çiftler, ticari kaynaklar) `decisions.md`'ye yazıldı; `plan_a1_multilang.md` başına kapsam notu eklendi.

## Ortam notları

- `.venv` bu oturumda oluşturuldu (Python 3.14): `pip install -r requirements-multilang.txt` (simplemma 2.0, zeyrek).
- Windows konsolu: Türkçe çıktılı script'lerde `PYTHONIOENCODING=utf-8` gerekli (yoksa cp1252 hatası).

## Görev 1 — adımlar

| # | Adım | Durum |
|---|---|---|
| 1 | Önceki araştırmayı oku, elenen kaynakları yeniden kontrol et | ✅ |
| 2 | Yeni kaynak ara, lisansı birincil kaynaktan doğrula | ✅ |
| 3 | `tools/fetch_sources.py`: `commonvoice`, `wikidata`, `ngram` grupları eklendi | ✅ |
| 4 | İndir: Tatoeba (5 dil, 71 MB), Common Voice CC0 cümleleri (5 dil, 410 MB), Wikidata Lexemes (654 MB) | ✅ |
| 5 | `tools/reduce_wikidata_lexemes.py` (yeni), `tools/reduce_zemberek_lexicon.py` (yeni, TR) | ✅ |
| 6 | `tools/bridge_candidates.py` (de/es/fr/tr köprüsü; pipeline_v2.db salt okunur) | ✅ |
| 7 | `tools/build_freq_tatoeba.py`: Common Voice desteği, TR kesme işareti eki, `cap` sütunu | ✅ |
| 8 | `tools/build_candidates.py` (yeni): köprü + sıklık + sözlük → `data/derived/candidates/<dil>.tsv` | ✅ |
| 9 | Google Books Ngram (CC BY 3.0, ~19 GB akış; `tools/build_freq_ngram.py`) | ✅ |
| 10 | Rapor `docs/findings/commercial_wordlists_2026-10-17.md` + izin e-postası taslakları | ✅ |
| 11 | Kullanıcı kararları 1–4 | ✅ |
| 12 | CEFRLex etkisi ölçüldü (DEV ONLY, sadece karşılaştırma): ±1 uyum ES %78, FR %75 | ✅ |
| 13 | Örnek incelemesi (30/dil×seviye) + 5 düzeltme (cinsiyet, çekim, biçim, gürültü, TR çok kelimeli) | ✅ |
| 14 | Görev 1 onayı (kullanıcı: "5 düzeltmeyi yap … sonra Görev 2'ye geç") | ✅ |

## Görev 2 — kod adımları (API'siz)

| # | Adım | Durum |
|---|---|---|
| G1 | `--target <dil>` (config `targets`), hedef başına DB (`build/pipeline_<dil>.db`; en = `pipeline_v2.db`), parmak izi dilleri hedefe göre (zorunlu: EN hedefinde tr, diğerlerinde en) | ✅ |
| G2 | `candidates` kaynak adaptörü; ingest: DE büyük harfli isimler, ek harfler, tire/kesme (`lemma_punct`), çok kelimeli (`allow_multiword`), POS "unknown"; `play_form` (karar 58) dil profilinde | ✅ |
| G3 | Yeni hedeflerin ingest'i: TR 9.859, DE 9.132, ES 8.993, FR 8.709 kelime (yeni DB'ler; `pipeline_v2.db`'ye dokunulmadı). EN: Openjam kapalı, `candidates_en_c1` eklendi (EN için ingest henüz çalıştırılmadı) | ✅ |
| G4 | Prompt sürümleri (karar 62): `senses_propose.v6`, `senses_vote.v5`, `content_*.v4` (+ cinsiyet), `translate.v4`/`translate_check.v5`/`translate_arbiter.v4`; metinler `languages/*.yaml → prompt/translation`; `vocbee/prompt_vars.py`; EN eski sürümlerde (önbellek korunur, testli) | ✅ |
| G5 | (plan aşağıda) Aşamalar: cinsiyetin aday listesi (Wikidata + artikel) ile karşılaştırılması, TR fiil kökü play_form'u anlam POS'una göre, `report` çok hedefli, pilot listeleri (prompt örnek kelimeleri hariç) | sıradaki |
| G6 | Morfoloji `vocbee/morph/{de,es,fr,tr}.py` (cloze, kelime ailesi) + örnek cümlede vurgu aralığı (yeni alan; uygulama sözleşmesiyle) | bekliyor |
| G7 | EN için eksik ana dil çevirisi modu (de/es/fr; `--redo` olmadan) | bekliyor |
| G8 | Export: birden çok DB → tek content.db, `meta.pairs`, dil önekli kalıcı ID'ler, attributions, `freq_rank` | bekliyor |
| G9 | Bulmacalar hedef dil başına (ID önekleri tr 2, de 3, es 4, fr 5), `languages/<dil>_game_blocklist.txt` | bekliyor |
| G10 | Testler (dil başına morfoloji + uçtan uca), `report` çok hedefli | bekliyor |

Not: `export --target X` ve `puzzles --target X` (X ≠ en) G8'e kadar bilerek reddediliyor; dist/content.db'nin üzerine yazılmasın diye.

## Kullanıcı kararları (2026-10-17, hepsi önerilen seçenek)

1. Common Voice Vikipedi cümleleri **dahil**.
2. Google Books Ngram **indirilsin** (en/de/es/fr; `tools/build_freq_ngram.py`, akış halinde, ham dosya saklanmaz; parçalar `data/derived/freq/ngram_parts/`, kesilirse kaldığı yerden devam eder).
3. C1 kotası **1.500/dil**.
4. Kuyruk **girmez**; çekirdekteki çok kelimeli ifadeler sadece eşleştirme için kalır.

## Açık sorular

5. CEFRLex / Leipzig izin e-postası (öneri: CEFRLex gönder; Leipzig sadece TR sıklığı için anlamlı). Kullanıcı etkisini sordu → rapor bölüm 3b.
6. ~~Görev 1 son onayı~~ → onaylandı; Görev 2'nin kod kısmı başladı.

## Sıradaki komut

Aday listeleri son ayarlarla üretildi (yeniden üretmek gerekirse; testler yeşil):

```bash
set PYTHONIOENCODING=utf-8
.venv\Scripts\python tools\build_candidates.py de es fr tr en --c1 1500
```

Görev 1 onaylanınca Görev 2'nin kod kısmı (API'siz): `--target`, `candidates` kaynak adaptörü, dil profilleri, morfoloji.

## Günlük

- **2026-10-17** — Görev 1 başladı. CEFRLex (FLELex/ELELex/DAFlex) hâlâ CC BY-NC-SA 4.0; Leipzig indirmeleri CC BY ama ticari kullanım yazılı izne bağlı; Kelly EN lisanssız; Lexique 4 NC; SUBTLEX-DE NC-ND; DeReWo NC-ND; FrequencyWords ve wordfreq verisi CC BY-SA; GerVLPro (2026, DE A1–C2) lisans belirtmemiş. Ticari uygun bulunanlar: Tatoeba (CC BY 2.0 FR), Common Voice cümleleri (CC0), Google Books Ngram (CC BY 3.0; TR yok), Wikidata Lexemes (CC0), Zemberek sözlüğü (Apache 2.0).
- **2026-10-17 (devam)** — Aday listeleri çıktı; rapor yazıldı; karar 60 eklendi. Testler yeşil. Wikidata DE/ES/FR isim cinsiyeti %99 kapsıyor (CC0) → Vikisözlük gerekmiyor. Wikidata tr (2k) ve fr (31k) zayıf; TR için Zemberek sözlüğü eklendi.
- **2026-10-17 (devam 2)** — Kullanıcı kararları 1–4 (önerilenler). Ngram indirildi/işlendi (~40 dk). Dönüşlü fiil eşlemesi (mudarse→mudar). CEFRLex karşılaştırması: kelime seçiminde %90 örtüşme; ±1 seviye uyumu %75–78 (uzman listeleri arası uyum düzeyinde). git init + ilk commit.
- **2026-10-17 (devam 3)** — Kullanıcı 30'ar örnek inceledi; 5 düzeltme uygulandı (rapor 3c). `tools/corpus_grammar.py` eklendi. Görev 1 kapandı, Görev 2 (API'siz kod) başlıyor.
- **2026-10-17 (devam 4)** — Görev 2 G1–G3: `--target`, candidates adaptörü, play_form, ingest kuralları; 4 yeni hedef DB'si dolduruldu. Testler 121/121.
- **2026-10-17 (devam 5)** — G4 tamam (karar 62). Bulmaca tahmini: `docs/findings/puzzle_estimate_multilang_2026-10-17.md` (TR ~1.450, EN ~1.290 [1.182 + C1], FR ~790, ES ~720, DE ~580). Testler 129/129.

## G5–G6 devam planı (oturum kullanım limitinde kesildi, 2026-10-17)

Kullanıcı kararı: morfolojide UniMorph yerine **Wikidata biçimleri (CC0)**. Henüz kod yazılmadı; sadece inceleme yapıldı.

**G6, morfoloji ve kontroller:**
1. `vocbee/morph/wikidata.py`: `data/derived/wikidata/<dil>_forms.tsv` dosyasından lemma→biçimler ve biçim→lemma eşlemeleri, tembel yükleme.
2. `morph/{de,es,fr}.py`: Wikidata biçimleri + kurala dayalı yedek.
   - DE: çoğul (+e/en/n/s/er, ümlaut), fiil çekimi, ayrılabilen önek, sıfat ekleri.
   - ES: -ar/-er/-ir çekim tabloları, enklitikler (-lo, -se), dişil ve çoğul biçimler.
   - FR: -er/-ir/-re çekimi, çoğul -s/-x/-aux, dişil biçimler.
3. `morph/tr.py`: zeyrek `MorphAnalyzer()._parse(token)` ile çözümleme. Sonuç nesnesinde `.item` yok; `SingleAnalysis` alanlarına bakılmalı (`.stem` / `dict_item`?). Yedek kural: kök + ek, ünsüz yumuşaması, ünlü düşmesi, fiil kökü.
4. `morph.is_form(lang, token, lemma)`: `checks.py` ve `hints.cloze` `forms` kümesi yerine bunu kullanacak. TR'de biçim kümesi sonsuz.
5. `checks.py`:
   - FR kesme işareti: l'eau → eau;
   - DE birleşik kelime ailesi: Klassenzimmer ~ Klasse/Zimmer;
   - dile göre fiil tanımı biçimi: TR sonu -mak/-mek, DE sonu -en, ES/FR başı mastar;
   - örnek uzunluğu `prompt.example_length`'ten (TR 4–10).
6. Vurgu aralığı: pipeline `examples` tablosuna `highlight_start` / `highlight_end` (migration), content aşamasında hesaplanır.
   - TR'de kelime + ek birlikte (yüzümü), FR'de elizyondan sonrası.
   - EN cloze çıktısı birebir aynı kalmalı (regresyon testi `dist/content.db` ile).
   - Uygulama sözleşmesi (`vocbee-app/docs/content_db.md`) güncellemesi uygulama tarafında yapılacak; vocbee-app'e yazılmaz, kullanıcıya not.

**G5:**
1. `RawEntry` + ingest: aday listesinden gelen `gender` / `freq_rank` → `words.extra` JSON (migration).
   - Content aşamasında model cinsiyeti ile ipucu (belirsiz değilse) uyuşmazsa `record_comparison("gender_hint")` + inceleme kuyruğu (kind "gender").
2. `word_play_form(profile, lemma, senses)`: TR fiil kökü sadece fiil anlamında; karışık POS'lu kelimede (kaymak) diğer POS'un anlamları çarkta değil. Export G8'de kullanacak.
3. `report` hedef başına: `reports/report_<dil>.txt`, `check_50_senses_<dil>.csv` (EN dosyalarının üzerine yazmasın).
4. Pilot listeleri `data/pilot/pilot_words_<dil>.txt` (~90 kelime, seviye ve POS tabakalı, çok anlamlılar dahil, karar 62'deki prompt örnek kelimeleri hariç). `targets.<dil>.pilot_list` → apply_target `pilot.word_list`.
5. Testler; karar 63; commit.

Bundan sonra: `smoke` → hedef başına `run --target X --pilot --estimate-only` (ücretsiz) → kullanıcı onayı.
