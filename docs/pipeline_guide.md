# Wabeely içerik pipeline'ı — uçtan uca rehber

> TR→EN veritabanı bu yöntemle üretildi (2026-09-26 → 2026-10-12). Bu rehberi okuyan Claude oturumu aynı desteği verebilmeli: hangi komutun ne zaman çalışacağı, çıktıların incelenmesi, sorunların kod/prompt düzeltmesiyle giderilmesi, son verinin Claude ajanlarıyla tek tek gözden geçirilmesi.
> Aynı yöntem yeni dil çiftleri (DE/ES/FR hedef ya da ana dil) için de kullanılacak.
> Kullanıcı: İbrahim. Cevaplar Türkçe, kısa ve somut olmalı. Uygulamanın veri sözleşmesi `vocbee-app` reposunda `docs/content_db.md`.
> 2026-10-14: çalışma Cowork'ten yerel Claude Code'a taşındı. Komutları artık Claude Code, kullanıcının onayıyla yerelde çalıştırabilir.

---

## 0. Değişmez kurallar (önce bunları oku)

1. **API anahtarları** repo kökündeki `.env` dosyasında durur (`OPENAI_API_KEY`, `DEEPSEEK_API_KEY`).
   - `.env` asla okunmaz, yazdırılmaz, loglanmaz, commit edilmez.
   - Kod anahtarı `api_key_env` üzerinden ortamdan alır. `smoke` komutu anahtarın varlığını gösterir, değerini göstermez.
2. **Ücretli API çağrıları (`run`, `smoke`) yalnızca kullanıcının açık onayıyla çalışır.**
   - Önce `run ... --estimate-only` ile tahmin gösterilir, onay alınır.
   - `.claude/settings.json` bu komutlar için her seferinde onay ister.
   - `--yes` sadece kullanıcı açıkça isterse kullanılır.
3. **`build/pipeline.db`** eski (pilot 1–2) veritabanıdır. Dokunulmaz; kod da açmayı reddeder. Çalışma veritabanı `build/pipeline_v2.db`.
4. **Prompt dosyaları değiştirilmez.** Değişiklik gerekiyorsa yeni sürüm dosyası yazılır (`prompts/<ad>.v<N+1>.md`), `config.yaml → prompts` güncellenir, `decisions.md`'ye karar eklenir.
   - Sebep: önbellek anahtarı prompt kimliğini içerir. Eski sonuçlar izlenebilir kalır.
5. **Kararlar `docs/decisions.md`'ye numaralı yazılır** (şu an 55. karara kadar). Pilot/ölçek bulguları `docs/findings/` altına yazılır.
6. **Paralel Claude ajanları** (Workflow / subagent) kullanım limitini hızla tüketir. Kullanıcının açık onayı olmadan başlatılmaz.
7. **Prompt'lardaki örnekler test setinde olmayan kelimelerden seçilir.** Yoksa pilot ölçümü şişer.
   - Pilot listesi: `data/pilot/pilot_words_v1.txt`.
   - Kullanılmış örnek kelimeler: wash, flatten, strap, coat, aunt, classroom, Buddhism.

---

## 1. Repo ve ortam

- **Ortam:** Windows, repo kökünde venv `.venv`. GitHub reposu: `vocbee-database` (private).
- **Kurulum:**
  ```bash
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements.txt
  ```
- **Testler:** `python -m unittest discover -s tests` (98 test). Testler sahte provider kullanır, API çağırmaz.
  - Her kod değişikliğinden sonra çalıştırılır.
- **Klasör düzeni:**

  ```
  config.yaml            tüm ayarlar (modeller, fiyatlar, prompt sürümleri, limitler, export)
  languages/en.yaml      hedef dil kuralları: alfabe, ABD yazımı, blocked_forms, content_skip [a, an, the],
                         definition.verb_prefix "to "
  languages/tr.yaml      ana dil kuralları (Türkçe harfler, büyük/küçük harf)
  data/raw/<kaynak>/     ham kelime listeleri + SOURCE.json (url, commit, sha256, lisans)
  data/id_registry.tsv   kalıcı ID'ler (git'e girer; ID asla değişmez/yeniden kullanılmaz)
  data/pilot/pilot_words_v1.txt   92 pilot kelime (bank, light, match, right, plate, late...)
  prompts/<ad>.vN.md     değişmez prompt sürümleri
  wabeely/
    cli.py               komutlar
    ingest.py, sources/  aşama 1
    stages/senses.py     aşama 2 (anlamlar)
    stages/content.py    aşama 3 (tanım, örnek, çeviri)
    stages/run.py        seçim, paralel çalıştırma, tahmin, --redo
    llm/gateway.py       önbellek, retry, bütçe, maliyet kaydı
    llm/providers.py     HTTP provider, fiyat (DeepSeek indirimli saat), FakeProvider
    llm/schemas.py       JSON şemaları + REPAIRS (bilinen model kaymalarının onarımı)
    checks.py            deterministik kontroller
    morph/en.py          İngilizce çekimler (kelime ailesi, cloze)
    fixes.py             apply-fixes
    review.py            inceleme kuyruğu CSV
    report.py, export.py
  tools/                 inceleme/analiz yardımcıları (bölüm 7–8)
  puzzle_investigate/    bulmaca fizibilite prototipleri (grid motoru burada; bulmaca aşamasına taşınacak)
  docs/                  decisions.md, bu rehber, findings/, original_brief.md
  reports/               claude_fixes*.jsonl + review_queue_decisions_*.csv (git'e girer);
                         report.txt, check_50_senses.csv (üretilir, git'e girmez)
  --- git'e GİRMEZ, sadece yerelde ---
  .env                   API anahtarları
  build/pipeline_v2.db   çalışma veritabanı (~494 MB; tüm LLM çağrıları ve önbellek burada) — AYRICA YEDEKLE
  build/pipeline.db      eski pilot 1–2 DB'si (sadece puzzle_investigate eski scriptleri okur)
  dist/content.db        export çıktısı → vocbee-app/assets/db/content.db'ye kopyalanır
  review/                `wabeely review` CSV'leri (geçici)
  ```

