# İlerleme: 5 dilli son veritabanı (`docs/task_full_multilang_db.md`)

> Her oturumda güncellenir. Yeni oturum buradan devam eder. En üstte güncel durum, altta günlük.

## Güncel durum (2026-10-31)

- **Son işlem: %1 rastgele inceleme bitti.** 261.231 adaydan 2.612 çift doğrudan okundu: 2.582 sorunsuz, 21 küçük not, 9 esas düzeltme (%0,34); ağır bulgu 0. 30 öneri henüz uygulanmadı; DB değişmedi. Kanıt docs/findings/native_random_1pct_2026-10-31.md. %10 genişletme ve full API review başlamadı; bu 2.612 çifti sonraki örneklemde tekrar sayma.


- Güncel devir: [handoff_2026-10-31.md](handoff_2026-10-31.md); sonraki aşamalar: [plan_native_final_review_2026-10-31.md](plan_native_final_review_2026-10-31.md).
- V8 (V9 değil) üretimi tamamlandı: 66.783 kaynak anlam, 267.132 native çift. Beş dil, 20 çift, A1–C1.
- 612 eksik ve 5.287 işaretli/otomatik red dahil 5.899 zorunlu çift altı partide doğrudan incelendi; kalan 0. Önceki partileri tekrarlama.
- Kullanıcının uygulama talimatıyla V8 + onaylı katman beş pipeline DB'ye aktarıldı; dist/content.db güncel. 47 karşılık, 18 gloss, 12 kaynak alanı düzeltmesi; değişen 10 anlamın 40 native çifti tekrar kontrol edildi.
- 267.132 native tanım ve 267.132 native boşluk son dosyada doğrulandı; kimlikler ve 18.651 bulmaca aynı. Bütünlük temiz, 204 test geçti. Yedekler build/backups/native_v8_reviewed_2026-10-31; kanıt reports/native_full_v8_2026-10-31/application_2026-10-31/REPORT.md.
- Önceki %10 önerisi kullanıcı talimatıyla %1 olarak denendi ve tamamlandı; sırada bulguların değerlendirilmesi/uygulanması, ardından bütün DB’yi kapsayan API review hazırlığı var. Reviewer önce native tanım/örnek/boşluk alanlarını içerecek şekilde hazırlanmalı, pilot ve yeni tahmin yapılmalı. %10 genişletme, ücretli koşu ve uygulamaya publish başlamadı.

## Tarihsel durum (2026-10-17)

