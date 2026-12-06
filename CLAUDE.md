# Wabeely Database — Claude Code talimatları

Wabeely, Words of Wonders tarzı, offline ve hesapsız bir kelime bulmacası + dil öğrenme uygulaması. Bu repo uygulamanın içerik veritabanını (`dist/content.db`) üreten Python pipeline'ı. Flutter uygulaması ayrı repoda: `vocbee-app`.

Kullanıcı: Ibrahim (noktasız I). **Türkçe konuş**; kısa, somut, sohbet havasında. Kod, tablo ve kolon adları İngilizce. Ortak kurallar ve diğer projeler: üst klasördeki `../CLAUDE.md` (otomatik yüklenir).

## Ibrahim'le çalışma kuralları (Windows'taki Claude hafızasından taşındı, 2026-11-25)

- **Limit:** Ibrahim Claude Pro planında. Ölçüm (2026-10-20): bir dolu 5 saatlik pencere ≈ haftalık limitin %20–25'i (bir hafta ≈ 4–5 dolu pencere); bir pencerede ~48 Opus alt ajanı (300'lük partiler) çalıştı. **Alt ajanları net onayı olmadan başlatma.** Çalışırken her biten parti için kısa durum yaz; "bitince durdur" derse yeni ajan başlatma. Kalite her şeyden önce.
- **Okumadan önce sayı tablosu:** bir API işaretleme koşusu bitince Claude incelemesine kendiliğinden başlama. Önce dil başına tablo (dil, işaretli anlam, kelime, oran, toplam) + tahmini yük (pencere) göster, onay gelince başla.
- **İnceleme için Codex yok** (2026-10-26): Ibrahim Codex'e güvenmiyor (öneri oranı %0,6, geçersiz alanlar, karışan kayıtlar). İnceleme işi için Codex talimatı/prompt önerme. Yöntem: Azure Sol (+ gerekirse Luna) işaretler, Claude son kontrolü yapar (karar 82). Codex'in ES klasörleri `build/codex_es_review_archive_2026-10-26/`; DE çeviri incelemesi (karar 77) Codex'le yapılmıştı ve uygulanmış durumda.
- **Ücretli işler** (Azure, OpenAI, DeepSeek) Ibrahim'in nihai onayıyla; flex tercih edilir, standart yalnız izinle.
- **Sol'un bilinen hataları** (Claude son kontrolünde düzeltilir):
  1. "Kadın biçimi ayrı madde olamaz" kuralını aşırı uyguluyor. Kural: en az bir ana dilde ayrı sözcüğü varsa kalır (actress, widow, witch, waitress); taban madde yoksa da kalır.
  2. Sözcük türü farklı diye örneğe uyan karşılığı siliyor (özellikle DE yön zarfları: herein→entrer, zurück→revenir; gern→aimer bien). Bunlar ikincil karşılık olarak geri konur. "Üç kelime sınırı"nı da yanlış sayıyor.
  3. Lemma yazımı bozuksa anlamı siliyor (tiresiz FR kelimeleri). Anlam başka maddede yoksa silinmez; lemma ayrıca düzeltilir.