---

## 2. Mimari: veri nasıl üretiliyor

### Modeller (`config.yaml → providers`)

| Rol | Model | Ayar | Fiyat $/1M (giriş / önbellekli / çıkış) |
|---|---|---|---|
| A | DeepSeek `deepseek-flash` | thinking kapalı, temperature 0.2, `json_object` (şema yerelde doğrulanır) | 0.30 / 0.006 / 1.20 (indirimli saatte yarısı) |
| B | OpenAI `gpt-6-luna` | `reasoning_effort: low`, `json_schema` strict | 0.10 / 0.01 / 0.50 |
| Hakem | OpenAI `gpt-6-luna` | `reasoning_effort: high` | aynı |

- **DeepSeek indirimli saatler:** hafta sonu tamamı. Hafta içi 01:00–04:00 ve 06:00–10:00 UTC dışı.
  - Bu saatler config'deki `offpeak.peak_utc` alanında. Kullanıcı "şimdi indirimli mi?" diye sorarsa UTC saati ve günü kontrol et.
- **Çift doğrulama:** her iş A ve B'ye ayrı ayrı yaptırılır, sonra karşılaştırılır. Uyuşmazlıkta hakem karar verir. Hakem de çözemezse kayıt `review_queue`'ya düşer.
- **Kabul eşiği:** uyuşma ≥ %85 (`acceptance.min_agreement`). CEFR'de ±1 seviye fark ve çeviride karşılıklı kabul "uyuşma" sayılır.

### Gateway (`wabeely/llm/gateway.py`)

- **Önbellek anahtarı:** `sha256(provider + model + prompt.id + istek gövdesi)`.
  - Aynı çağrı ikinci kez ödenmez.
  - `--redo` sonrası değişmemiş çağrılar da önbellekten gelir.
- **Kayıt:** her çağrı `llm_calls` tablosuna yazılır (istek, yanıt, token, maliyet, hata).
- **Hata yönetimi:**
  - Retry: `llm.max_retries: 5`, exponential backoff. 429 gelirse bekleyip tekrar dener.
  - Model JSON'u bozarsa: `REPAIRS` önce onarır, sonra şema doğrulaması yapılır, olmazsa retry.
- **Bütçe:** `run.max_cost_usd` (tam çalıştırmada 15) aşılınca `BudgetExceeded` ile durur. Tekrar `run` (`--redo` olmadan) kalan işten devam eder.

### Aşamalar

1. **ingest (API yok):** CEFR-J 1.5 (A1–B2) ve Openjam (sadece C1, `reject_inflections`) okunur → `words` / `lexemes`.
   - Kısaltmalar, özel isimler, `non_alpha`, `blocked_forms` elenir.
   - 3–7 harf dışındaki kelimeler sözlükte kalır, sadece `game_length_ok=0` olur.
   - ABD yazımı lemma olur (`spelling_variant: first`).
2. **senses (kelime başına):**
   1. `senses_propose.v5`: A ve B, kelimenin tüm sözcük türleri için anlam önerir. Her anlam tr/de/es/fr karşılık parmak izi taşır.
   2. `senses_merge.v2`: belirsiz eşleşmede tek bir OpenAI çağrısı.
   3. `senses_vote.v4`: A ve B her aday için keep, CEFR, game ve commonness oylar.
   4. `senses_arbiter.v1`: uyuşmazlıkta hakem.
   - **Oylamadan sonra parmak izi birleştirme:** iki anlam 4 dilin en az 3'ünde ortaksa VE bunlardan biri TR ise birleşir; yaygın olan kalır.
   - Kelime başına en fazla 4 anlam. Commonness eşitse düşük CEFR kalır.
   - `content_skip` kelimeleri (a, an, the) API'siz `unsuitable` olur.
