# Wabeely Database — ilk proje brief'i (2026-09-26, tarihsel)

> Bu dosya projenin ilk brief'idir; birçok kısmı sonradan değişti. Güncel kurallar `docs/decisions.md` ve `docs/pipeline_guide.md`'dedir.
> **Not (2026-10-11, v2 tasarım):** Güncel kararlar `docs/decisions.md` dosyasındadır; çelişki olursa o geçerlidir. Bu brief'te değişenler:
> - Anlam aşaması yazılış (kelime) bazında çalışır: `words` (lang + lemma); her sense'in kendi POS'u var. "Lexeme = lemma + pos" artık sadece kaynak kaydı. Kelime başına en fazla 4 anlam.
> - Anlam bölme kuralı: karşılık değişmiyorsa bölme (needle tek anlam, bank iki anlam).
> - Her onaylı anlam bir `concepts` satırına bağlanır.
> - Seviye karışımı: bulmaca başına %75 kuralı yok; alt ve üst komşudan seviyenin %15'i kadar ödünç, bulmaca başına en az 2 hedef ve en fazla 1 üst seviye kelime.
> - Yıldız = ipucu (tarif → karşılık → boşluklu cümle); bulmaca sonunda özet ekranı. `content.db` şeması v2 için `wabeely/export.py`'ye bakın.
> - Çalışma veritabanı `build/pipeline_v2.db`; ID'ler `data/id_registry.tsv`'de kalıcı.

Bu repo, bir dil öğrenme bulmaca oyununun (Word of Wonders tarzı) **offline içerik veritabanını** üreten Python pipeline'ıdır. Mobil uygulama bu repoda DEĞİL. Burada tek hedef: uygulamaya gömülecek `content.db` (SQLite) dosyasını üretmek.

Kullanıcıyla Türkçe konuş. Kod, tablo ve kolon adları İngilizce.

## Kapsam (v1)

- Anadil: **tr**, hedef dil: **en**, seviyeler: **A1–C1**.
- Altyapı çok dilli olmalı: dil kodu hiçbir yerde sabit yazılmaz, parametredir. İleride `de/es/fr/it` hem anadil hem hedef dil olarak eklenecek.
- Uygulama tamamen offline çalışır; `content.db` salt okunurdur. Kullanıcı ilerlemesi uygulamanın kendi işidir, burada yok.

## Kesinleşmiş ürün kararları

1. **Öğrenme birimi kelime değil anlamdır (sense).** `bank` → bir lexeme, iki sense (banka A1 / nehir kıyısı B1). CEFR, tanım, örnek ve çeviri sense'e bağlıdır. Bulmacalar `sense_id` referans verir.
2. Lexeme = `lemma + pos`. `light` (noun) ve `light` (adjective) iki ayrı lexeme'dir.
3. Lexeme başına **en fazla 3 sense**, sadece genel dil öğrencisi için faydalı olanlar.
4. Çark **3–7 harf**; dolayısıyla grid ve bonus kelimeleri de **3–7 harf**, yalnızca `a–z` (boşluk, tire, kesme işareti yok). 8+ harfli kelimeler sözlükte kalabilir ama bulmacaya girmez (`game_eligible=0`).
5. **Sadece lemma.** Çekimli haller (eats, plates) ne grid'e ne bonusa girer.
6. **Bonus kelimeler:** Bizim onaylı, oyuna uygun lemma havuzumuzda bulunan, çarkın harfleriyle yazılabilen ama grid'de olmayan kelimeler. İlerlemeye sayılmaz.
7. **Seviye karışımı:** Bir bulmacadaki kelimelerin ~%75'i hedef seviye, ~%25'i komşu seviye. Komşu seviyeden **en fazla 1 kelime üst seviye** olabilir, gerisi alt seviye. A1 bulmacasında alt seviye yoktur; kalan pay A1 veya en fazla 1 A2 ile doldurulur.
8. Bulmacalar **bilgisayarda, deterministik Python** ile üretilir. Bulmaca üretiminde AI kullanılmaz.
9. Müfredat **sürümlüdür** (ör. `en_A2_v1`). Yayınlanmış bir müfredat sürümü değiştirilmez; yeni kelimeler yeni sürümle gelir.

## Veri kaynakları

| Amaç | Kaynak | Lisans |
|---|---|---|
| A1–B2 lemma/POS/CEFR | CEFR-J Vocabulary Profile 1.5 — https://github.com/openlanguageprofiles/olp-en-cefrj (`cefrj-vocabulary-profile-1.5.csv`) | Atıfla ticari kullanım serbest (repo koşullarını doğrula) |
| C1 lemma/POS/CEFR | Openjam — https://github.com/amirj4m/openjam | MIT olduğu belirtiliyor — **kullanmadan önce doğrula** |