- **Görev 1 (ticari kelime listeleri): tamam (2026-10-17).** Rapor: `docs/findings/commercial_wordlists_2026-10-17.md`; izin e-postaları: `docs/findings/permission_emails_2026-10-17.md` (kullanıcı gönderir).
- Çekirdek adaylar (Ngram + 2. tur düzeltmeler, son): TR 9.859, DE 9.133, ES 8.989, FR 8.712, EN C1 1.500 → `data/derived/candidates/<dil>.tsv`.
- Repo `git init` ile açıldı (kullanıcı isteği, 2026-10-17); ilk commit `a1d4f76`.
- **Görev 2 (çok hedefli üretim): kod kısmı sürüyor (~%50). Pilot için kod hazır (G1–G6).** Adım listesi aşağıda. **Onaysız ücretli kısma geçilmez.** Ücretli hiçbir komut çalışmadı.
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
| G4 | Prompt sürümleri (karar 62): `senses_propose.v6`, `senses_vote.v5`, `content_*.v4` (+ cinsiyet), `translate.v4`/`translate_check.v5`/`translate_arbiter.v4`; metinler `languages/*.yaml → prompt/translation`; `wabeely/prompt_vars.py`; EN eski sürümlerde (önbellek korunur, testli) | ✅ |
| G5 | Cinsiyet ipucu (`words.extra`, `gender_hint`, inceleme türü `gender`), `word_play` (TR fiil kökü), hedef başına `report`, pilot listeleri 4×90 (karar 63) | ✅ |
| G6 | Morfoloji (Wikidata CC0 + kurallar; TR zeyrek), `morph.is_form`, dile göre kontroller, cloze + vurgu aralığı (`examples.highlight_*`; content.db/sözleşme G8'de) (karar 63) | ✅ |
| G7 | Eksik ana dil çevirisi (aşama 3b), `run --natives`, ana dile göre prompt sürümü (EN→TR v3, EN→DE/ES/FR v4), kapatılan kaynak (Openjam) ingest'te düşer; EN ingest: 1.385 yeni C1 kelimesi (yedek: build/pipeline_v2.backup_2026-10-17.db) | ✅ |
| G8 | Export: birden çok DB → tek content.db (`wabeely/export_multi.py`, salt okunur), `meta.pairs`, dil önekli kalıcı ID'ler, attributions, `freq_rank`, `grammar`, vurgu aralığı (karar 65) | ✅ |
| G9 | Bulmacalar hedef dil başına (ID önekleri tr 2, de 3, es 4, fr 5), dondurulmuşa sadece eksik seviye eklenir, `languages/<dil>_game_blocklist.txt` (karar 65) | ✅ |
| G10 | Testler (dil başına morfoloji + uçtan uca + `test_export_multi`), `report` hedef başına; 148/148 | ✅ |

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

## Ücretli çalıştırmalar

| Tarih | Komut | Maliyet | Sonuç |
|---|---|---|---|
| 2026-10-17 | `smoke --yes` | $0,00024 | 3 rol OK (smoke değişken hatası düzeltildi) |
| 2026-10-17 | `--target tr run --pilot --yes` | $0,2154 | uyuşma %92,6, elle kontrol 45/50 → `docs/findings/pilot_tr_1_findings.md` |
| 2026-10-17 | `--target tr run --pilot --redo --yes` (+ eksik 2 kelime) | $0,071 | %92,2; 47/48 → `docs/findings/pilots_multilang_2026-10-17.md` |
| 2026-10-17 | `--target de/es/fr run --pilot --yes` | $0,208 / $0,235 / $0,241 | %94,4 / %93,5 / %92,7; 48 / 48 / 50 (50'de) |
| 2026-10-17 | `run --yes` (EN C1, 1.385 kelime) | $2,05 | %92,4; elle 50/50 |
| 2026-10-17 | `--target tr run --natives en --yes` (TR A1–C1, 9.759 kelime) | $12,51 | %91,7; elle 48/50 (bomba=pump, zımba=staple); 1 başarısız (rağmen) |

## Sıradaki adım (pilot öncesi)

Bundan sonra: `smoke` → hedef başına `run --target X --pilot --estimate-only` (ücretsiz) → kullanıcı onayı.
- **2026-10-17 (devam 6)** — G5 + G6 tamam (karar 63). Testler 144/144. Pilot listeleri hazır. Sıradaki: kullanıcı onayıyla `smoke`, sonra hedef başına `run --target X --pilot --estimate-only`.
- **2026-10-17 (devam 7)** — Çok kelimeli lemma desteği + TR/DE kuru çalıştırma testi (146/146). smoke + TR pilot 1 ($0,22; %92,6; 45/50). Öneriler bulgu dosyasında; kullanıcı kararı bekliyor.
- **2026-10-17 (devam 8)** — TR aday düzeltmeleri + senses_vote.v6; TR pilot 2 ve DE/ES/FR pilotları (toplam ücretli ~$1,03 bugün). Seviye şeması deneyi: az seviye = az bulmaca. Açık: DE çok kelimeli ifadelerde isim büyük harfi (aday listesi), G7–G9.
- **2026-10-17 (devam 9)** — Kullanıcı kapsamı daralttı: şimdilik **EN C1 (→TR) + TR A1–C1 (→EN)**; DE/ES/FR sonra. G7 tamam. Tahmin: EN C1 ~$2, TR ~$17 (indirimli), süre TR ~9 saat (16 paralel). Kullanıcı onayı bekleniyor. Sonra G8–G9.
- **2026-10-17 (devam 10)** — G8–G10 tamam (karar 64, 65 yazıldı). Ölçek çalıştırmaları bitti: EN C1 $2,05, TR $12,51. TR seviye: A1 1.298, A2 3.099, B1 3.641, B2 3.410, C1 1.053 anlam; EN C1 1.460 anlam. Yayımlanmış EN kelimeleri lisanslı sıklıkla geri alındı (148; 23 düştü) → EN ingest: 25 yeni C1 kelimesi. **Kullanıcı çalıştıracak (~$0,10):** `run --yes` (EN 25 kelime) ve `--target tr run --natives en --yes` (rağmen). Sonra: Claude incelemesi (kullanıcı onayı) → apply-fixes → export → puzzles.
- **2026-10-18 (devam 11) — Claude incelemesi sürüyor.** Partiler: `review_work_tr/` (84 parti, 12.502 anlam; `--lang tr --native en`) ve `review_work_en/` (17 parti, 2.494 anlam; `--new-vs ../vocbee-app/assets/db/content.db` = 1.1.0'da olmayanlar). Ajan talimatları `tools/review/AGENT_REVIEW.md` / `AGENT_VERIFY.md`, kurallar `RULES_tr.md` / `RULES.md`. Sonuçlar `<work>/results/<batch>.review.json` + `.verify.json`; durum: `python tools/review/merge_agent_results.py review_work_tr` (eksik inceleme/doğrulama listesi). Kaldığı yerden devam: eksik partiler için yeni ajan. Bir limit penceresine ~17 ajan sığıyor. Bittiğinde: `collect_review.py <work>/results.json <work>/entries.json ok.jsonl bad.jsonl tr en` (EN için `en tr`) → `reports/claude_fixes_tr.jsonl`, `reports/claude_fixes_en_c1.jsonl` → `--target tr apply-fixes …` / `apply-fixes …` → TR inceleme kuyruğu (229) → export → puzzles.
- **2026-10-18 (devam 12) — Claude incelemesi bitti (karar 66).**
  - TR: 84 parti, 1.627 düzeltme + kuyruk (232 kayıt; 96 düzeltme, 172 karar).
  - EN: 17 parti, 261 düzeltme + 4 kuyruk kaydı.
  - Export 2.0.0-dev: EN 13.567 anlam / 1.227 bulmaca, TR 12.263 anlam / 1.614 bulmaca; bütünlük temiz.
  - Sıradaki: kullanıcı `python tools/publish_to_app.py` ile uygulamaya kopyalar. Uygulama tarafında kontrol edilecekler: TR fiil kökleri ve çok kelimeli lemmalar, highlight alanı, `content_dev.db`'nin kaldırılması. Ardından DE/ES/FR.
- **2026-10-19 (devam 13):** OpenAI explicit önbellek (karar 67) ve DE için çalışılmış örnekli prompt'lar (karar 68) eklendi. DE pilotu ($0,11): OpenAI önbellek oranı %88, uyuşma %95,1. Sıradaki adım: DE tam çalıştırması (~$11–13) ve EN/TR'ye DE çevirisi (~$5), kullanıcı onayıyla.
- **2026-10-19 (devam 14) — DE verisi hazır, Claude incelemesi bekliyor.**
  - API maliyeti toplam ~$16,0: DE hedef $11,25 (EN+TR ana dil); EN anlamlarına DE çevirisi $2,40; TR anlamlarına DE çevirisi $2,35.
  - Export (content.db 2.1.0-dev): 6 çift. DE 8.952 kelime ve 11.692 anlamla, kuyruktaki 113 anlam hariç.
  - Bulmacalar: DE 686, EN 1.227, TR 1.614.
  - **`data/puzzles/de.json` geçici:** henüz commit edilmedi ve yayımlanmadı. İnceleme düzeltmeleri uygulandıktan sonra bu dosya silinip `python -m wabeely puzzles` yeniden çalıştırılacak, böylece DE bulmacaları incelenmiş veriden üretilir. EN ve TR dondurulmuş dosyaları değişmez.
  - **Sıradaki:** Claude incelemesi bulutta, $100 kredi ile.
    - Kapsam: DE tam inceleme (11.692 + kuyruk 148) ve EN-DE/TR-DE çevirileri (~25.700, sadece çeviri kontrolü).
    - İlk iş: Sonnet kalibrasyonu, DE pilotunun Opus kör incelemesiyle karşılaştırılarak.
- **2026-10-19 (devam 15) — DE anlam incelemesi uygulandı (karar 69).**
  - Uygulama: 1.474 düzeltme işlendi, 61'i zaten aynıydı. Yedek: `build/pipeline_de.backup_before_review_2026-10-19.db`.
  - Export: DE 8.886 kelime, 11.502 anlam.
  - DE bulmacaları incelenmiş veriden yeniden üretildi: A1 69, A2 213, B1 254, B2 128, C1 12; toplam 676.
  - `data/puzzles/de.json` hâlâ geçici: kuyrukta bekleyen 113 anlam eklenince bir kez daha üretilecek.
  - **Kalan:** kuyruğun 120 kaydı; EN-DE ve TR-DE çevirilerinin incelemesi (buluttan gelen 4 parti doğrulama bekliyor).
- **2026-10-19 (devam 16) — Bulmaca sayısı (karar 70).**
  - Seviye bazlı kurallar eklendi: A1–A2 7 harf, B1–C1 9 harf. Uzun kelimelerin oyuna uygunluğu `refresh_game_length.py` ile geri yüklendi: 3.224 DE anlamı. Yeni seçenek: `puzzles --lang`.
  - Kuru prova (DE): A1 151, A2 437, B1 1.096, B2 703, C1 179. `de.json` hâlâ eski ve geçici; son üretim incelemelerden sonra.
  - Uygulamada 8–9 harflik çark gerekiyor.
- **2026-10-19 (devam 17) — Kuyruklar ve Almanca çevirilerin seçici incelemesi, bölüm 1 (karar 71).**
  - Kuyruklar bitti ve uygulandı: DE 148, EN 13, TR 34 kayıt. DE'ye kuyruktan 90 anlam girdi (11.592).
  - EN-DE düzeltmeleri uygulandı: bulutun 4 partisi ve seçici partiler 1, 2, 4.
  - Yedekler: `build/pipeline_{de,tr,v2}.backup_before_queue_trans_2026-10-19.db`.
  - **Sonraki pencerede kalan (17 inceleme + 21 doğrulama):**
    - EN-DE: 3, 5, 6 doğrulama; 7–12 inceleme + doğrulama.
    - TR-DE: 1 doğrulama; 2–12 inceleme + doğrulama.
  - Ardından:
    1. `merge_agent_results` → `collect_review` → `apply-fixes --target en|tr`;
    2. `export`;
    3. `puzzles --force --lang de`;
    4. kullanıcı `publish_to_app` çalıştırır.
  - **Karar (2026-10-20):** her seviyede çark 9 harfe kadar. Kuru prova (DE): A1 216, A2 691, B1 1.096, B2 706, C1 180.
- **2026-10-20 (devam 18) — Almanca çevirilerin seçici incelemesi bitti (karar 71, bölüm 2).**
  - EN-DE: 251 düzeltme uygulandı. TR-DE: 266 düzeltme uygulandı.
  - Export temiz; DE 11.592 anlam.
  - Almanca için Claude incelemesi tamam.
  - **Kalan:**
    1. `puzzles --force --lang de` (her seviyede 9 harf);
    2. uygulamada 8–9 harfli çark;
    3. `publish_to_app`;
    4. isteğe bağlı: EN ve TR bulmacalarını yeni kurallarla yeniden üretmek (ID'ler değişir).
- **2026-10-20 (devam 19) — Bulmacalar yeniden üretildi (karar 72).**
  - EN 4.162, TR 3.991, DE 2.889 bulmaca; her seviyede 150'nin üstünde. content.db: 48 MB.
  - **Kalan:**
    1. uygulamada 8–9 harflik çark (vocbee-app);
    2. `python tools/publish_to_app.py`;
    3. push (kullanıcı isterse).
  - Sonra sıradaki dil: ES.

- **2026-10-23 (devam 20) — EN-DE ve TR-DE kalan karşılıklar incelendi (karar 77).**
  - EN-DE 8.945/8.945, TR-DE 8.932/8.932 anlam incelendi; her partideki öneriler ayrı doğrulandı.
  - 104 öneriden 103'ü uygulandı (EN 52, TR 51); `am ...-sten / ...-ste` biçimsel önerisi alfabe denetimi nedeniyle atlandı.
  - Export temiz: integrity ve foreign-key kontrolleri geçti, bulmacalarda atlanan yok, yeni ID yok. Testler 166/166.
  - Sonraki adım: kullanıcı `python tools/publish_to_app.py` ile güncel `dist/content.db` dosyasını uygulamaya kopyalar. Ardından sıradaki dil ES.
- **2026-10-26 (devam 21) — ES eklendi (karar 78).**
  - Yeniden ingest (9 harf) ve ES çalışılmış örnekleri.
  - Pilot $0,18: uyuşma %93,1, elle kontrol 48/50.
  - Tam çalıştırma $14,95: 13.384 anlam, uyuşma %93,8.
  - EN, TR ve DE'ye ES ana dili eklendi: $6,48. Toplam $21,61.
  - Export 2.2.0-dev: 12 çift; EN/TR/DE satır satır aynı kaldı.
  - ES bulmacaları: 3.880.
  - **Kalan:**
    1. ES'nin Claude incelemesi (kuyruk 151 kayıt dahil), kullanıcı haber verince;
    2. `publish_to_app`;
    3. sonra FR.
- **2026-10-26 (devam 22) — Codex'in DE düzeltmeleri kontrol edildi, ES Codex incelemesi iptal (karar 79).**
  - 103 düzeltmenin 49'u kaldı, 39'u geri alındı, 15'i düzeltildi.
  - Export temiz; yalnızca 54 anlamın Almanca karşılıkları değişti.
  - ES tam incelemesi Claude ile, kullanıcı haber verince.

- **2026-10-27 (devam 23) — FR eklendi (karar 80).**
  - Yeniden ingest (9 harf) ve FR çalışılmış örnekleri.
  - Pilot $0,18: uyuşma %95,2, elle kontrol 49/50.
  - Tam çalıştırma $16,11: 12.569 anlam, uyuşma %93,9.
  - EN, TR, DE ve ES'ye FR ana dili eklendi: $9,05. Toplam ~$25,6.
  - Export 2.3.0-dev: 20 çift; EN/TR/DE/ES satır satır aynı kaldı.
  - FR bulmacaları: 3.857.
  - **Kalan:**
    1. `publish_to_app`;
    2. Claude incelemeleri, kullanıcı haber verince: DE (Codex'in kapsamı), ES, FR;
    3. DeepSeek raporu (önce `content_review.v3`).

- **2026-10-27 (devam 24) — ES/FR'de sıfat olarak işaretli isimler düzeltildi (karar 81, API yok).**
  - apply-fixes'e `pos` alanı eklendi. Önce uygulanıyor; isim olmayan bir POS'a geçen anlamın cinsiyeti siliniyor. Testi var.
  - 12 anlam `noun` oldu ve cinsiyeti `m`: ES 10, FR 2. İki cinsli isimlerde de `m` (temel madde biçimi).
  - Export diff: yalnızca bu 12 `senses` satırı değişti. Bulmacalarda atlanan 0; integrity ve foreign_key temiz. Testler 167/167.
  - **Kalan:**
    1. `publish_to_app`;
    2. ES/FR incelemelerinde iki cinsli isimlerin cinsiyetini `m`'ye çekmek (artista, estudiante… şu an `f`).

- **2026-10-28 (devam 25) — Azure GPT-6.1 Sol ile inceleme; DE kalan kısmı bitti (karar 82–83).**
  - Sol ile Astra karşılaştırıldı; Sol medium, v3 (anlam önce) + v3 doğrulama seçildi. Bulgu: `docs/findings/azure_de_pilot_2026-10-28.md`.
  - DE (Codex'in kapsamı, 17.877) Sol ile flex'te incelendi: $3,94.
  - Claude son kontrolü: 66 veto, 5 düzeltme. %5 denetimde kaba anlam hatası 0.
  - 328 anlamın Almanca karşılığı düzeldi. Export temiz.
  - Azure toplam: $8,86.
  - **Kalan:**
    1. `publish_to_app`;
    2. ES incelemesi (Sol): önce anlam incelemesi için küçük pilot, sonra karşılıklar ve anlamlar;
    3. FR (önce `RULES_fr.md`, `RULES_translation_fr.md`).

- **2026-10-29 (devam 26) — ES incelemesi bitti (karar 86); FR tam çalıştırma başladı.**
  - ES: Sol $17,28; Claude son kontrolü 77 veto/düzeltme; %5 denetimde kaba hata 0.
  - Uygulanan: ES 1.419, EN 398, TR 325, DE 232. 181 ES anlamı çıktı; ES bulmacaları 3.842. Export temiz; testler 167/167.
  - Azure toplam: $26,69.
  - FR partileri güncel content.db'den yeniden üretildi (2.560); FR tam çalıştırma flex'te başladı (sınır $40).
  - **Kalan:**
    1. FR son kontrolü (Claude);
    2. ana dilde tanım;
    3. tam veritabanı incelemesi;
    4. `publish_to_app`.

- **2026-10-29 (devam 27) — FR incelemesi bitti (karar 87).**
  - FR: Sol $21,91; Claude son kontrolü 105 veto/düzeltme (%3,7); %5 denetimde (3.148 kayıt) kaba hata 0.
  - Uygulanan: FR 1.645, EN 348, TR 322, DE 210, ES 209. 198 FR anlamı çıktı; FR bulmacaları 3.808. Export temiz; testler 167/167.
  - Bulunan pipeline hatası: FR bileşik kelimeleri tiresiz (`après midi`, `peut être`…). Silinmedi; düzeltme ayrı adım.
  - Azure toplam: $48,60.
  - **Kalan:**
    1. FR lemma düzeltmesi (tire, vacances, lors de…; ücretsiz);
    2. ana dilde tanım;
    3. tam veritabanı incelemesi;
    4. `publish_to_app`.
- **2026-10-29 (devam 28) — FR lemma düzeltmesi (karar 88).**
  - `tools/rename_lemmas.py --target fr`: 39 kelime tire aldı (après-midi, peut-être, grand-mère…), abats/obsèques/représailles, vacances (bölündü), lors de, tandis que, clin d'œil.
  - ID'ler korundu; pilotun 15 tireli ikizi emekliye ayrıldı. FR bulmacaları 3.780. Export temiz; testler 167/167.
  - **Kalan:**
    1. ana dilde tanım;
    2. tam veritabanı incelemesi;
    3. `publish_to_app`.
    - Eksik 6 kelime (là-bas, celui-ci…) pilot içeriğiyle eklendi: 3 Claude düzeltmesi, FR 12.221 anlam.
    - FR inceleme kuyruğu kapandı (karar 89): 31 yanlış anlam silindi, 28 düzeltme; FR 12.324 anlam, bulmaca 3.786.
    - ES kuyruğu da kapandı: 25 yanlış anlam silindi, 20 düzeltme; ES 13.178 anlam. 59 eksik ES→FR karşılığı üretildi ($0,0187), Claude 1 düzeltme.
- **2026-10-29 (devam 29) — Ana dilde tanım + örnek altyapısı (karar 90), API yok.**
  - Merdiven: tanım → boşluklu cümle → ana dilde tanım → ana dilde örnek → kelimeyi aç. `native_content` tablosu, parmak izi, ücretsiz kontroller, apply-fixes alanları, export ipuçları, `publish_to_app` koruması, `prompts/native_content.v1.md`.
  - Boşluklar: metres EN, 5 yer tutucu karşılık, `mu` yayına girdi; 71 açık çeviri kuyruk kaydı kapandı. Tüm dillerde "içerik bitmemiş" 0. Testler 177/177.
  - Export zeyrek olmadan artık durur (sistem Python'u ile çalıştırınca 17 TR ipucu bozuldu; o dosya kullanılmadı).
  - **Kalan:**
    1. ana dil metni üretimi: pilot ve API planı (kullanıcıyla);
    2. uygulamada `nativeDefinition`, `nativeCloze`;
    3. tam veritabanı incelemesi;
    4. `publish_to_app`.
- **2026-10-29 (devam 30) — Ana dil pilotu: Sol ve Luna (karar 91–92).**
  - 500 anlam × 4. Luna flex $0,057, Sol standart $1,486. Claude 462 çıktıyı okudu: anlam hatası Luna 1, Sol 0.
  - Kontroller gevşedi (yalnız birincil karşılık yasak, çekim tanıma); prompt v2. Bulgu: `docs/findings/native_pilot_2026-10-29.md`.
  - **Kalan:**
    1. Luna v2 mini pilot (~$0,08);
    2. tam koşu kararı (Luna ~$7);
    3. uygulamada `nativeDefinition`, `nativeCloze`;
    4. tam veritabanı incelemesi.
- **2026-10-29 (devam 31) — Prompt v3 ve Luna v3 pilotu (karar 93–94).**
  - v3 = koalisyonun içerik prompt'undan diğer anlamlar, örnek tanımı tekrarlamaz, dil üslup kuralları.
  - Luna v3: $0,054; v1 sorunlarının 13/15'i düzeldi, 100 rastgele kayıtta anlam hatası 0. Azure toplam ~$50,2.
  - **Kalan:**
    1. tüm anlamlar kipi + içe aktarma (ücretsiz);
    2. tam koşu onayı (Luna ~$7 + Sol ikinci görüş ~$1–2);
    3. Claude son kontrolü;
    4. uygulamada `nativeDefinition`, `nativeCloze`.

- **2026-10-29 (devam 32) — Ana dil tam koşusu ve içe aktarma (karar 95–96).**
  - Luna flex $6,44 + Sol ikinci görüş standart $3,88 = $10,33. 251.552 / 251.704 kayıt veritabanında; 1.518 işaretli ve 152 eksik export dışında.
  - 4. ipucu ana dilde boşluklu cümle (`native_cloze`). Bulgu: `docs/findings/native_pilot_2026-10-29.md`.
  - **Kalan:**
    1. Claude son kontrolü;
    2. uygulamada `nativeDefinition`, `nativeCloze`;
    3. tam veritabanı incelemesi.