3. **content (anlam başına):**
   1. `content_generate.v3`: tanım ve örnek üretilir.
   2. Deterministik kontroller (bölüm 6). Hata varsa en fazla 2 kez geri bildirimle yeniden ürettirilir.
   3. `content_audit.v3`: diğer model denetler.
   4. `content_arbiter.v3`: denetimden kalırsa hakem.
4. **Çeviri (örnekten SONRA):**
   1. `translate.v3`: çevirmen örnek cümleyi ve kardeş anlamları görür. Önce anlamın genel sözlük karşılığı aranır, sonra cümleye uyum kontrol edilir.
   2. `translate_check.v4`: çapraz kontrol.
   3. `translate_arbiter.v3`: uyuşmazlıkta hakem.
   - **Alternatifler:** iki çevirmen de önerdiyse tutulur, ya da hakem önerdi ve en az bir çevirmen de önerdiyse. En fazla 3 alternatif.
   - Yazım varyantları (siluet/silüet) alternatif sayılmaz.
5. **export:** onaylı anlamlar `dist/content.db`'ye yazılır (content schema v2).
   - Filtreler: `export.levels: [A1, A2, B1, B2]` (C1 gizli) ve `distinct_primaries: false`.
   - Kalıcı ID'ler `data/id_registry.tsv`'den gelir.
   - İpuçları üretilir: definition, translation, cloze. Cevabı ele veren ipucu `gives_away=1` olur.

---

## 3. Komutlar — üretimde izlenen sıra

Komutlar repo kökünde, venv aktifken çalışır. Ücretli olanlar (`smoke`, `run`) kullanıcı onayıyla.

