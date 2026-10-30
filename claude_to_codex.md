# Claude'dan Codex'e devir belgesi (2026-10-30)

Bu belgeyi baştan sona oku. Bu projede bir süre Claude'un yerine sen çalışacaksın; aşağıdakiler, Claude'un bu repo hakkında bildiği her şeyin özeti. Ayrıntı gerektiğinde belgedeki dosyalara git. Kurallara harfiyen uy: çoğu, geçmişte para ya da veri kaybına yol açmış bir hatadan çıktı.

Okuma sırası:
1. bu belge;
2. `CLAUDE.md` (değişmez kurallar; bu belgeyle çelişirse CLAUDE.md'yi uygula, sonra kullanıcıya söyle);
3. `docs/decisions.md` 90–101 (son kararlar; numaralı, gerekçeli);
4. `docs/pipeline_guide.md` (pipeline uçtan uca, §3'te "Uygulamaya yayın");
5. `docs/findings/dictionary_review_pilot_2026-10-29.md` ve `docs/findings/native_pilot_2026-10-29.md` (en son iki büyük işin bulguları).

---

## 1. Proje ve kullanıcı

- **Wabeely**: Words of Wonders tarzı, offline, hesapsız kelime bulmacası + dil öğrenme uygulaması. 5 dil: EN, TR, DE, ES, FR. Her dil hem öğrenilen (hedef) hem konuşulan (ana) dil: 20 çift + 5 tek dil kursu, A1–C1.
- **Bu repo (`vocbee-database`)**: uygulamanın içerik veritabanını (`dist/content.db`, SQLite) üreten Python pipeline'ı. GitHub `theibrrr/vocbee-database`, dal `master`.
- **Uygulama reposu (`../vocbee-app`)**: Flutter. Ayrı bir ajan ("uygulama uzmanı") yönetir. **Sen veritabanı tarafısın; uygulama koduna dokunma.** Uygulamaya yalnız `tools/publish_to_app.py` ile dosya kopyalarsın (bkz. §6).
- **Kullanıcı: İbrahim.** Türkçe konuş; kısa, somut, sohbet havasında. Kod, tablo ve sütun adları İngilizce. Ne yaptığını ve nerede olduğunu net söyle; uzun sessizlikten hoşlanmaz, ama gereksiz ayrıntıdan da. Yanlış bir şey söylediysen hemen düzelt ve söyle (log'a bakmadan "sorun yok" deme: bu yüzden bir kez güven kaybedildi).
- **Önceliği:** anlam doğru mu, bulmaca düzgün mü, tanım ve örnek cümle düzgün mü. Yazım inceliklerine (Türkçe şapka, TDK bitişik/ayrı yazım) takılma; kullanıcı açıkça "önemli değil" dedi (karar 100).

## 2. Değişmez kurallar (özet; tam liste CLAUDE.md)

1. **`.env` asla okunmaz, yazdırılmaz, loglanmaz, commit edilmez.** Anahtarlar kod tarafından ortamdan okunur.
2. **Ücretli her iş kullanıcı onayıyla başlar.** Önce tahmin göster (`--estimate-only`). Onay o işe özeldir; bir sonrakine taşınmaz.
3. **`build/pipeline_v2.db` silinmez, git'e girmez.** `build/` altındaki pipeline DB'leri bütün LLM yanıtlarının önbelleği; kaybolursa aynı işler yeniden ödenir. `build/pipeline.db` eski pilot DB'si, dokunma.
4. **Prompt dosyaları değiştirilmez.** Yeni sürüm aç (`prompts/<ad>.v<N+1>.md`), `config.yaml → prompts`'u güncelle, `docs/decisions.md`'ye karar ekle. Prompt örnekleri pilot listesinde olmayan kelimelerden seçilir.
5. **Kararlar** `docs/decisions.md`'ye numaralı eklenir (şu an 101; CLAUDE.md'deki "şu an N" sayısını da güncelle). Bulgular `docs/findings/` altına.
6. **Her kod değişikliğinden sonra testler:** `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m unittest discover -s tests` (API çağırmaz; şu an 186 test, hepsi geçiyor).
7. **Her komut `.venv` ile.** Sistem Python'unda `zeyrek` (Türkçe morfoloji) yok; onsuz export Türkçe ipuçlarını bozar. Export artık zeyrek yoksa durur (karar 90).
8. **Commit anlamlı adımlarla; push'u kullanıcı ister.** (Bu oturumda kullanıcı push'u da istediği için Claude her adımı push etti; sen yine sor ya da kullanıcının yeni talimatına uy.) Commit mesajı sonuna kullanıcının istediği attribution satırı, varsa.
9. **Büyük inceleme işleri** (çok parti, uzun okuma) kullanım limitini hızla tüketir: başlamadan kapsamı ve kalan işi yüzde olarak söyle, onay al.
10. **Bulmacaları `--force` ile yeniden üretme**: bütün `puzzle_id`'ler değişir, kullanıcıların `user.db` ilerlemesi kopar.
11. Windows: her zaman `PYTHONIOENCODING=utf-8`. Bash'te `python -c` ile çok satırlı kod ve heredoc içinde ters bölü kaçışları bozuluyor: betiği dosyaya yaz, öyle çalıştır.

## 3. Veri mimarisi

### 3.1 Pipeline DB'leri (`build/`, git dışında)
Her hedef dil için ayrı SQLite (`config.yaml → targets`):

| Hedef | DB | Ana diller |
|---|---|---|
| en | `build/pipeline_v2.db` | tr, de, es, fr |
| tr | `build/pipeline_tr.db` | en, de, es, fr |
| de | `build/pipeline_de.db` | en, tr, es, fr |
| es | `build/pipeline_es.db` | en, tr, de, fr |
| fr | `build/pipeline_fr.db` | en, tr, de, es |

Önemli tablolar: `words`, `lexemes`, `senses` (anlam = öğrenme birimi; `sense_key`, `pos`, `gloss`, `cefr`, `game_eligible`, `commonness`, `grammar` JSON — cinsiyet), `concepts`, `definitions` / `examples` / `translations` (`lang` sütunlu; hedef dildeki ve ana dildeki metinler aynı tablolarda), `native_content` (ana dil metinlerinin kaynak parmak izi ve işareti, karar 90), `stage_status` (aşama durumları), `review_queue`, `manual_fixes` (her elle/Claude/Sol düzeltmesinin eski ve yeni değeri; geri almak için buradan), `llm_calls` (önbellek).

Yedekler aynı klasörde: `build/pipeline_<x>.backup_before_<iş>_<tarih>.db`. Diske dikkat: C: ~%94 dolu, her yedek seti ~6 GB.

### 3.2 `dist/content.db` (git dışında, `python -m wabeely export` üretir)
- Bütün diller tek dosyada. Sürüm `meta.content_version` (şu an 2.3.0-dev), `meta.built_at`.
- Tablolar: `meta`, `languages`, `attributions` (lisans atıfları; uygulamada Credits ekranı zorunlu), `concepts`, `words` (`lemma`, `play_form` = çarktaki büyük harfli biçim, `freq_rank`), `senses`, `definitions`, `examples` (`highlight_start/end`), `translations` (`native_lang`, `rank` 1 = birincil), `hints`, `hint_types`, `puzzles`, `puzzle_words`, `puzzle_bonus_words`, boş `curricula` / `curriculum_items` / `example_translations`.
- Karar 99 sütunları: `definitions.gives_away`, `translations.gives_away`, `examples.gives_away`, `examples.highlights` ("a-b" ya da "a-b;c-d": rank 1 cümlenin boşaltılan aralıkları). Uygulama ipuçlarını artık bunlardan **kendisi** üretiyor; `hints` tablosuna ihtiyacı yok.
- ID'ler kalıcı: `data/id_registry` (`IdRegistry`); `sense_id`, `puzzle_id` asla değişmez (uygulamanın `user.db`'si bunlara bağlı). Export özetinde "yeni ID: 0" görmen normal.
- Export özetini her seferinde oku: dil başına kelime/anlam/çeviri, "içerik bitmemiş", "eksik metin", "vurgu yok", "boşluklu cümle yok" (0 olmalı), ana dil yazılan/eksik/eskimiş/işaretli, bulmaca sayısı ve **atlanan** bulmaca, bütünlük kontrolü.