- İndirilen ham dosyalar `data/raw/` altına, kaynak URL'si ve indirme tarihiyle birlikte kaydedilir.
- Openjam'den yalnızca C1 alınır; C2 atılır. A1–B2 için CEFR-J esastır; Openjam bu seviyelerde sadece çapraz kontrol olarak kullanılabilir.
- **Octanove kullanılmaz** (CC BY-SA share-alike koşulu türev veriyi aynı lisansla paylaşmayı gerektirebilir; bu risk alınmıyor).
- **İlk iş:** Openjam repo'sundaki LICENSE dosyasının veri dahil MIT olduğunu ve C1 kayıt sayısını doğrula. MIT değilse veya C1 kapsamı yetersizse (ör. 800 lemmanın altı) dur ve kullanıcıya sor.
- Kaynaktaki CEFR `source_cefr` olarak saklanır; bizim onayladığımız CEFR ayrı alandır.
- Tanım, örnek cümle ve çeviriler **sıfırdan üretilir**. Hiçbir sözlüğün metni modele verilip yeniden yazdırılmaz.
- `ATTRIBUTIONS.md` dosyası kaynakları ve lisanslarını listeler; export sırasında `content.db` içindeki `attributions` tablosuna da yazılır.

## İki veritabanı

- **`build/pipeline.db`** — çalışma veritabanı, uygulamaya gitmez. Her kaydın aşama durumu, her LLM çağrısının ham isteği/cevabı, prompt sürümü, maliyet, karşılaştırma sonuçları, inceleme kuyruğu.
- **`dist/content.db`** — uygulamaya giden temiz çıktı. Sadece `export` komutuyla, sadece onaylı kayıtlardan üretilir.

## `content.db` şeması (v1)

```sql
languages(code TEXT PK, name TEXT)
lexemes(lexeme_id INTEGER PK, lang TEXT, lemma TEXT, pos TEXT, UNIQUE(lang, lemma, pos))
senses(sense_id INTEGER PK, lexeme_id INTEGER, sense_key TEXT, cefr TEXT,
       game_eligible INTEGER, frequency_rank INTEGER NULL, concept_id INTEGER NULL)
definitions(sense_id INTEGER, lang TEXT, text TEXT, PRIMARY KEY(sense_id, lang))
examples(example_id INTEGER PK, sense_id INTEGER, lang TEXT, text TEXT)
translations(sense_id INTEGER, lang TEXT, text TEXT, is_primary INTEGER)
curricula(curriculum_id TEXT PK, target_lang TEXT, cefr TEXT, version INTEGER)
curriculum_members(curriculum_id TEXT, sense_id INTEGER)
puzzles(puzzle_id INTEGER PK, target_lang TEXT, cefr TEXT, wheel TEXT,
        rows INTEGER, cols INTEGER, quality REAL)
puzzle_words(puzzle_id INTEGER, sense_id INTEGER, answer TEXT,
             row INTEGER, col INTEGER, direction TEXT,   -- 'across' | 'down', 0-indexed
             level_role TEXT)                            -- 'target' | 'lower' | 'upper'
puzzle_bonus_words(puzzle_id INTEGER, lexeme_id INTEGER, word TEXT)
attributions(source TEXT, url TEXT, license TEXT, note TEXT)
meta(key TEXT PK, value TEXT)   -- schema_version, build_date, prompt_versions...
```

`concept_id` v1'de boş kalabilir; bir dil hedef dil olarak eklendiğinde diller arası anlam eşlemesi için kullanılacak. Gerekli index'leri ekle (`senses.lexeme_id`, `puzzle_words.puzzle_id`, `puzzles(target_lang, cefr)`).

### Referans örnek (şemanın beklenen kullanımı)

Çark `AELPT`, A1 bulmacası, 0-indexed grid:

```
    0 1 2 3 4 5
0   P L A T E .
1   E . . E . .
2   T . L A T E
3   . . . . . A
4   . . . . . T
```

| answer | sense_key | row | col | direction | TR |
|---|---|---|---|---|---|
| PLATE | dish | 0 | 0 | across | tabak |
| PET | animal | 0 | 0 | down | evcil hayvan |
| TEA | drink | 0 | 3 | down | çay |
| LATE | not_on_time | 2 | 2 | across | geç |
| EAT | consume_food | 2 | 5 | down | yemek yemek |

`plate` lexeme'inin `vehicle_number` (plaka), `late` lexeme'inin `deceased` (rahmetli) sense'i de vardır, ama bu bulmaca onlara değil yukarıdaki sense'lere bağlıdır. Bonus: TAPE, LEAP, PALE, TALE (havuzda onaylıysa). Bu örneği bulmaca doğrulayıcısının unit test'i olarak kullan.

## Pipeline aşamaları

