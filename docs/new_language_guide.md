# Yeni dil ekleme rehberi (ör. İtalyanca, Rusça, Portekizce)

> 2026-12-06 yazıldı. EN, TR, DE, ES ve FR'nin gerçekte nasıl eklendiğine dayanır (Ekim–Kasım 2026). Yeni bir sohbet "X dilini ekleyelim" dediğinde **önce bu dosyayı okur**, sonra Ibrahim'e plan çıkarır. Plan onaylanmadan kod yok; her ücretli adımdan önce `--estimate-only`.
> Ayrıntılar: geçmiş `docs/progress_multilang.md`, görev tanımı `docs/task_full_multilang_db.md`, kararlar `docs/decisions.md` (özellikle 57–120), pipeline komutları `docs/pipeline_guide.md`.

## 0. İlk konuşma: Ibrahim'e sorulacaklar

1. **Kapsam.** Önerilen: yeni dil hem **hedef** (öğrenilen dil) hem **ana dil** (arayüz ve çeviri dili) olsun; mevcut 5 dilin hepsi böyle. 6 dille 20 çift 30 çifte çıkar.
   - Daha ucuz seçenek, yalnız ana dil: arayüz çevrilir ve mevcut 5 hedef dile o dilde çeviri ile ipucu eklenir. Kelime listesi ve bulmaca gerekmez.