### 3.3 Bulmacalar
- Dondurulmuş dosyalar: `data/puzzles/<dil>.json` (git'te). `python -m wabeely puzzles` yalnız eksik seviyeleri ekler; `--force` hepsini baştan üretir (YAPMA, bkz. kural 10).
- Kurallar (`config.yaml → puzzle`, karar 70): çark 5–9 harf, ızgara en fazla 9×9, bulmaca başına 4–8 kelime, kelime aynı seviyede en fazla 5 bulmacada.
- Export, kelimesi silinen ya da oyun dışı kalan bulmacayı **atlar** ("atlanan N"). Şu an **317 bulmaca (%1,7) atlanıyor** (sözlük incelemesindeki silmeler ve oyun dışı kararlar yüzünden). Onarım aracı henüz yok: yalnız etkilenen bulmacaları, diğerlerinin ID'lerine dokunmadan yeniden üretmek gerekiyor (bkz. §8).
- Özel harfler (karar 58): DE Ä Ö Ü ayrı, ß → SS; TR bütün Türkçe harfler ayrı; ES Ñ ayrı, aksanlar düşer; FR bütün aksanlar düşer. TR fiil çarkta kök (gelmek → GEL).

### 3.4 İpucu merdiveni (karar 96)
1. hedef dilde tanım; 2. hedef dilde boşluklu cümle; 3. ana dilde tanım; 4. ana dilde boşluklu cümle; 5. karşılık + kelimeyi aç.
- 3 ve 4, `native_content` + `definitions`/`examples` (lang = ana dil) içinde. Kaynak (hedef tanım, örnek, tür, çeviriler) değişince parmak izi tutmaz → "eskimiş" sayılır, export'a girmez.
- Şu an ana dil metinleri **v3**; ~39 bini sözlük incelemesinden sonra eskimiş. Hepsi **v4** ile (`prompts/native_content.v4.md`) yeniden yazılacak (bkz. §8). v4 kuralları: hedef örneğin çevirisi değil yeni sahne; gerçek hayatta doğru; boşlukla kelime bulunabilmeli; hedef kaynak bozuksa "source" işareti.

## 4. Pipeline ve komutlar

```bash
.venv\Scripts\activate
python -m unittest discover -s tests
python -m wabeely --target <t> run --estimate-only     # tahmin (DİKKAT: --target alt komuttan ÖNCE)
python -m wabeely --target <t> run --yes                # yalnız bekleyen işleri yapar (idempotent)
python -m wabeely --target <t> apply-fixes <dosya.jsonl>
python -m wabeely export                                # → dist/content.db (bütün diller)
python -m wabeely report
python tools/sql.py dist/content.db "SELECT ..."
python tools/publish_to_app.py                          # uygulamaya inceltilmiş kopya (§6)
```

- **Üretim (stage 2–3)**: iki model koalisyonu, DeepSeek (`deepseek-flash`) + OpenAI (`gpt-6-luna`), hakem `gpt-6-luna` high. Anlam önerisi/oylama → içerik (tanım + örnek; biri yazar, öbürü denetler) → çeviriler (ikisi bağımsız çevirir, uyuşmazsa çapraz kontrol / hakem). Ücretsiz deterministik kontroller (`wabeely/checks.py`, `wabeely/native.py`) her adımda: tanımda kelimenin kendisi ya da kökü yok, örnekte kelime bir kez, uzunluklar, dil profilleri (`languages/<dil>.yaml`).
- `run`, `stage_status`'u bekleyen işleri yapar; kesilirse tekrar çalıştır. `run.max_cost_usd: 40` sert sınır. `--estimate-only` 2,5–4 kat fazla gösterir; gerçekçi tahmini önceki koşuların birim maliyetinden yap.
- **apply-fixes** biçimi (JSONL, satır başına bir düzeltme): `{"key": "<lemma>:<sense_key>", "field": "definition|example|translation_<xx>|cefr|pos|gender|game_eligible|drop_sense|definition_<xx>|example_<xx>|native_ok_<xx>", "new_value": "...", "form_used": "...", "alternatives": [...], "severity": "error|improvement", "reason": "...", "source": "..."}`. Her düzeltme deterministik kontrollerden geçer; geçemeyen uygulanmaz ve listelenir. Eski değer `manual_fixes`'e yazılır (geri alınabilir). Aynı dosyayı tekrar uygulamak güvenli. `headword` (başlık yazımı) alanı **desteklenmiyor** ve kullanıcı istemiyor.
- `run --redo` sonrası Claude düzeltmeleri yeniden uygulanmalı (CLAUDE.md kural 7).

## 5. Azure (inceleme ve ana dil metinleri)

- Araç: `tools/review/azure_review.py` (Responses API). Uç nokta ve anahtar `.env`'den: `<env>_endpoint`, `<env>_key`; env adları `config.yaml → azure_review.models`: `sol` → `gpt_6_1_sol` (gpt-6.1-sol, $2/$10 per 1M, cached $0,10), `luna` → `gpt_6_luna` (gpt-6-luna, $0,10/$0,50), `astra` → `gpt_6_astra` (gpt-6-astra, $10/$50). Flex = yarı fiyat.
- **Bütçe:** Azure'da toplam $200 kredi; harcanan **~$112** (`python tools/review/azure_review.py --costs`). Kalan ~$88. Planlanan: ana dil v4 (~$9) + son işler.
- **Flex politikası (kullanıcı kararı):** varsayılan flex; kapasite yoksa (HTTP 429) `--patient` ile 5 dakikada bir sınırsız bekler, **kendiliğinden standarda geçmez**. Kullanıcı açıkça "standartta yap" derse `--tier default`. Flex bazen saatlerce kapalı kalıyor (2026-10-30: ~7 saat).
- **Önbellek tuzağı:** istek gövdesi (dolayısıyla önbellek anahtarı) tier'ı içerir. Flex'te bitmiş partileri standartta yeniden çalıştırırsan **yeniden ödenir**. Tier değiştirirken yalnız eksik partileri `--batches batch_052,...` ile ver.
- Diğer seçenekler: `--prompt <ad>.<sürüm>` (prompt dosyasını sistem mesajı olarak kullan), `--schema review|followup`, `--notes-from <results_dir>` (ilk modelin önerileri ikinciye "yardımcı editör notu"), `--max-cost`, `--estimate-only`, `--workers`, `--batches`. Her çağrı `build/azure_review.db`'ye yazılır; aynı istek tekrar ödenmez.
- İlerleme: `python tools/review_progress.py <work_klasörü> --watch 30` (sonuç klasörü başına çubuk). Ana dil koşusu için: `python tools/native_progress.py --watch 60`.
- Ana dil metinleri aracı: `tools/native_pilot.py` (`select`, `run --model luna|sol --prompt v4 --tier flex`, `run --second-from …`, `import WORK base overrides --yes`, `report`).

## 6. Uygulamaya yayın: `tools/publish_to_app.py` (karar 99)

Kullanıcı "publish to app" dediğinde **yalnız bu komut** çalışır, uygulama koduna dokunulmaz. Önce `export` güncel olmalı.
- `dist/content.db` tam kalır. Uygulamaya giden kopya (`../vocbee-app/assets/db/content.db`) **inceltilir**: `hints`, `hint_types`, `concepts`, `senses` içinden `concept_id` / `sense_key` / `game_eligible`, `puzzles.quality` ve boş üç tablo atılır; **`senses.commonness` kalır** (uygulama bonus kelimeler ve eşleştirme sırasında kullanıyor). Sonra VACUUM, bütünlük ve yabancı anahtar kontrolü; sayılar tam kopyayla aynı olmalı.
- Kopya `meta.app_copy` (= `SLIM_VERSION`, şu an "2") taşır; kural değişince aynı export bile yeniden kopyalanır.
- 2026-10-29: 197,8 MB → 104,8 MB.
- Uygulama ham dosyayı git'e koymaz (GitHub 100 MB sınırı); kendi aracıyla `assets/db/content.db.gz` paketler (`dart run tool/pack_content_db.dart`) ve commit'ler. Bu **uygulama tarafının** işi; sen yalnız hatırlat.
- Uygulama yeni bir alan okumaya başlar ya da birini bırakırsa: `tools/publish_to_app.py` (`SENSES_KEEP`, `DROP_TABLES`, `SLIM_VERSION`), `docs/pipeline_guide.md` §3 tablosu ve `tests/test_publish_to_app.py` birlikte güncellenir. Bilgi uygulama ajanından kullanıcı aracılığıyla gelir; uygulamanın okuduklarının ölçümü kararda var.
- Veri hatası uygulamada görülürse düzeltme bu repoda yapılır.

## 7. Bu dönemin işleri (2026-10-29/30) ve bugünkü durum

1. **Ana dil metinleri v3** (karar 90–96): Luna 251.704 kayıt ($6,44) + Sol ikinci görüş ($3,88), içe aktarıldı. Kullanıcı bir örnekte ("Kızım artık ____ kadar sayabiliyor", `uno`) sorunu gördü: v3 hedef örneği çeviriyordu ve bozuk kaynak 4 dile yayılıyordu. Karar: **önce kaynağı (1. ve 2. ipucu) temizle, sonra ana dil metinlerini v4 ile baştan yaz.**
2. **Tam sözlük incelemesi** (karar 98): Luna (`dictionary_review.v1`, $2,44) her şeyi inceledi ve not bıraktı; Sol (`dictionary_review.v2`, `--notes-from`, $43,21) her şeyi sıfırdan inceledi ve her notu kabul/ret etti. Kapsam: hedef tanım, örnek, 4 dilde çeviriler, anlam, eksik anlam, tür, cinsiyet, seviye. **14.944 düzeltme uygulandı** (`reports/dictionary_review_2026-10-29/<t>_apply.jsonl`). Pilotta Sol'un önerilerinin ~%80'i doğru, ~%5'i yanlış; bu oran tam koşuda da var (örneklemle ölçülmedi henüz).
3. **Takip kararları** (karar 100): kalan silme/başlık önerileri, kontrolden geçemeyen düzeltmeler ve eksik anlam önerileri Sol'a `dictionary_followup.v2` ile "karar ver + güven belirt" diye verildi ($5,2). "Emin" denen 431 karar uygulandı (`reports/dictionary_followup_2026-10-30/<t>_apply.jsonl`). Politikalar: kendi başlığı olan kadın biçimleri kalır (Kellnerin, actriz, actrice); Türkçe bitişik yazım kalır; ortaç sıfatlar ve bilinçli dilbilgisi girdileri (`-den beri`, `-e kadar`, `altında`, `abide by`, `contar con`) kalır; **27 Türkçe çekimli biçim (senin, onun, buraya, dışarıda, başarıyla…) kalır** (`tr_inflected_drops.jsonl`, uygulanmayacak); **başlık değişikliklerinin hiçbiri uygulanmaz**.
4. **Eksik anlamların üretimi** (karar 101) — **bitti (2026-10-30)**: 3.883 anlam eklendi, içerik maliyeti $3,98 (pilot dahil). 3.845'i `done`, 38'i `review` durumunda (inceleme kuyruğu; export'a girmiyor, "içerik bitmemiş" sayısı bunlar). Export temiz; anlamlar: EN 14.505, TR 12.728, DE 12.192, ES 13.956, FR 13.182 (toplam 66.563). Yeni anlamların ana dil metinleri yok; v4 koşusu yazacak. Ayrıntı: `tools/add_missing_senses.py` 3.883 yeni anlamı (Sol'un "emin" kabul ettikleri; örn. DE `Alter` = yaş, TR `acil` = acil servis, EN `account` = kullanıcı hesabı, FR `accorder` = akort etmek) pipeline DB'lerine ekliyor, ardından her dil için `python -m wabeely --target <t> run --yes` tanım, örnek ve 4 dilde çeviri üretiyor (DeepSeek + Luna, tahmin ~$4,4; pilot 100 anlam $0,11, içerik iyiydi). Log'lar: `reports/dictionary_followup_2026-10-30/<t>_add_full.log`, `<t>_gen_full.log` ("GEN EXIT 0" bitti demek). FR'de `vacances` kelimesinin eski bir aşama 2 kaydı foreign key hatası veriyor; ilgisiz ve zararsız.

## 8. Sıradaki işler (kullanıcıyla teyit ederek, sırayla)

1. **Yeni anlamları doğrula**: koşu ve export bitti (§7.4). Kalan: `review` kuyruğundaki 38 anlam (`python -m wabeely --target <t> review` → CSV → `review --import`), ve rastgele ~50 yeni anlama bak (tanım doğru mu, örnek mantıklı mı, çeviri doğru mu; kaynak `manual_fixes` field `add_sense`).
2. **"Emin değil" maddeler** (331): `reports/dictionary_followup_2026-10-30/<t>_low.jsonl`. Her birinde Sol'un kararı ve gerekçesi var; doğru olanları apply-fixes dosyası olarak uygula, eksik anlam olanları `add_missing_senses` biçimine ekle. Politikalar §7.3.
3. **%1 rastgele denetim**: uygulanan 14.944 + 431 düzeltmeden ~150 örnek (20 çifte yayılmış), `manual_fixes` (`source` = `sol_dictionary_review` / `sol_dictionary_followup`) üzerinden eski ve yeni değeri karşılaştır. Yanlışları `manual_fixes.old_value` ile geri al. Hata oranını kullanıcıya söyle.
4. **Bulmaca onarımı**: 317 atlanan bulmaca. Yalnız etkilenen bulmacaları yeniden üreten bir araç gerekiyor (`wabeely/puzzle/`; `run_puzzles_multi` dondurulmuş dosyayı korur, yalnız eksik seviyeleri ekler). Hedef: atlanan 0, diğer `puzzle_id`'ler değişmeden. Yeni bulmacalara yeni ID verilir; kaybolanların ID'leri yeniden kullanılmaz.
5. **Ana dil v4 tam koşusu**: bütün anlamlar (yeniler dahil) × 4 ana dil. `tools/native_pilot.py select --all` → `run --model luna --prompt v4 --tier flex --patient` → işaretli/sorunlulara `--model sol --second-from results_luna_medium_v4` → `import … --yes` (önce DB yedekleri) → `export`. Tahmin Luna ~$7 + Sol ~$2–4 (flex). v4 pilotu: yeni sahne ~%95, açık hata ~%1, zor boşluk ~%3, "source" işareti %1,6.
6. **v4 sonrası son kontrol**: "source" işaretliler (hedef kaynağı bozuk; düzelt, sonra yalnız onların 3–4'ünü yeniden üret), iki modelde de geçemeyenler, %1–2 rastgele (20 çifte eşit).
7. `export` → `publish_to_app.py` → kullanıcıya uygulama tarafındaki `.gz` paketlemeyi hatırlat.

## 9. İnceleme yöntemi ve dersler

- **İnceleme düzeni**: ucuz model (Luna) her şeyi tarar ve not bırakır → güçlü model (Sol) her şeyi sıfırdan inceler, notları kabul/ret eder → takip kararlarında model güven belirtir → insan düzeyindeki son kontrol yalnız "emin değil"lere, riskli alanlara (silme, tür) ve rastgele örneğe bakar. Kullanıcı bunu benimsedi ("basit bir iş, iyi net promptla modeller yapabilir").
- Promptlar "baskıya girmeden önce son kontrolü yapan sözlük editörü" çerçevesinde yazıldı; "yanlış düzeltme kaçırılan hata kadar zararlı" ilkesi, çözümlü örnekler, bilinen tuzaklar (Gift = zehir; örneğe uyan doğru çeviriyi "daha genel" kelime için silme; Türkçede sıfat yerine ad tamlaması: "sanayi bölgesi").
- Her yeni promptta önce küçük pilot (5 dil × ~20–40 anlam, bilinen hatalı kelimeler tohum olarak içinde), sonuçları tek tek oku, sonra tam koşu. Pilotu çoğunlukla standartta (hızlı), tam koşuyu flex'te.
- Modellerin tipik hataları: çekimli biçimleri ve kadın biçimlerini "sözlük başlığı değil" diye silmek; başka türde anlamı "ayrı başlık" diye reddetmek; bir satırda iki anlam önermek; TDK ayrı yazımına zorlamak.
- Kullanıcıya her iş sonunda: ne yapıldı, maliyet, sayı, ne bekliyor, kararı gereken şey (seçenekli, önerili). Ücretli bir şeyi kendiliğinden başlatma.
- Diğer notlar: `review_work*/` ve `native_work*/` git dışında (geçici iş klasörleri). `reports/` git'te. Codex geçmişte DE/ES incelemesinde hatalar yapmıştı (`tools/review/CODEX_*.md` tarihçe); kullanıcı bu yüzden inceleme kararlarını Azure Sol'a bırakıyor, son kontrolü dikkatle yap.