Her aşama idempotenttir: tekrar çalıştırıldığında sadece eksik/başarısız kayıtları işler. Durum `pipeline.db`'de tutulur.

1. **ingest** (AI yok) — CEFR-J ve Openjam verisini oku, normalize et, C2'yi at. Çok kelimeli ifadeleri, kısaltmaları, özel isimleri, `a–z` dışı karakter içerenleri ele. Aynı lemma+pos tekrarlarını birleştir (en düşük `source_cefr`'i tut). Çıktı: aday lexeme listesi. Elenenleri sebebiyle birlikte kaydet.
2. **senses** (çiftli) — her lexeme için anlam envanteri, sense bazında CEFR ve oyuna uygunluk.
3. **content** (üret + çapraz denetim) — her sense için İngilizce tanım, İngilizce örnek cümle, Türkçe karşılık.
4. **curriculum** (AI yok) — seviye başına sürümlü sense listeleri.
5. **puzzles** (AI yok) — çark → uygun kelimeler → grid denemeleri → puanlama → en iyi yerleşim. Bonus kelimeler.
6. **export** (AI yok) — `dist/content.db` üret, tutarlılık testlerini çalıştır.

## Çiftli doğrulama (OpenAI + DeepSeek)

**Deterministik kontroller her zaman önce çalışır** (ücretsiz ve kesin). Geçemeyen kayıt modele gitmeden yeniden üretime döner.

### Aşama 2: anlam envanteri — "öner, birleştir, oyla"

- **2a:** İki model bağımsız olarak, birbirini görmeden, lexeme için ≤3 öğrenci-dostu sense önerir. Her sense: kısa İngilizce `sense_key` (snake_case), kısa gloss.
- **2b:** Python iki listeyi birleştirir (gloss/key benzerliği). Belirsiz eşleşmelerde tek bir birleştirme çağrısı yapılır. Sonuç: aday sense listesi.
- **2c:** İki model bağımsız olarak her aday için oy verir: `keep` (bool), `cefr`, `game_eligible`.
- **Kurallar:** İkisi `keep` dediyse tutulur, ikisi atıyorsa atılır, ayrışma → hakem. CEFR aynıysa onay; bir seviye farkı → düşük seviye seçilir ve `cefr_disputed` işaretlenir; iki+ seviye farkı → hakem. Lexeme başına 3'ten fazla sense kalırsa en yaygın 3'ü tutulur.

### Aşama 3: içerik

- **Türkçe karşılık — bağımsız çift üretim.** İki model ayrı ayrı birincil TR karşılık verir. Türkçe-duyarlı normalize (İ/i, I/ı) edilip karşılaştırılır. Aynıysa onay. Farklıysa iki model de diğerinin önerisinin bu anlam için kabul edilebilir olup olmadığını söyler; ikisi de kabul edilebilirse biri `is_primary=1`, diğeri alternatif olur; değilse hakem.
- **Tanım ve örnek — üret, çapraz denetle.** Üretici rolü dönüşümlüdür (sense_id hash paritesine göre DeepSeek veya OpenAI); diğer model denetler. Denetim kontrol listesi: tanım bu anlamı mı anlatıyor; tanım lemma'nın kendisini içermiyor mu; örnek aynı anlamı mı kullanıyor; örnek sense'in CEFR seviyesine uygun mu; doğal ve dilbilgisel olarak doğru mu; özel isim, hassas/politik/dini içerik yok mu. Başarısız → geri bildirimle 1 kez yeniden üretim → hâlâ başarısız → hakem → hâlâ başarısız → inceleme kuyruğu.
- **Deterministik kontroller:** örnek lemma'yı (çekimli hali dahil) içeriyor; örnek 5–12 kelime; tanım ≤ 15 kelime ve lemma içermiyor; TR alanı boş değil; tekrar yok.

### Hakem ve inceleme kuyruğu

- Hakem: config'te tanımlı daha güçlü model. Her iki cevabı ve gerekçeleri görür, karar verir.
- Hakemin de emin olmadığı kayıtlar `review_queue`'ya gider. `review` komutu kuyruğu kullanıcıya CSV olarak verir; kullanıcının düzelttiği CSV `review --import` ile geri alınır.

### Teknik kurallar

- İki API'de de JSON şeması / structured output zorunlu, temperature düşük.
- Her çağrı `sha256(provider + model + prompt_version + input)` ile önbelleğe alınır; aynı çağrı iki kez ödenmez.
- Prompt'lar `prompts/` altında sürümlü dosyalardır (ör. `senses_propose.v1.md`).
- Rate limit ve hatalar için üstel geri çekilmeli tekrar deneme.
- Toplu işlerde maliyeti düşürmek için OpenAI Batch API ve DeepSeek indirimli saatleri config'ten açılıp kapatılabilir.
- Model adlarını koda gömme; config'ten oku. Güncel model adlarını ve fiyatları sağlayıcıların dokümantasyonundan kontrol et.