| # | Komut | Ne zaman | Maliyet |
|---|---|---|---|
| 1 | `python -m wabeely ingest` | ilk kurulumda / kaynak değişince | $0 |
| 2 | `python -m wabeely smoke` | anahtar, model adı ya da parametre değişince | < $0.01 |
| 3 | `python -m wabeely run --pilot --estimate-only` | pilot öncesi | $0 |
| 4 | `python -m wabeely run --pilot` | pilot (92 kelime) | ~$0.15 |
| 5 | `python -m wabeely run --pilot --redo` | prompt/kural değişikliğinden sonra aynı kelimeler | ~$0.1–0.2 |
| 6 | `python -m wabeely report` | her çalıştırmadan sonra | $0 |
| 7 | `python -m wabeely export` | inceleme için ve en sonda | $0 |
| 8 | `python -m wabeely run --limit 500 --redo` | pilotlar bitince ölçek testi (tabakalı 500 kelime) | ~$0.8 |
| 9 | `python -m wabeely run --redo` | TAM çalıştırma (tüm kelimeler, güncel prompt'lar) | gerçekleşen ~$10 |
| 10 | `python -m wabeely run` | bütçe sınırına takılınca ya da failed kelimeleri tekrar denemek için | kalan iş |
| 11 | `python -m wabeely review` → CSV doldur → `python -m wabeely review --import review\review_<ts>.csv` | inceleme kuyruğu boş değilse | $0 |
| 12 | `python -m wabeely apply-fixes reports\claude_fixes.jsonl` (+ `_queue`, `_final`) | Claude incelemesinden sonra | $0 |
| 13 | `python -m wabeely export` | son çıktı | $0 |

Notlar:

- **Tahmin bilerek muhafazakâr.** Tam çalıştırmada tahmin ~$28 gösterdi, gerçekleşen ~$10 oldu. Kullanıcıya bunu önceden söyle.
- **`run` idempotent.** Kesilirse tekrar çalıştırılır; sadece bitmemiş ya da failed işler yapılır.
- **`--redo`** seçili kelimelerin aşama 2–3 sonuçlarını silip yeniden üretir. Değişmeyen çağrılar önbellekten gelir.
  - `--redo` sonrası Claude düzeltmeleri yeniden uygulanmalı (karar 55): `apply-fixes` üç dosya sırayla, sonra `export`.
- **Tam çalıştırma:** `concurrency: 16` ile 429 sorunu yaşanmadı. Ne kadar sürdüğünü ölçmek için:
  ```bash
  python tools/sql.py build/pipeline_v2.db "SELECT min(created_at), max(created_at), count(*), round(sum(cost_usd),2) FROM llm_calls"
  ```
- **Bütçe durumu:** tam çalıştırma öncesinde DeepSeek'te ~$9,4, OpenAI'de ~$9,7 kredi vardı ve yetti.
  - Sağlayıcı bazında dağılım için yukarıdaki `llm_calls` sorgusunu `GROUP BY provider` ile çalıştır.
  - Yeni hedef dil için her sağlayıcıda ~$10 kredi bulunsun (bölüm 10).
- **Son durum (2026-10-14 doğrulandı):** üç düzeltme dosyası uygulandı, `export` yapıldı (who → "-en"). content.db 1.0.0-en-tr: 6.682 kelime, 11.132 anlam.

### Uygulamaya yayın: `python tools/publish_to_app.py` (karar 99)

Kullanıcı "publish to app" dediğinde yalnız bu komut çalışır. Ondan önce `export` güncel olmalı (`.venv` ile). Uygulama koduna dokunulmaz.

- `dist/content.db` **tam** kalır: inceleme araçları `concepts` ve `senses.sense_key` kullanır.
- Uygulamaya giden kopya (`../vocbee-app/assets/db/content.db`) **inceltilir**; bu kopyada yalnız uygulamanın okuduğu veri bulunur:

  | Gider | Kalır |
  |---|---|
  | `hints`, `hint_types` (uygulama ipuçlarını kendisi üretir) | `meta`, `languages`, `attributions`, `words` |
  | `concepts` | `senses`: sense_id, word_id, pos, cefr, **commonness** (bonus kelimeler, eşleştirme sırası), grammar, status |
  | `senses`: concept_id, sense_key, game_eligible | `definitions` (+ `gives_away`), hedef ve ana dil |
  | `puzzles.quality` | `examples` (+ `gives_away`, `highlights` = boşaltılan aralıklar "a-b;c-d"), hedef ve ana dil |
  | boş `example_translations`, `curricula`, `curriculum_items` | `translations` (+ `gives_away`, rank 1 = çeviri ipucu), `puzzles`, `puzzle_words`, `puzzle_bonus_words` |

- Sonra VACUUM çalışır, bütünlük ve yabancı anahtar kontrolü yapılır; sayılar tam kopyayla aynı olmalı. Kopya `meta.app_copy` sürümünü taşır; kural değişince (`SLIM_VERSION`) aynı export bile yeniden kopyalanır.
- 2026-10-29: 197,8 MB → 104,8 MB.
- **Uygulama tarafı:** ham dosya git dışında. Uygulama onu `dart run tool/pack_content_db.dart` ile `assets/db/content.db.gz` olarak paketler ve commit'ler. Bu, uygulama ajanının ya da kullanıcının işi.
- Uygulama yeni bir alan okumaya başlarsa ya da birini bırakırsa: `tools/publish_to_app.py` (`SENSES_KEEP`, `DROP_TABLES`, `SLIM_VERSION`), bu tablo ve `tests/test_publish_to_app.py` birlikte güncellenir.

---

## 4. Pilot metodolojisi (her prompt/kural değişikliğinde döngü)

Döngü şu:

```
kural/prompt değişikliği → test → run --pilot --redo → report → export → Claude incelemesi → karar
```

Bu döngü pilot 1'den 7'ye kadar sürdü, sonra 500 kelime ile ölçek testi ve 500 kelime ile v3 doğrulaması yapıldı.

### Her pilottan sonra kontrol edilenler

1. **`reports/report.txt`:**
   - Uyuşma oranları: `senses_keep`, `senses_cefr_near`, `senses_game`, `content_audit_first_pass`, `translation_accept_*`. Hepsi ≥ %85 olmalı. "EKSİK ÖLÇÜT" satırı, ölçütün eski prompt'larla üretildiğini gösterir.
   - Karar kaynakları: agreement / arbiter / review oranları.
   - Aşama durumları: failed ve pending 0 olmalı.
   - "Aynı kelimede aynı birincil karşılığa sahip anlam grubu" sayısı. Pilot 2'de 22 gruptu; azalmalı.
   - Açık inceleme kuyruğu ve toplam maliyet.
2. **`reports/check_50_senses.csv`:** rastgele 50 anlam. `;` ayraçlı, BOM'lu (Excel TR).
   - Claude her satırı okuyup `ok (e/h)` ve `note` sütunlarını doldurur ve hata oranını raporlar. Pilot 5'te 47/50, pilot 7'de birincil karşılıkta açık hata yoktu.
   - Kullanıcı da kendi işaretlerini koyabilir; "check_50'de sen incele" dediğinde bu yapılır.
3. **`dist/content.db`:** pilot export'u küçük olduğu için tamamı okunur. Kardeş anlamlar, tanımda kelime kökü, örnekte tanım tekrarı, Türkçe karşılığın cümleye uyumu kontrol edilir.
4. **Önceki pilotla fark:** `tools/dump_content.py` ile iki export'un dump'ı alınır, `tools/diff_dumps.py` ile her değişiklik iyi/kötü diye sınıflanır.
   - Bu yöntem `distinct_primaries`'in değişikliklerin ~%50'sini kötüleştirdiğini ortaya çıkardı: family aile → grup.
5. **Bulgular** `docs/findings/pilot_N_findings.md` olarak yazılır. Kullanıcı onayıyla karar `docs/decisions.md`'ye eklenir. Prompt değiştiyse yeni sürüm dosyası açılır, `config.yaml` güncellenir.

### Önbellekten API'siz deneme (`tools/replay_offline.py`)

Bir kod değişikliği (ör. alternatif filtreleme kuralı) mevcut LLM yanıtlarını nasıl etkiler, bunu $0'a görmek için kullanılır.

- **Ne yapar:**
  1. Pipeline DB'nin kopyasını (`build/replay/`) oluşturur.
  2. Sağlayıcıların yerine her çağrıda "boom" hatası veren sahte provider koyar. Sadece önbellekteki çağrılar çalışır.
  3. `run --redo` ve `export` çalıştırır.
- **Önbellekte olmayan çağrı gerektiren kelimeler** failed olur. Bunların listesi, değişikliğin yeni API çağrısı gerektirip gerektirmediğini gösterir.
- **Örnek:** karar 44'te hakem alternatiflerine iki model onayı şartı eklendi. Bu yöntemle denendi; birincil karşılıkların hiçbiri değişmedi, sadece "afedersin" ve "bakkaliye" alternatifleri düştü.
- **Kullanım:**
  ```bash
  python tools/replay_offline.py --pilot      # veya --limit 500
  python tools/dump_content.py dist/content.db old.json
  python tools/dump_content.py build/replay/content.db new.json
  python tools/diff_dumps.py old.json new.json
  ```
- Orijinal DB'ye dokunmaz. Prompt sürümü değiştiyse her şey önbellek dışı kalır, o durumda anlamsızdır.

---

## 5. Karşılaşılan sorunlar ve çözümleri (yeni dilde de beklenir)

| Belirti | Sebep | Çözüm (karar no) |
|---|---|---|
| Kelime failed: `translate_check` şema hatası, "better" alanında "müfettiş" | DeepSeek "own/proposed/equal" yerine çeviriyi yazıyor | `REPAIRS`: own/proposed ile aynıysa ona, değilse "equal" (46) |
| Kelime failed: `senses_vote` "unexpected key pos" (broken) | DeepSeek oylara fazladan anahtar ekliyor | `REPAIRS`: fazladan anahtarları at (55) |
| derby'nin tüm anlamları kayboldu | parmak izi birleştirme oylamadan önce yapılıyordu | birleştirme oylamadan sonra (31) |
| band (şerit) ile band (müzik) birleşti | DE/ES tesadüfi eşsesli | 4 dil, eşik 3 (32) |
| free müsait/özgür birleşti | DE/ES/FR aynı kelimeyi kullanıyor | TR ortaklığı şart: `fingerprint_required: [tr]` (36) |
| Karşılık sadece örneğe uyduruldu: cease "dinmek", band "yüzük" | translate.v2 cümleye fazla bağlı | translate.v3: önce anlam, sonra cümle (42) |
| Kardeş anlamlarda farklı karşılık zorlaması kötüleştirdi | export'ta distinct_primaries | kapatıldı (47) |
| Hakemin tek başına eklediği "afedersin" | hakem alternatifi onaysız | ≥1 çevirmen onayı şart (44) |
| siluet/silüet alternatif olarak geçti | yazım varyantı | `spelling_variant` filtresi (43) |
| Örnek tanımı tekrar ediyor; din cümleleri "hassas" diye kuyruğa düşüyor; hakem hatalı metni aynen döndürüyor | content v2 | content v3 (49) |
| "Workers bottle juice in sealed bottles" (iki boşluk) | kelime iki kez geçiyor | "tam bir kez" kontrolü (50) |
| undo → undid tanınmadı | ön ekli düzensiz fiil | `morph/en.py _VERB_PREFIXES` (50) |
| a/an/the için "belirli tanımlık" | sözlük dışı karşılık | `content_skip` (48) |
| C1 zayıf (Openjam, ~%30 özel isim) | kaynak kalitesi | `export.levels` ile gizlendi (54) |

**Genel ilke:** model kayması varsa önce `REPAIRS` ile onarılır. Şema ve prompt değişmediği için önbellek bozulmaz. Yeni bir onarım eklendiğinde `tests/` altına test yazılır.

---

## 6. Deterministik kontroller (`wabeely/checks.py`)

Üretilen içerik ve elle yapılan düzeltmeler aynı kontrollerden geçer:

- **Tanım:**
  - En fazla 15 kelime.
  - Kelimenin kendisi, çekimleri ya da aynı aileden bir kelime olamaz (caller → call). Kontrol `morph/en.py` ile yapılır.
  - Fiil tanımı "to" ile başlar (`check_definition_form`).
  - Küçük harfle başlar; export'ta sondaki nokta atılır.
- **Örnek:**
  - 5–12 kelime.
  - Kelime (çekimli olabilir) tam bir kez geçer ve cloze üretilebilir.
- **Tanım ve örnekte ABD yazımı:** kurallar `languages/en.yaml → spelling` altında.
- **Kardeş anlamlar:** tanım ya da örnekte Jaccard ≥ 0.6 ise yeniden yazdırılır.
- **Çeviri:**
  - Boş ya da uzun olamaz, Türkçe harfler kullanılır.
  - Alternatifler: tekrar ve yazım varyantı atılır, en fazla 3.

---

## 7. Tam çalıştırma sonrası doğrulama (Claude'un yaptığı kontroller)

### Veriye erişim

- Claude Code her şeyi yerelde doğrudan sorgular (`tools/sql.py`). `pipeline_v2.db` büyük; geniş sorgularda `LIMIT` kullan.

### Kontrol sorguları

```bash
# content.db
python tools/sql.py dist/content.db "PRAGMA integrity_check"
python tools/sql.py dist/content.db "PRAGMA foreign_key_check"
python tools/sql.py dist/content.db "SELECT cefr, count(*), sum(game_eligible) FROM senses GROUP BY cefr"
python tools/sql.py dist/content.db "SELECT count(*) FROM senses s WHERE NOT EXISTS (SELECT 1 FROM definitions d WHERE d.sense_id=s.sense_id) OR NOT EXISTS (SELECT 1 FROM examples e WHERE e.sense_id=s.sense_id AND rank=1) OR NOT EXISTS (SELECT 1 FROM translations t WHERE t.sense_id=s.sense_id AND rank=1)"   # eksik içerik → 0 olmalı
python tools/sql.py dist/content.db "SELECT hint_type, sum(gives_away) FROM hints GROUP BY 1"

# pipeline (kullanıcının bilgisayarında)
python tools/sql.py build/pipeline_v2.db "SELECT stage, status, count(*) FROM stage_status GROUP BY 1,2"
python tools/sql.py build/pipeline_v2.db "SELECT kind, status, count(*) FROM review_queue GROUP BY 1,2"
python tools/sql.py build/pipeline_v2.db "SELECT error, count(*) FROM stage_status WHERE status='failed' GROUP BY 1"
python tools/sql.py build/pipeline_v2.db "SELECT provider, round(sum(cost_usd),2) FROM llm_calls GROUP BY 1"
python tools/sql.py build/pipeline_v2.db "SELECT status, count(*) FROM manual_fixes GROUP BY 1"
```

- `export` çıktısındaki `content_summary.txt` de kontrol edilir:
  - atlanan anlamlar (`content_skip`, `level_excluded`);
  - `incomplete` sayısı 0 olmalı.

### Failed kayıtlar

1. `stage_status.error` okunur.
2. Model kaymasıysa `REPAIRS` + test eklenir.
3. Kullanıcı `python -m wabeely run` çalıştırır. Sadece failed olanlar yeniden denenir.

### İnceleme kuyruğu (`review_queue`)

Kuyruk boş değilse:

1. `python -m wabeely review` çalıştırılır → `review\review_<ts>.csv`.
2. Claude her satırı okur ve `decision` sütununu doldurur:
   - sense: `accept` (isteğe göre `cefr` / `game_eligible` ile) ya da `reject`;
   - translation: `accept` ya da `edit` + `translation`;
   - content: `accept` ya da `edit` + `definition` / `example`.
3. Silinmesi gereken anlamlar CSV'de boş bırakılır ve `drop_sense` düzeltmesi olarak ayrı JSONL'e yazılır (`reports/claude_fixes_queue.jsonl`).
4. Claude doldurduğu CSV'yi `review_<ts>_claude.csv` olarak kaydeder.
5. `review --import` ve `apply-fixes` çalıştırılır. Karar CSV'si kalıcı kayıt için `reports/review_queue_decisions_<tarih>.csv` olarak saklanır.

---

## 8. Claude incelemesi: tüm anlamların tek tek okunması

Kullanıcı tam veri setinin Claude tarafından baştan sona okunmasını istedi. Sadece uyuşmayanlar değil, hepsi okundu.

- **Sonuç:** 11.310 anlam, 76 parti. 1.258 düzeltme önerildi; ikinci kontrolde 1.177 kabul, 42 düzeltilerek kabul, 38 red.
- **Uygulanan: 1.220 düzeltme:**
  - çeviri 523, örnek 322, anlam silme 181, tanım 118, CEFR 76;
  - 403'ü hata, 817'si iyileştirme.

### Adımlar

1. **Parti dosyaları** (API yok):
   ```bash
   python tools/build_review_batches.py dist/content.db review_work/ --size 150 --native tr
   ```
   - Çıktı: `batches/batch_NNN.txt`, `entries.json`, `index.json`.
   - Yaklaşık 150 anlamlık partiler. Bir kelimenin anlamları asla bölünmez, böylece kardeş anlamlar birlikte görülür.
   - Satır biçimi:
     ```
     ## WORD: abandon
     [abandon:give_up] verb · B1 · game
       gloss: ...
       definition: ...
       example: ...
       tr: vazgeçmek   | alternatives: bırakmak / terk etmek
     ```
   - Çarka sığmayan kelimelerin başlığında `(too long/short for the puzzle wheel)` yazar.
2. **Kurallar:** `tools/review/RULES.md` (İngilizce).
   - Ne kontrol edilir: anlam (drop_sense), CEFR (sadece ≥2 seviye ya da bariz hata), tanım, örnek (+ `form_used`), Türkçe (birincil + 0–3 alternatifin tam listesi), game_eligible.
   - Ciddiyet: error / improvement.
   - "Sadece gerçek sorunları bildir, zevk meselesine dokunma; düzeltme oranı birkaç yüzde beklenir."
   - Yeni dil çiftinde bu dosyanın kopyası o dile uyarlanır (ana dil adı, yazım otoritesi: TDK yerine Duden/RAE/Académie vb., fiil mastarı kuralı).
3. **Workflow:** `tools/review/review_workflow.js` (2026-10-12'de Cowork'te Workflow aracıyla çalıştı). İçindeki `RULES` ve `DIR` yolları mutlak yola çevrilir.
   - Claude Code'da Workflow aracı varsa aynı script `script` olarak inline verilir.
   - Yoksa aynı mantık subagent'larla kurulur: parti başına bir inceleyici, düzeltme varsa bir doğrulayıcı; prompt'lar ve JSON şemaları script'teki gibi. Sonuçlar `results.json`'da toplanır (`[{batch, reviewed, fixes, decisions}]`).
   - `args` = parti adları listesi: `["batch_001", ...]`.
   - **pipeline:**
     - İnceleyici ajan partinin tamamını okur → `{batch, reviewed, fixes[]}`.
     - Düzeltme varsa şüpheci ikinci ajan aynı parti dosyasını TAMAMEN okuyarak her düzeltmeye `accept`, `amend` ya da `reject` der. "Şüphedeysen reddet."
   - Kullanıcı ikinci kontrolün tüm partiyi okumasını özellikle istedi ("tüm hepsini okusun"). Kısaltılmış (sadece ilgili kayıtları gösteren) doğrulama kullanılmaz.
   - **Oturum limiti** (5 saatlik pencere) dolarsa: `TaskStop` → limit yenilenince `resumeFromRunId` ile devam edilir. Biten ajanlar önbellekten gelir.
   - Başlamadan önce kullanıcıya kaç parti kaldığını ve yüzdeyi söyle, onay al.
4. **Toplama + deterministik kontrol:**
   ```bash
   python tools/collect_review.py results.json review_work/entries.json fixes_ok.jsonl fixes_bad.jsonl
   ```
   - `reject` atılır. `amend` değeri kullanılır. Her düzeltme `wabeely.fixes.check_fix` ile kontrol edilir.
   - `fixes_bad` boş olmalı. Değilse Claude elle düzeltir. Örnekler: yanlış anahtar `weekday` → `weekday:working_day`; doğrulanmamış tek düzeltme elle kabul edildi.
5. **Teslim:**
   - JSONL `reports/claude_fixes.jsonl` olarak commit edilir.
   - İnsan okuması için `reports/claude_fixes_summary.csv` (eski / yeni değer, gerekçe) de commit edilir.
6. **Uygulama:**
   ```bash
   python -m wabeely apply-fixes reports\claude_fixes.jsonl
   python -m wabeely apply-fixes reports\claude_fixes_queue.jsonl
   python -m wabeely apply-fixes reports\claude_fixes_final.jsonl
   python -m wabeely export
   ```
   - `apply-fixes` her düzeltmeyi tekrar kontrol eder ve `manual_fixes` tablosuna yazar (applied / rejected / skipped). `decided_by='claude_review'` olur.
   - İdempotenttir.
   - `drop_sense` anlamı ve tüm içeriğini siler. Silmeler en son uygulanır.
7. **İncelemeden sonra eklenen anlamlar** (kuyruk kararları, failed'dan dönen kelimeler) ayrıca okunur. Bu sürümde 32 anlamdı.

### Düzeltme JSONL biçimi (satır başına bir nesne)

```json
{"key": "<lemma>:<sense_key>", "field": "definition|example|translation|cefr|game_eligible|drop_sense",
 "new_value": "...", "form_used": "(example için, cümledeki biçim)", "alternatives": ["(translation için tam liste)"],
 "severity": "error|improvement", "reason": "...", "source": "claude_review"}
```

- **translation:** sadece alternatifler değişiyorsa `new_value` = mevcut birincil.
- **drop_sense:** `new_value` = `""`.
- **cefr:** C1 yapılırsa anlam export'ta gizlenir.

---

## 9. Yeni oturumun ilk adımı

1. `docs/decisions.md` ve `docs/findings/` altındaki ilgili notları oku (özellikle `claude_review_findings.md`, `cost_model_multilang.md`, `puzzle_estimate_2026-10-14.md`).
2. `python -m unittest discover -s tests` ile ortamın çalıştığını doğrula (API'siz).
3. Kullanıcının hedefine göre yönlendir:
   - **Bulmaca aşaması yazıldı (karar 59):** `python -m wabeely puzzles` (kod `wabeely/puzzle/generate.py`, `stage.py`; testler `tests/test_puzzle_generate.py`). Aşağıdaki notlar müfredat (`curriculum`) için hâlâ geçerli:
     - Bu aşama API gerektirmez. Kod yazılır, test edilir, çalıştırılır.
     - Eski `puzzle/validator.py` `level_mix` kuralını kullanır; yeni kurallarla değiştirilecek.
     - Grid motoru `puzzle_investigate/generate_puzzles.py`'de; son tahmin `puzzle_investigate/estimate_from_content_db.py` (~700 bulmaca / ~5.080 eşleştirme).
     - Bulmaca/eşleştirme oranı henüz kullanıcıyla kararlaştırılmadı (kullanıcı uygulamanın "kompakt ve bulmaca ağırlıklı" olmasını istiyor). Kodlamadan önce bunu konuş.
   - **C1'i açmak:** `export.levels`'e C1 eklenir, C1 anlamlar bölüm 8'deki yöntemle incelenir, sonra `export` çalıştırılır.
   - **Yeni dil çifti:** bölüm 10.

---

## 10. Yeni dil çiftleri için plan (kısa)

> **Güncel ve tam rehber: [`new_language_guide.md`](new_language_guide.md)** (2026-12-06; pipeline + uygulama + mağaza + site, maliyet, Latin dışı alfabeler). Aşağısı Ekim ortasındaki ilk taslaktır, tarihsel.

> Ayrıntılı kaynak araştırması, lisans kararları ve araçlar: `docs/findings/multilang_sources_2026-10-15.md`.

### Kolay durum: aynı hedef dil (EN), yeni ana dil (ör. DE)

1. `config.yaml → languages.natives` alanına `de` eklenir ve `languages/de.yaml` yazılır.
2. Hedef: sadece yeni dilin çevirisi üretilir; anlam ve içerik mevcut veriden gelir.
   - Kodun bunu `--redo` olmadan, sadece eksik dil için yapıp yapmadığı henüz denenmedi. Önce `stages/content.py` kontrol edilir, gerekirse "eksik ana dil çevirisi" modu eklenir ve testlenir.
   - `--redo` kullanılırsa çağrıların çoğu önbellekten gelir ama Claude düzeltmeleri yeniden uygulanmalıdır (karar 55).
3. Maliyet: anlam × ana dil başına ~$0.000145 (indirimli) – $0.00019 (yoğun). 11.1k anlamda dil başına ~$1.6–2.1.
4. Önce pilot kelimelerle denenir, 50 anlamlık kontrol yapılır. Prompt'lardaki Türkçeye özgü kurallar (TDK, -mak/-mek) yeni dile uyarlanıp yeni sürüm dosyası açılır.

### Zor durum: yeni hedef dil (ör. FR)

1. Lisansı uygun bir kelime listesi bulunur.
   - FLELex ve ELELex ticari kullanıma kapalı; Profile Deutsch ticari. Bunlar kullanılmaz.
   - Plan: EN kavramları ile kavram köprüsü kurulur, üstüne hedef dilin açık sıklık listesi eklenir.
2. Mühendislik:
   - `languages/fr.yaml`;
   - morfoloji (cloze ve kelime ailesi kontrolü için);
   - artikel ve cinsiyet (`senses.grammar`);
   - 3–7 harf sınırı (Almanca birleşik isimler).
3. Prompt'lar hedef dile uyarlanır, yeni sürüm dosyaları açılır.
4. Pilotlar 1–7'deki döngü tekrarlanır.
5. Birim maliyetler: anlam aşaması kelime başına $0.00075–0.00102; içerik anlam başına $0.00019–0.00026. İngilizce dışında token çarpanı ~1.2.
6. Toplam: 5 dilin her biri hem ana hem hedef (20 çift) ≈ $83 (indirimli) – $111 (yoğun). Pilotlarla birlikte önerilen bütçe ≈ $150.

---

## 11. Çalışma tarzı

- **Her adımda:** ne yapılacağı, tahmini maliyet ve süre; ücretli adımda onay.
- **Çıktı gelince:**
  1. Kısa durum: ne oldu, sayılar.
  2. Sorun varsa sebebi.
  3. Kod/prompt düzeltmesi (testlerle).
  4. Sonraki komut.
- **Kod değişiklikleri:** testlerle birlikte; anlamlı her adım ayrı commit (kullanıcı isterse push).
- **Raporlar ve kararlar** kalıcı yere yazılır: `docs/decisions.md` ve `docs/findings/`.
- **Kullanım limiti:** uzun Claude işlerinden önce kalan iş yüzde olarak söylenir ve onay alınır. Kullanıcı limitin hangi kredi havuzundan düştüğünü sordu. Faturalama doğrulanamıyor; ayarlar/destek sayfasına yönlendir.