2. **Bütçe** (bölüm 4'teki tahmin) ve Claude kullanım limiti (incelemeler birkaç pencere sürer).
3. **Mağaza ve site** aynı sürümde mi açılacak? (Bölüm 3, adım 9–10.)

## 1. Neye ihtiyaç var, neye yok

**Gerekenler (silinmez):**
- `build/pipeline.db`, `build/pipeline_{v2,tr,de,es,fr}.db`, `build/azure_review.db`, `build/deepseek_review.db`: ödenmiş LLM önbelleği ve bütün anlamlar.
  - Yeni dil, mevcut anlamların **İngilizce kavram anahtarlarına** bağlanır (parmak izinde zorunlu dil `en`).
  - Mevcut hedeflere yeni ana dil çevirisi de bu DB'lere yazılır.
- `data/` (kaynaklar, `data/id_registry.tsv` kalıcı ID'leri, `data/puzzles/<dil>.json` dondurulmuş bulmacalar), kod, `languages/`, `prompts/`, `config.yaml`.

**Gerekmeyenler:** eski `*.backup_before_*` yedekleri (2026-12-06'da silindi, bkz. `CLAUDE.md` → "build/ temizliği") ve `review_work_*` klasörleri. Her ücretli adımdan önce **yeni yedek** alınır, iş bitip onaylanınca silinir.

## 2. Mevcut dillerin nasıl eklendiği (kısa tarih)

| Dil | Ne zaman | Üretim API maliyeti | İnceleme | Not |
|---|---|---|---|---|
| EN | Eylül–Ekim | — | Claude | İlk dil; TR→EN ile başladı |
| TR | 2026-10-17 | $12,5 | Claude (84 parti) | Fiil kökü çarkta (gelmek → GEL) |
| DE | 2026-10-19 | ~$16 | Claude + Codex + Azure Sol | Çalışılmış örnekli prompt'lar (karar 68) |
| ES | 2026-10-26 | $21,6 | Azure Sol $17,3 + Claude son kontrol | Karar 78, 86 |
| FR | 2026-10-27 | ~$25,6 | Azure Sol $21,9 + Claude son kontrol | Tireli bileşikler sonradan düzeltildi (karar 88) |

Sonrasında bütün diller için yapılanlar:
- ana dilde tanım ve örnek (`native_content`, V8, karar 90–116);
- Kasım API anlam incelemesi (karar 117–119);
- uygulama kopyasında uygunsuz içerik filtresi (karar 120).

Yeni dil bunların **hepsinden** geçmeli.

**Öğrenilen dersler** (yeni dilde baştan uygula):
- Çalışılmış örnekli prompt sürümleri (`prompts_de` bloğu, karar 68). Sistem mesajı 1.024 token'ı geçmeli, yoksa OpenAI önbellek indirimi gelmez.
- Bileşik ve tireli kelimeleri (FR `après-midi`) aday listesinde doğru yaz; sonradan `tools/rename_lemmas.py` ile düzeltmek zahmetli.
- Sıfat diye işaretlenmiş isimler, iki cinsli isimler (ES/FR, karar 81).
- Çark 9 harfe kadar (karar 70–72).
- Zeyrek gibi morfoloji paketleri eksikse export durur. Her zaman `.venv` ile çalıştır.

## 3. Adım adım plan

Her adım: test + kontrol + ayrı commit (Ibrahim onayıyla). Kodda ve dosyalarda dil kodu ISO 639-1 (`it`, `ru`, `pt`).

### Adım 1 — Ticari kullanıma uygun kelime listesi (API yok)
- Kaynaklar (`docs/findings/commercial_wordlists_2026-10-17.md`):
  - Tatoeba (CC BY)
  - Common Voice cümleleri (CC0)
  - Google Books Ngram (CC BY 3.0; İngilizce, Almanca, Fransızca, İspanyolca, **İtalyanca, Rusça**, İbranice, Çince var; Türkçe ve Portekizce yok)
  - Wikidata Lexemes (CC0; cinsiyet ve çekimler için)
  - CEFRLex gibi NC (ticari olmayan) lisanslar **kullanılmaz**.
- Araçlar:
  - `tools/fetch_sources.py`: yeni dili `LANGS3` ve kaynak listelerine ekle.
  - `tools/build_freq_tatoeba.py` ve `tools/build_freq_ngram.py`
  - `tools/bridge_candidates.py`: EN kavramlarından köprü.
  - `tools/build_candidates.py`: bu dosyada dile özel kurallar var (`if lang == "fr"` gibi); yeni dil için eklenir.
- Çıktı: `data/derived/candidates/<dil>.tsv`, hedef başına ~9.000 kelime (A1–C1). 30'ar örnekle elle kontrol.
- Rapor `docs/findings/commercial_wordlists_<tarih>.md`, **Ibrahim onayı**.

### Adım 2 — Kod (API yok)
Dil adlarının sabit yazıldığı yerler (2026-12-06 taraması):
- `languages/<dil>.yaml` (örnek: `fr.yaml`):
  - `alphabet`, `extra_letters`
  - `play.map` (çarkta aksanlar atılır mı, karar 58)
  - `grammar.gender` ve `articles`
  - `definition` kuralları
  - `content_skip`
  - `prompt.*` metinleri ve çalışılmış örnekler (pilot listesinde olmayan kelimelerle)
- `languages/<dil>_game_blocklist.txt`
- `config.yaml`:
  - `targets.<dil>`: DB `build/pipeline_<dil>.db`, `pilot_list`, `natives`, `fingerprint_langs`, `fingerprint_required: [en]`, `prompts`
  - mevcut 5 hedefin `natives` ve `fingerprint_langs` listelerine yeni dil
  - `senses.fingerprint_langs`
- Kod (yeni numara `6`; **mevcut numaralar asla değişmez**):
  - `wabeely/puzzle/generate.py` `LANG_NO` (bulmaca ID öneki)
  - `wabeely/native.py` `NATIVE_LANG_INDEX`, dolgu kelime listeleri, `_LEADING`
  - `wabeely/cli.py` (5 dil listesi sabit yazılı)
  - `wabeely/checks.py` (dile özel kurallar)
  - `wabeely/hints.py`
  - `wabeely/morph/<dil>.py` + `morph/__init__.py` (Wikidata biçimleri + kurallar; TR'de zeyrek)
  - `tools/app_content_scan.py` (uygunsuz içerik listesi, karar 120)
  - `tools/deepseek_review.py` `LANG_ORDER`
  - `tools/make_pilot_lists.py`
  - `tools/review/RULES_<dil>.md` ve `RULES_translation_<dil>.md`: yazım otoritesi (örn. Accademia della Crusca, Russian Academy dictionaries) ve dile özgü hatalar.
- Testler: `tests/test_morph_<dil>.py`, uçtan uca test, `test_export_multi`. `python -m unittest discover -s tests` hep yeşil.
- Pilot listesi `data/pilot/pilot_words_<dil>.txt` (~90 kelime).

### Adım 3 — Üretim (ücretli; her komuttan önce `--estimate-only` ve onay)
1. `python -m wabeely smoke`
2. `python -m wabeely --target <dil> ingest …`, ardından `run --pilot`. `report` ile 50 anlamı elle kontrol et (hedef ≥ 47/50, uyuşma ≥ %92). Bulgular `docs/findings/`'e yazılır; gerekirse prompt örnekleri düzeltilir.
3. Tam çalıştırma: `--target <dil> run` (A1–C1, mevcut 5 dile çeviri).
4. Mevcut 5 hedefe yeni ana dil: her hedef için `--target X run --natives <dil>`.
5. Yedek: ücretli adım öncesi ve `apply-fixes` öncesi `build/pipeline_*.backup_before_<iş>_<tarih>.db`.

### Adım 4 — İnceleme
- Anlam ve karşılık incelemesi: Azure Sol (`tools/review/azure_review.py`; ES ve FR'de böyle yapıldı), sonra Claude son kontrolü ve %5 denetim. İnceleme kuyruğu sıfırlanır. Ardından `apply-fixes` ve `export`.
- Ana dil tanım ve örnek: V8 prompt'u (`native_content.v8`), yeni dilin hem hedef hem ana dil olduğu bütün çiftler için. Önce pilot, sonra %1 rastgele inceleme (karar 113–116).
- API anlam paketi incelemesi (karar 118–119; `tools/review/build_sense_packets.py`, `estimate_sense_review.py`).

### Adım 5 — Bulmacalar, export, uygulamaya yayın
- `python -m wabeely puzzles --lang <dil>`: yeni dil için `data/puzzles/<dil>.json`. **Mevcut dillerin dondurulmuş bulmacaları değişmez**; kullanıcıların ilerlemesi bu ID'lere bağlı.
- `export` (bütünlük ve foreign key temiz), `dist/content_summary.txt`.
- `python tools/publish_to_app.py`, sonra uygulamada `dart run tool/pack_content_db.dart`. Uygunsuz içerik filtresi (karar 120) yeni dilde de çalışmalı.
- Boyut: content.db.gz büyür; APK/IPA boyutu kontrol edilir.

### Adım 6 — Uygulama (`vocbee-app`)
- Arayüz çevirisi: `lib/l10n/app_<dil>.arb` (bütün metinler, şablon `app_tr.arb`). Ardından `flutter gen-l10n`. Çeviriyi ana dili konuşan biri ya da ikinci bir modelle kontrol et.
- `lib/core/text/labels.dart`:
  - `languageName` (+ ARB'de `lang<Dil>` anahtarı, 5 dilde)
  - `nativeLanguageName`
  - `languageOrder` (yeni kurs ekranındaki sıra; Ibrahim karar verir)
  - `definiteArticle` (İtalyanca: il/lo/la/l'; Rusçada artikel yok)
- `lib/core/text/locale_case.dart`: dile özel büyük harf kuralı varsa (TR'de İ/ı gibi).
- **Yazı tipi:** çark, ızgara ve başlıklar **Baloo 2** kullanıyor ve Baloo 2'de yalnız Latin harfleri var (2026-12-06 ölçümü: Kiril 0/64). Metin yazı tipi Nunito'da Kiril tam. Latin olmayan alfabe için bölüm 5'e bak.
- Testler:
  - `test/core/language_order_test.dart`
  - `test/data/content_schema_test.dart`
  - `test/perf/full_content_test.dart`
  - dil sayısını sabit varsayan testler (`grep -rn "'fr'" test`)
- Emülatörde dene: yeni dilde arayüz, her yönde birer kurs, çark harfleri, ipuçları, artikel. Ekran görüntüsü Ibrahim'e.
- Sürüm: `1.x.0` (yeni özellik), tasklist #18'deki adlandırma kuralı.

### Adım 7 — Mağazalar, site, tanıtım (Ibrahim'in onayıyla, dış dünyaya giden adımlar)
- **Google Play ve App Store:**
  - yeni dilde mağaza metni (ad, kısa ve uzun açıklama, anahtar kelimeler);
  - ekran görüntüleri (`vocbee-website/tools/capture`, yeni dilde);
  - mağaza metinlerindeki "5 dil" ifadeleri bütün dillerde güncellenir.
- **Site (`vocbee-website`):**
  - `src/config.json` → `languages`;
  - `src/strings/<dil>.json`;
  - yasal sayfalar (gizlilik, koşullar, künye) yeni dilde: hukuki metin, **avukata sorulmalı**;
  - "5 dil" ifadeleri;
  - push = canlı.
- **Uygulama yasal bağlantıları:** `lib/core/brand/wabeely_links.dart`.
- Video ve görseller (`vocbee-video`, `vocbee-growth`): isteğe bağlı; videolar 5 dilde üretildi.

## 4. Maliyet ve süre tahmini (kaba; kesin rakam `--estimate-only` ile)

| Kalem | Tahmin | Dayanak |
|---|---|---|
| Pilot + tam üretim (yeni hedef, 5 ana dil) | $15–25 | DE ~$16, ES $21,6, FR ~$25,6 |
| Mevcut 5 hedefe yeni ana dil çevirisi | $8–12 | FR eklenirken 4 hedefe $9 |
| Azure Sol incelemesi | $20–30 | ES $17, FR $22; artık 5 yerine 6 dil |
| Ana dil tanım ve örnek (V8, yeni çiftler) | $5–10 | 267k çift için ~$10 |
| API anlam paketi incelemesi | ölçülmeli | karar 118–119 |
| **Toplam** | **~$50–80** (+ pilotlar) | |

- Azure bütçesi: $200, ~$149 harcandı (2026-12). Yeni dil için bütçe artırımı ya da DeepSeek/OpenAI dengesi Ibrahim'le konuşulur.
- Süre: kod 1–2 gün; üretim ve incelemeler birkaç gün (Claude limit pencereleri); uygulama ve mağaza 1–2 gün.

## 5. Latin alfabesi dışındaki diller (Kiril, Yunan vb.)

Latin harfli diller (İtalyanca, Portekizce, Lehçe…) bölüm 3 ile olur. Aksanlar `play.map` ile ya atılır ya da ayrı harf olur (karar 58'deki gibi Ibrahim karar verir).

Başka alfabelerde ek işler:
- **Yazı tipi:** Baloo 2'de Kiril ve Yunan harfleri yok. Seçenekler:
  - aynı karakterde, OFL lisanslı ve o alfabeyi içeren bir başlık yazı tipi eklemek (yalnız o dil için yedek font: `fontFamilyFallback`);
  - ya da o dilde çark ve ızgarada Nunito kullanmak.
  - Lisans dosyası `features/credits/font_licenses.dart`'a eklenir.
- **Harf kuralları:** `alphabet`, `extra_letters`, `play.map` (Rusçada ё → е çarkta birleşsin mi, й ayrı mı: karar gerekir); büyük harf dönüşümü.
- **Kod:** Latin varsayan kurallar aranır. `build_candidates.py`'deki temizlik kuralları, `checks.py`, morfoloji (Rusça için Wikidata biçimleri + pymorphy gibi bir paket; lisansı kontrol edilir).
- **Sağdan sola yazılan diller** (Arapça, İbranice): arayüz yönü, çark ve ızgara düzeni de değişir. Çok daha büyük iş; ayrı plan.

## 6. Bitti sayılması için

- Pipeline: kuyruk 0; eksik içerik 0; bütünlük temiz; testler yeşil; mevcut dillerin ID'leri ve bulmacaları satır satır aynı (export diff).
- Uygulama: testler + analiz temiz; emülatörde ve iOS simülatöründe yeni dil denendi; ekran görüntüleri.
- Mağaza: yeni sürüm iki mağazada; site güncel.
- Belgeler:
  - `docs/decisions.md`'ye yeni kararlar;
  - `docs/progress_multilang.md`'ye günlük;
  - bu rehberin bölüm 2 tablosuna yeni satır ve öğrenilen dersler;
  - `vocbee-app/docs/tasklist.md` → Bitenler.