- **İnceleme uygulama sırası:** `apply_veto.py` → `merge_agent_results` → `collect_review` (yan dil için `<yan> <hedef>`, ör. `en fr`) → yedek al → `apply-fixes` → `export` → `dbdiff` → gerekirse `puzzles --lang X` (`--force` yalnız onayla: bulmaca ID'leri değişir) → testler (`PYTHONIOENCODING=utf-8`) → commit (onayla).
- **Uygulama tarafında bekleyen veri notları:** `../vocbee-app/docs/content_cleanup_request.md` (küçük kaba ifadeler: DE "Mist", ES "mierda", EN "suck" → "ser una mierda"/"scheiße sein"; yayından sonraki ilk veri güncellemesinde blocklist'e) ve `../vocbee-app/docs/progress.md`'deki "vocbee-database için not" satırları (ör. sense 39155 amerindio TR tanımı "Atlas" büyük harfle).

## Mac'te (2026-11-25'ten itibaren)

- venv: `python3.14 -m venv .venv && source .venv/bin/activate && pip install -r requirements-multilang.txt`. Komutlar hep `.venv` ile (sistem Python'unda zeyrek yok, karar 90). Aşağıdaki Windows komutları (`.venv\Scripts\activate`) Mac'te `source .venv/bin/activate`.
- `build/` zip'le olduğu gibi geldi (~79 GB). Temizlik Ibrahim isteyince ve aşağıdaki plana göre yapılır (bkz. "build/ temizliği").
- Kuruldu 2026-11-26: `.venv` Python 3.14.10, testler `PYTHONIOENCODING=utf-8 .venv/bin/python -m unittest discover -s tests` → 215/215 (FakeProvider; çıktıdaki "maliyet" sahte, ağ yok). `tools/publish_to_app.py --help` desteklemiyor (ilk argümanı uygulama yolu sayar).
- **İndirilmiş kaynak dosyalara satır sonu dönüşümü yapma:** `data/raw/cefrj/cefrj-vocabulary-profile-1.5.csv`'nin `SOURCE.json` sha256'sı özgün CRLF baytlarına ait; Mac'te LF'ye çevrilince `test_real_cefrj_file` kırıldı, CRLF'ye geri çevrildi. Kalıcı çözüm (öneri, onayla): `.gitattributes`'a `data/raw/** -text`.

### build/ temizliği (Ibrahim "temizle" derse; liste 2026-11-25'te Windows'ta çıkarıldı)

**Asla silinmez (canlı):** `pipeline_v2.db`, `pipeline_de.db`, `pipeline_es.db`, `pipeline_fr.db`, `pipeline_tr.db` (LLM yanıtları ve önbellek; kaybolursa işler yeniden ödenir), `azure_review.db` (Azure harcama kaydı), `deepseek_review.db`, `pipeline.db` (eski pilot, kural 3), `codex_es_review_archive_2026-10-26/` (karar gereği arşiv), `logs/`.
**Kalan son yedek (silinmez):** her DB'nin en yeni kopyası `*_before_api_sense_review_2026-11-08.db` (`pipeline_v2`, `pipeline_de/es/fr/tr`, `content`) ve `id_registry_before_api_sense_review_2026-11-08.tsv`. Veri incelemesi 2026-11-12'de bitti (Ibrahim), bu yedekler son uygulanmış halden hemen öncesi.
**Silme adayı (~70 GB):**
- `pipeline_*.backup_before_*_2026-10-*.db` (Ekim yedekleri; DB başına 6–9 adet, her biri 0,7–1,4 GB)
- `*_before_sense_review_pilot_2026-11-08.db` (api_sense_review yedeğinden bir adım eski)
- `content_before_*.db` (api_sense_review olanı hariç) ve eski sürüm kopyaları `content_2.0.0-en-tr.db`, `content_2.1.0-dev_*.db`, `content_2.2.0-dev_*.db` (yayımlanmış sürümler ayrıca uygulama git geçmişinde `.gz` olarak var)
- Klasörler: `backups/` (6,5 GB), `readiness_backup_2026-10-30/` (6,1 GB), `sense_review_preflight/` (6,2 GB), geçici klasörler `tmp_native_apply/`, `tmp_native_b05/`, `test_tmp_b02/`, `sense_pilot_tmp/`, `codex_test_tmp/`, `dryrun/`, `__pycache__/`
- Küçükler (isteğe bağlı, birkaç MB): `puzzle_repair_*`, `puzzle_bonus_refresh_backup/`, `api_sense_review_prep_*`, `sense_sheet_preview/`, kökteki `*.log`, `finalize_*.py` / `native_*.py` tek seferlik betikler
**Yöntem:** önce `ls -la` + `du -sh` ile güncel listeyi ve boyutları tablo halinde Ibrahim'e göster → onay → **dosya adlarını tek tek yazarak** sil (değişkenden yol kurma, `rm -rf build/*` gibi geniş kalıp yok) → canlı DB'lerin açıldığını doğrula (`python tools/sql.py build/pipeline_v2.db "select count(*) from sqlite_master"` her biri için) → testler (`python -m unittest discover -s tests`). İstersen önce harici diske arşiv.
**2026-12-06 temizliği (Ibrahim onayladı):** yukarıdaki "Silme adayı" listesi (70 öğe, ~65 GB) + `dist/content_dev.db`, **silindi** (Ibrahim kökteki tek seferlik `cleanup_2026-12-06.command` betiğini çalıştırdı; betik sonra silindi). Klasör 89 GB → 17 GB (`build/` 13 GB). Öncesi ve sonrası: canlı DB'ler (`build/pipeline.db`, `pipeline_{de,es,fr,tr,v2}.db`, `azure_review.db`, `deepseek_review.db`, `dist/content.db`) `quick_check` ok, testler 215/215. Yeni dil (ör. İtalyanca) bu dosyaların hiçbirine ihtiyaç duymaz: canlı `pipeline_*.db` (LLM önbelleği, kavramlar), `data/` (kaynaklar, `id_registry.tsv`), `languages/*.yaml`, kod ve `docs/pipeline_guide.md` §10 yeter.
**Sonraki temizlik adayları (Ibrahim "şimdilik kalsın", 2026-12-06):**
- `build/*_before_api_sense_review_2026-11-08.*` (7 dosya, ~6,3 GB): Kasım anlam incelemesinden hemen önceki son yedek. Yalnız o incelemeyi geri almak için gerekir; inceleme bitti ve onaylandı (2026-11-12). Önce harici diske/iCloud'a taşınabilir.
- Kökteki `review_work_*` ve `native_work/` klasörleri (~1,1 GB, git'te yok): geçmiş inceleme paketleri; sonuçlar DB'ye işlendi, kararlar `reports/` ve `docs/findings/`'te (git).
- `build/` kökündeki eski loglar ve tek seferlik betikler (`finalize_*.py`, `native_*.py`, `*.log`, ~0,1 GB) ve `puzzle_repair_*` klasörleri.
- `reports/api_sense_review_2026-11-08/scripts/*.py` Windows yolları içeriyor; tekrar kullanılacaksa yol düzeltilir.
- Açık iş: yok (2026-11-09'dan beri bekleyen ücretli koşu ya da inceleme yok). Uygulama tarafı yeni veri isterse `../vocbee-app/docs/tasklist.md` #6.

## Değişmez kurallar

1. **`.env` dosyasını asla okuma, yazdırma, loglama, commit etme.** Anahtarlar (`OPENAI_API_KEY`, `DEEPSEEK_API_KEY`) kod tarafından ortamdan alınır. `.claude/settings.json` bunu zaten engelliyor.
2. **Ücretli komutlar** (`python -m wabeely run ...`, `python -m wabeely smoke`) yalnızca kullanıcı onayıyla çalışır. Önce `run ... --estimate-only` ile tahmini göster. `--yes` sadece kullanıcı açıkça isterse.
3. **`build/pipeline_v2.db` silinmez ve git'e girmez.** Tüm LLM yanıtları ve önbellek orada (~500 MB); kaybolursa aynı işler tekrar ödenir. `build/pipeline.db` eski pilot DB'si; dokunma.
4. **Prompt dosyaları değiştirilmez.** Yeni sürüm aç (`prompts/<ad>.v<N+1>.md`), `config.yaml → prompts`'u güncelle, `docs/decisions.md`'ye karar ekle. Prompt örnekleri pilot listesinde olmayan kelimelerden seçilir.
5. **Kararlar** `docs/decisions.md`'ye numaralı eklenir (şu an 120). Pilot/ölçek bulguları `docs/findings/` altına yazılır.
6. **Her kod değişikliğinden sonra testler:** `python -m unittest discover -s tests` (API çağırmaz). Komutlar `.venv` ile çalışır: sistem Python'unda zeyrek yok, Türkçe kontroller bozulur (karar 90).
7. **`run --redo` sonrası Claude düzeltmeleri yeniden uygulanır:** `apply-fixes` ile `reports/claude_fixes.jsonl`, `claude_fixes_queue.jsonl`, `claude_fixes_final.jsonl` sırayla, sonra `export`.
8. **Paralel ajan / büyük inceleme işleri** kullanım limitini hızla tüketir; kullanıcıya kalan işi yüzde olarak söyleyip onay al.
9. Commit'ler anlamlı adımlarla; push'u kullanıcı ister.

## Nereye bakmalı

| Konu | Dosya |
|---|---|
| **Yeni oturum: önce aşağıdaki "Güncel durum" bölümünü oku** | sonra `docs/findings/2026-11-09_api_sense_review_full.md` ve `docs/decisions.md` 117–119; daha eski durum `docs/handoff_2026-10-31.md` (tarihsel) |
| Azure harcaması (güncel toplam) | `build/azure_review.db` → `python tools/sql.py build/azure_review.db "select round(sum(cost_usd),4) from calls where ok=1"` (bütçe $200) |
| Pipeline uçtan uca (komutlar, pilot yöntemi, doğrulama, Claude incelemesi) | `docs/pipeline_guide.md` |
| **Yeni dil ekleme** ("X dilini ekleyelim" → önce bunu oku, sonra plan) | `docs/new_language_guide.md` |
| **ANA GÖREV: 5 dilli son veritabanı (A1–C1, ticari kaynaklar)** | `docs/task_full_multilang_db.md` (ilerleme: `docs/progress_multilang.md`) |
| **A1 çok dilli plan (sıradaki iş)** | `docs/plan_a1_multilang.md` |
| Tüm kararlar ve gerekçeleri | `docs/decisions.md` |
| Pilot / ölçek / inceleme / maliyet / bulmaca bulguları | `docs/findings/` |
| Ayarlar (modeller, fiyatlar, prompt sürümleri, export) | `config.yaml` |
| Dil kuralları | `languages/<dil>.yaml` |
| Analiz ve inceleme yardımcıları | `tools/` (sql.py, dump/diff, replay_offline, review batch/collect) |
| Yeni dil kaynakları (indir, sıklık, köprü) | `tools/fetch_sources.py`, `tools/build_freq_tatoeba.py`, `tools/bridge_candidates.py`, `tools/reduce_wiktextract.py`; ek paketler `requirements-multilang.txt` |
| Bulmaca prototipleri ve son tahmin | `puzzle_investigate/` |
| İlk brief (tarihsel) | `docs/original_brief.md` |

## Son iş: uygulama kopyası filtresi (2026-11-12, karar 120)

54 uygunsuz anlam (tecavüz, açık cinsel, sert uyuşturucu, kaba söz) yalnız uygulama kopyasından çıkarıldı (`data/app_blocklist.csv`); 35 kelime, 1 bulmaca gitti. Kullanılmayan sütun ve indeksler atıldı. Uygulamaya 2.3.1-dev yayımlandı. Not: `reports/app_content_filter/NOTE_FOR_APP.md`.

## Güncel durum: tam API anlam incelemesi (2026-11-09, karar 119)

Bütün DB (66.783 anlam) Sol medium v5 ∪ Luna high v5 ile flex'te tarandı ($22,11; Azure kayıtlı ≈ $149,2 / $200). 1.360 işaretli anlamı Claude okudu: 655 anlam düzeltildi, 705 değişmedi; karar 116 kalanından 11 anlam eklendi. Toplam 666 anlamda 1.017 alan + 932 native_ok uygulandı, ret 0; export ve doğrulama temiz, ID'ler ve bulmacalar korundu. Bulgu: `docs/findings/2026-11-09_api_sense_review_full.md`; Excel: `reports/api_sense_review_2026-11-08/karar_tablosu_api_inceleme.xlsx` ve `changes.xlsx`. Yedekler `build/*_before_api_sense_review_2026-11-08.*`.

- **Durum (2026-11-09):** Pipeline DB'leri ve `dist/content.db` güncel; 212 test geçti; commit `bd9d3fe` push edildi; `publish_to_app.py` çalıştı (uygulamaya 109,6 MB inceltilmiş kopya). **Uygulama tarafında bekleyen:** `dart run tool/pack_content_db.dart` + uygulama commit'i (kullanıcı yapar).
- **Azure:** kayıtlı toplam $149,20 / $200 → kalan ≈ $50,80 (2026-11-08: pilot $4,22 + tam koşu $22,11). Kayıt yerel çağrı günlüğüdür; Azure portalındaki fatura küçük farklar gösterebilir.
- **Nerede ne var:**
  - Tam koşu paketleri ve model çıktıları: `review_work_packets/full_2026-11-08/<dil>/` (`entries.json`, `index.json`, `results_sol_medium_v5/`, `results_luna_high_v5/`; git'te değil).
  - Claude kararları: `reports/api_sense_review_2026-11-08/decisions/<dil>.txt` (`N|no|gerekçe` / `N|fix|alan|yeni|alternatifler|form|gerekçe`; N = o dilin işaretli anlam sırası), düzeltmeler `claude_api_review_<dil>.jsonl`, birleşik `claude_api_review_all.jsonl`.
  - Uygulama kanıtı: aynı klasörde `preflight.json`, `<dil>_apply.jsonl`, `application_audit.json`, `export_verification.json`, `backup_manifest.json`, `tests.log`.
  - Karar yardımcı betikleri: `reports/api_sense_review_2026-11-08/scripts/` (`flaglist.py` işaretleri listeler, `dec2jsonl.py` kararları jsonl'e çevirir, `make_excel.py` karar tablosunu üretir).
  - Prompt: `sense_packet_review.v5` (Sol medium + Luna high), araç `tools/review/azure_review.py`, toplayıcı `tools/review/collect_sense_review.py` (`--prepare` kopya DB'de ön kontrol, `--excel` changes.xlsx), doğrulama `tools/review/verify_sense_review.py`.
- **Sonraki iş:** kullanıcı belirlemedi. Bekleyen bir ücretli koşu ya da açık inceleme yok. Bilinçli olarak bırakılan yapısal konular (do/it/to/il karşılıkları, maître, mariage, ciseau başlığı, örnekte türetilmiş biçimler) bulgu raporunda yazılı.

## Önceki inceleme (2026-11-08, karar 117)

1.000 anlamlık ücretsiz anlam-paketi pilotu tamamlandı: EN/DE/TR/ES/FR 200'er anlam, 11 hatalı anlam (%1,1), 19 alan düzeltmesi. Ayrı 10/10 bilinen tohumda 22 alan; toplam 41 alan yedekli uygulandı, 33 bağlı native kontrolü doğrulandı. Bekleyen/red 0. Export temiz; 66.783 anlam, 267.132 native çift, bütün ID'ler ve 18.651 bulmaca korundu; 210 test geçti. Tam tarama/publish/push yok. Yaklaşık Codex okuma tahmini 10 saat; flex API senaryosu Luna $5,08 + yalnız işaretlilere Sol $1,17, %15 tekrar payıyla $7,18 (gerçek Luna işaret oranı henüz ölçülmedi). Azure kayıtlı toplam $122,8736. Sonuç ve Excel: `docs/findings/sense_packet_review_pilot_2026-11-08.md`, `reports/sense_packet_review_pilot_2026-11-08/changes.xlsx`. Yeni prompt `sense_packet_review.v1` immutable; paket builder ve toplayıcı API ile ortak. Sonraki adım tam tarama yöntemini kullanıcının seçmesi; ücretli koşu için ayrı onay gerekir. Önceki %1'deki 21 küçük öneri bu dar hata pilotunda uygulanmadı.

## V8 üretimi ve önceki durum (2026-10-31)

V8 native üretimi ve 5.899 zorunlu insan incelemesi tamamlandı; düzeltmeler beş pipeline DB'ye uygulandı, dist/content.db güncel. 66.783 anlam ×4 =267.132 çift; tüm native tanım/boşluklar mevcut, ID'ler ve 18.651 bulmaca korunmuş, 204 test geçmiş. V9 üretimi yok. Sonraki önerilen sıra: güncel uygulanmış V8'in işaretsiz havuzundan yaklaşık %10 insan incelemesi → native alanları da taşıyan reviewer hazırlığı/pilot/tahmin → tam API review → insan kararı/düzeltmeler → son kontroller ve uygulama. Örneklem veya yeni API koşusu başlamadı. Mevcut eski reviewer native tanım/örnekleri yüklemiyor; hazırlıksız çalıştırma. Güncel devir/plan yukarıdaki dosyalarda; tarihsel durumlar aşağıdadır.

## Tarihsel durum (2026-10-26; o tarihteki ayrıntı `docs/handoff_2026-10-26.md`)

- **TR→EN tamam:** content.db 1.0.0-en-tr — 6.682 kelime, 11.132 anlam (A1–B2), 20.417 çeviri, 33.396 ipucu. Toplam API maliyeti $10,99. Tüm anlamlar Claude ile incelendi (1.220 düzeltme).
- **content.db 2.0.0-en-tr (2026-10-18, karar 65–66):** tek dosya, TR↔EN A1–C1 — EN hedef 13.567 anlam / 1.227 bulmaca, TR hedef 12.263 anlam / 1.614 bulmaca; tüm yeni anlamlar Claude ile incelendi (TR 1.627 + kuyruk, EN 261 düzeltme). Uygulamaya kopyalama kullanıcıda (`python tools/publish_to_app.py`). DE/ES/FR sonra.
- **content.db 2.1.0-dev (2026-10-20, karar 67–72):** EN, TR ve DE hedef; 6 çift (EN↔TR, EN↔DE, TR↔DE), A1–C1. DE 11.592 anlam; Almanca anlamlar ve Almanca çeviriler Claude ile incelendi. Bulmacalar yeni kurallarla (çark 9 harfe kadar): EN 4.162, TR 3.991, DE 2.889. Uygulamaya almadan önce uygulamada 8–9 harflik çark gerekiyor.
- **content.db 2.2.0-dev (2026-10-26, karar 77–78):** DE çevirilerinin tam incelemesi bitti (Codex, karar 77). ES eklendi: EN, TR, DE ve ES her yönde 12 çift; ES 13.300 anlam ve 3.880 bulmaca, API maliyeti $21,61. ES'nin Claude incelemesi bekliyor. Sıradaki dil FR.
- **content.db 2.3.0-dev (2026-10-27, karar 80):** FR eklendi. 5 dil hem hedef hem ana dil, 20 çift. FR 12.411 anlam ve 3.857 bulmaca, API maliyeti ~$25,6. Azure Sol + Claude son kontrolü (karar 82): DE, ES ve FR bitti (karar 83, 86, 87).
- **ES incelemesi bitti (2026-10-29, karar 86):** Sol $17,28; Claude 77 veto/düzeltme (kadın biçimi kuralı aşırı uygulanmıştı: ella, hija, abuela… kaldı); %5 denetimde kaba hata 0. 181 ES anlamı çıktı, ES bulmacaları 3.842. Bulgu: `docs/findings/azure_es_full_2026-10-29.md`.
- **FR incelemesi bitti (2026-10-29, karar 87):** Sol $21,91; Claude 105 veto/düzeltme; %5 denetimde kaba hata 0. 198 FR anlamı çıktı, FR bulmacaları 3.808. Lemma düzeltmesi (karar 88) ve inceleme kuyruğu (karar 89) bitti: FR 12.324 anlam, bulmaca 3.786. ES kuyruğu da kapandı (ES 13.178 anlam); eksik 59 ES→FR karşılığı da üretildi ($0,02). Azure toplam $48,60 / $200. Bulgu: `docs/findings/azure_fr_full_2026-10-29.md`.
- **2026-10-28 (karar 82–83):** İncelemeler artık Azure GPT-6.1 Sol ile (`tools/review/azure_review.py`, flex), son kontrol Claude'da. DE'nin kalan kısmı (Codex'in kapsamı) bitti: 328 Almanca karşılık düzeldi. Azure toplam $8,86 / $200.
- **Sırada:**
  1. ~~Bulmaca dengesi~~ ve **bulmaca aşaması tamam (karar 59, 2026-10-17):** `python -m wabeely puzzles` → `data/puzzles/en.json` (kalıcı) → content.db 1.1.0-en-tr, 1.182 bulmaca. Müfredat (`curriculum`) henüz yok; eşleştirme turlarını uygulama seçiyor.
  3. **A1 geliştirme fazı (karar 57):** EN, TR, DE, ES, FR her biri ana dil + hedef dil; TR→EN A1–B2 kalır, diğer 19 çift sadece A1. **Uygulama önce, veri en son.** Adım adım plan: `docs/plan_a1_multilang.md` (D0 test veritabanı → D1–D4 çok hedefli pipeline, dil profilleri, prompt sürümleri, morfoloji → D5 A1 listeleri → D6–D8 ücretli üretim ~$12). Kaynaklar: `python tools/fetch_sources.py a1` (DEV ONLY listeler) ve `docs/findings/multilang_sources_2026-10-15.md`. **Güncel (2026-10-17): kapsam tüm çiftlerde A1–C1 ve ticari kaynaklar → `docs/task_full_multilang_db.md`.**

## Hızlı komutlar

```bash
.venv\Scripts\activate
python -m unittest discover -s tests
python -m wabeely report
python -m wabeely export                     # → dist/content.db (data/puzzles/*.json da içine yazılır)
python -m wabeely puzzles                    # bulmacalar: dondurulmuş dosyayı yaz (--force: yeniden üret, ID'ler değişir)
python tools/sql.py dist/content.db "SELECT cefr, count(*) FROM senses GROUP BY 1"
python puzzle_investigate/estimate_from_content_db.py
python tools/publish_to_app.py              # dist/content.db → ../vocbee-app/assets/db/ (inceltilmiş kopya, karar 99)
python tools/make_dev_fixture.py && python tools/publish_to_app.py --dev   # çok dilli test DB'si (karar 57)
```

**Uygulama kopyası kuralı (karar 120):** `publish_to_app.py` yeni bir tablo, sütun ya da indeks atacaksa önce vocbee-app'in onu okumadığını doğrula (`vocbee-app/test/data/content_schema_test.dart`, `lib/data/content/*.dart`). Uygulama yeni bir veri okumaya başlarsa script'teki `DROP_*` listeleri güncellenir. Uygunsuz içerik filtresi `data/app_blocklist.csv`'de; yalnız uygulama kopyasına uygulanır, ana DB'ye dokunmaz. Yeni satır eklemek için `python tools/app_content_scan.py` aday çıkarır, karar kullanıcınındır.

content.db değişince uygulamaya: `python tools/publish_to_app.py` (varsayılan `../vocbee-app`). Kullanıcı "publish to app" derse yalnız bu çalışır; uygulama koduna dokunulmaz. Kopya inceltilir: yalnız uygulamanın okuduğu tablo ve sütunlar gider, `hints` / `hint_types` / `concepts` gitmez (karar 99; tam liste `docs/pipeline_guide.md` §3 "Uygulamaya yayın"). `.gz` paketleme (`dart run tool/pack_content_db.dart`) ve commit uygulama tarafında.