## Bulmaca üretimi

- Çark 3–7 harftir ve boyutu bulmacadaki en uzun kelimenin uzunluğuna eşittir. Kelime harfleri çarkın harf çoklukümesinin alt kümesi olmalı (tekrar eden harfler sayılır).
- Yöntem: bir "tohum" kelime seç → harflerinden çark kur → havuzdan uygun kelimeleri bul → seviye karışımı kuralına göre alt küme seç → çok sayıda grid yerleşimi dene → puanla → en iyisini kaydet.
- Grid geçerliliği: her yatay/dikey harf dizisi ya tek harftir ya da bulmacanın bir kelimesidir; tüm kelimeler bağlıdır; kesişimlerde harfler eşleşir.
- Puanlama: kesişim sayısı ↑, kompaktlık ↑, kareye yakınlık ↑; uzun/dar grid ↓, tek noktadan sarkan yapı ↓.
- Kelime başına hedef tekrar sayısı sıklık/önem ile artar (sık kelimeler daha çok bulmacada).
- Aynı seed ile aynı çıktı (deterministik, `random_seed` config'te).

## Config

`config.yaml` (repo'ya girer, anahtar içermez) + `.env` (repo'ya girmez, `.gitignore`'da):

```yaml
languages:
  target: en
  natives: [tr]
cefr_levels: [A1, A2, B1, B2, C1]
limits:
  max_senses_per_lexeme: 3
  word_min_len: 3
  word_max_len: 7
puzzle:
  level_mix: {target: 0.75, neighbor: 0.25, max_upper_words: 1}
  random_seed: 42
providers:
  deepseek: {model: "<güncel model>", api_key_env: DEEPSEEK_API_KEY}
  openai:   {model: "<güncel model>", api_key_env: OPENAI_API_KEY}
  arbiter:  {provider: openai, model: "<daha güçlü model>"}
run:
  limit: null        # pilot için 100
  use_batch_api: false
```

```
# .env
OPENAI_API_KEY=...
DEEPSEEK_API_KEY=...
```

## CLI

```
python -m wabeely ingest
python -m wabeely run --limit 100      # aşama 2–3, sadece seçilen lexeme'ler
python -m wabeely report               # uyuşma oranları, hakem/kuyruk sayıları, maliyet
python -m wabeely review [--import file.csv]
python -m wabeely curriculum
python -m wabeely puzzles
python -m wabeely export
```

## Pilot (100 lemma)

- Seçim tabakalı olmalı: her seviyeden 20 lexeme; içinde kasıtlı olarak çok anlamlılar bulunsun: bank, light, match, right, plate, late.
- `report` şunları gösterir: aşama bazında iki modelin uyuşma oranı, hakeme giden oran, inceleme kuyruğu boyutu, toplam maliyet ve 10.000 lexeme için tahmini maliyet, kullanıcının elle kontrol edeceği rastgele 50 sense'lik CSV.
- **Kabul kriteri:** uyuşma ≥ %85 ve kullanıcının elle kontrolünden geçmesi. Altındaysa ölçek büyütülmez, önce prompt'lar düzeltilir.
- Pilot havuzu küçük olduğu için bulmaca aşaması pilotta sadece doğrulayıcı testlerle ve referans örnekle sınanır; gerçek bulmaca sayıları tam üretimden sonra raporlanır.

## Genişletilebilirlik

- Her dilin `languages/<code>.yaml` dosyası olur: alfabe, büyük/küçük harf kuralları (tr: i↔İ, ı↔I; de: ß), izinli karakterler, kelime kaynağı adaptörü.
- **Yeni anadil** (ör. de → en): mevcut İngilizce sense'ler için sadece translation aşaması çalışır; bulmacalar aynı kalır.
- **Yeni hedef dil** (ör. tr → de): o dil için ingest adaptörü + tüm aşamalar + kendi bulmaca bankası. Kod değişmeden çalışabilmeli; darboğaz ticari kullanıma uygun CEFR kaynağıdır.

## Çalışma kuralları (Claude Code için)

- **Ücretli API çağrısı yapmadan önce** tahmini çağrı sayısı ve maliyeti kullanıcıya göster, onay al. Pilot ve tam üretim ayrı ayrı onaylanır.
- API anahtarlarını asla loglama, yazdırma, commit'leme.
- Önce iskelet + `ingest` + deterministik kontroller + bulmaca doğrulayıcısı + unit test'ler; API'ye dokunan kod bunlar çalıştıktan sonra.
- Her aşama bitince kısa Türkçe özet ver: ne yapıldı, ne çıktı, sıradaki adım.
- Belirsiz bir ürün kararıyla karşılaşırsan tahmin etme, kullanıcıya sor.