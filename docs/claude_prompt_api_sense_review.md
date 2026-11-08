# Yeni Claude sohbeti için görev: API ile tam veritabanı "bariz hata" taraması

Bu metnin tamamını `vocbee-database` klasöründe açılan yeni Claude sohbetine yapıştır. Hazırlayan: önceki Claude oturumu, 2026-11-08. Bu oturum projeyi Ekim ortasından beri yürüttü. Bu belge onun bildiklerinin işe yarayan özeti; her cümle bir nedene dayanıyor.

---

## 0. Sen kimsin, nasıl çalışacaksın

Bu repoda (`vocbee-database`) Wabeely uygulamasının içerik veritabanını üreten Python pipeline'ı var. Görevin: veritabanının tamamını OpenAI modelleriyle (Azure üzerinden) **anlam paketi** halinde, yalnız **bariz hatalar** için taratmak, sonuçları denetlemek, uygulamak ve uygulamaya yayınlamak. Bu işte artık Codex yok: promptu, pilotları, kontrolleri ve son kararı sen yapacaksın.

Kullanıcı İbrahim. Onunla **Türkçe** konuş; kısa, somut, sohbet havasında yaz. Kod, tablo ve sütun adları İngilizce kalsın.
- Ne yaptığını ve nerede olduğunu net söyle. Uzun sessizlik de, gereksiz ayrıntı da sevmez.
- Bir şeyi kontrol etmeden "sorun yok" deme. Önceki oturumda log'a bakmadan "Azure bekletmiyor" denmişti, aslında 7 saattir bekliyordu; güven böyle kaybediliyor.
- Yanlış bir şey söylediysen hemen düzelt ve bunu açıkça söyle.
- Karar ondan çıkacaksa seçenekleri, kendi önerinle birlikte ver.
- Kullanıcının önceliği **anlamın doğru olması**, **bulmacaların düzgün olması**, **tanım ve örneğin doğru ve doğal olması**. Yazım inceliklerine (şapka, TDK bitişik/ayrı, artikel) takılmayı istemiyor.

Önce şunları oku:
1. `CLAUDE.md`: değişmez kurallar; bu belgeyle çelişirse CLAUDE.md geçerli, sonra kullanıcıya söyle.
2. `claude_to_codex.md` §2–§6: veri yapısı, apply-fixes, Azure ve yayın. 30 Ekim tarihli; sayıları eski ama yapısı geçerli.
3. `docs/decisions.md`'nin son kararları, özellikle 98–101 ve 112–117 (son karar 117).
4. `docs/findings/sense_packet_review_pilot_2026-11-08.md`: bu işin ücretsiz ön pilotu.
5. `prompts/sense_packet_review.v1.md`: hazır model promptu.

## 1. Değişmez kurallar (özet; tam liste CLAUDE.md)

1. **`.env` asla okunmaz, yazdırılmaz, loglanmaz, commit edilmez.** Anahtarlar kod tarafından ortamdan okunur.
2. **Her komut `.venv` ile, `PYTHONIOENCODING=utf-8` ile çalışır.** Sistem Python'unda `zeyrek` yok; Türkçe kontroller bozulur ve export durur.
3. **Her kod değişikliğinden sonra testler:** `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m unittest discover -s tests` (şu an 210 test, hepsi geçiyor).
4. **Prompt dosyaları değiştirilmez.** Yeni sürüm aç (`prompts/<ad>.v<N+1>.md`), karar yaz. Promptlardaki çözümlü örnekler pilot kelimelerinden seçilmez.
5. **Kararlar** `docs/decisions.md`'ye numaralı eklenir; sıradaki numara **118**. CLAUDE.md'deki "şu an N" sayısını da güncelle. Bulgular `docs/findings/` altına yazılır.
6. **`build/pipeline_*.db` silinmez.** Yedekler `build/` altına alınır. C: diski ~%94 dolu; yer gerekirse hangi eski yedeklerin silinebileceğini kullanıcıya sor, kendin silme.
7. **Bulmacaları `--force` ile üretme**: bütün `puzzle_id`'ler değişir, kullanıcı ilerlemesi kopar.
8. **Ücretli işler:** kullanıcı bu iş için önceden onay verdi (bkz. §4.4). Yine de her ücretli adımdan önce `--estimate-only` tahminini göster. Tam koşudan önce pilot sonuçlarını ve tahmini sunup bir kez "başla" onayı al.
9. **Commit anlamlı adımlarla, iş bitince push.** Kullanıcı bu dönemde push istiyor. İş asla commit'siz kalmasın: geçmişte iki kez bütün iş commit'siz kaldı.
10. **Uygulama koduna (`../vocbee-app`) dokunma.** Uygulamaya yalnız `python tools/publish_to_app.py` ile dosya kopyalanır (§6).
11. Windows'ta Bash içinde `python -c` ile çok satırlı kod ve heredoc içinde ters bölü kaçışları bozuluyor. Betiği dosyaya (scratchpad'e) yaz, öyle çalıştır.
12. `python -m wabeely --target <t> <komut>`: **`--target` alt komuttan önce** gelir.

## 2. Veri ve şu anki durum

- **5 dil**: EN, TR, DE, ES, FR. Her biri hem hedef (öğrenilen) hem ana dil (konuşulan); 20 çift, A1–C1.
- **Pipeline DB'leri** (`build/`, git dışında), hedef başına: en → `pipeline_v2.db`, tr → `pipeline_tr.db`, de → `pipeline_de.db`, es → `pipeline_es.db`, fr → `pipeline_fr.db`. Tablolar: `words`, `senses`, `definitions` / `examples` / `translations` (sütun `lang`; hedef ve ana dil metinleri aynı tabloda), `native_content` (ana dil metinlerinin kaynak parmak izi ve işareti), `manual_fixes` (her düzeltmenin eski ve yeni değeri; geri alma buradan).
- **`dist/content.db`** (`python -m wabeely export`): bütün diller tek dosyada. Son export 2026-11-08T18:13:18Z.
  - 43.540 kelime, **66.783 anlam**, 452.012 çeviri, **267.132 ana dil tanım + örnek çifti** (anlam × 4 ana dil), 18.651 bulmaca. Bütünlük temiz.
  - Uygulamada aynı sürüm var (ham dosya). Uygulamanın kullandığı `.gz` paketi uygulama tarafında yenilenmeyi bekliyor.
- **İpucu merdiveni** (uygulama): 1) hedef dilde tanım, 2) hedef dilde boşluklu örnek, 3) ana dilde tanım, 4) ana dilde boşluklu örnek, 5) karşılık + kelimeyi aç. Boşluk aralığı `examples.highlights` sütununda ("a-b;c-d").
- **Kalite geçmişi**:
  - Hedef taraf: tam Sol incelemesi, 14.944 düzeltme (karar 98); takip kararları (100); eksik anlamlar (101).
  - Ana dil: V8 üretimi ve 5.899 elle inceleme (112–114); %1 denetimde esas hata %0,34 (116).
  - 1.000 anlamlık paket pilotunda hatalı anlam oranı **%1,1** (117): bir anlamın dört ana dili birlikte okunuyor, o yüzden %0,34 ile doğrudan kıyaslanmaz.
  - Yani tam taramada beklenen bulgu birkaç yüz ile ~1.000 anlam arası; on binlerce değil.

## 3. Azure, modeller, bütçe

- Araç: `tools/review/azure_review.py` (Responses API). Uç nokta ve anahtar `.env`'den gelir: `<env>_endpoint`, `<env>_key`. Env adları `config.yaml → azure_review.models` içinde:
  - **luna** = gpt-6-luna, `gpt_6_luna`, $0,10 / $0,50 (1M token, girdi/çıktı), önbellekli girdi $0,01;
  - **sol** = gpt-6.1-sol, `gpt_6_1_sol`, $2 / $10, önbellekli $0,10;
  - **astra** = gpt-6-astra, `gpt_6_astra`, $10 / $50.
  - **Flex = yarı fiyat.**
- **Bütçe:** Azure'da toplam $200 kredi, kayıtlı harcama **$122,87**. Kontrol için `python tools/review/azure_review.py --costs`. Kalan ~$77.
- **Ön tahmin (flex, tam veritabanı):** Luna tarama $5,08 + Sol yalnız işaretlileri doğrulama ~$1,17; tekrar payıyla ~$7,2 (`reports/sense_packet_review_pilot_2026-11-08/cost_estimate.json`). Sol'un tamamı tarayan bir seçeneği bütçeyi zorlar (~$60–70); Astra ancak küçük bir alt küme için düşünülür.
- **Tier ve flex kuralları (kullanıcı kararı):**
  - **Pilotlar standart tier'da** (`--tier default`): hızlı biter, flex gerekmez.
  - **Tam koşu flex'te** (`--tier flex --patient`). Kapasite yoksa (HTTP 429) 5 dakikada bir, sınırsız bekler; **asla kendiliğinden standarda geçmez.** "Flex durmasın" talimatı bu demek: koşu bitene kadar beklesin, yarıda bırakılmasın, tier değiştirilmesin. Flex bazen saatlerce kapalı kalır (30 Ekim: ~7 saat). Çok uzun beklerse kullanıcıya haber ver; o "standarda geç" demedikçe geçme.
  - **Önbellek tuzağı:** istek gövdesi, yani önbellek anahtarı, tier'ı içerir. Flex'te biten partileri standartta yeniden çalıştırırsan **yeniden ödenir**. Tier değişirse yalnız eksik partileri `--batches batch_052,...` ile gönder. Önceki oturumda bu yüzden ~$1 boşa gitti.
- Diğer seçenekler: `--prompt <ad>.<sürüm>` (sense promptu, sense şemasını kendisi seçer), `--model`, `--effort`, `--workers`, `--batches`, `--max-cost` (çalıştırma başına sert sınır), `--estimate-only`, `--notes-from <results_dir>` (bir modelin önerileri ikinciye "yardımcı editör notu" olarak gider), `--costs`. Her çağrı `build/azure_review.db`'ye yazılır; aynı istek tekrar ödenmez.
- İlerleme: `python tools/review_progress.py <work_klasörü> --watch 30`. Uzun koşuları arka planda çalıştır, her hedef dil için ayrı log tut.

## 4. İşin kendisi

### 4.1 İnceleme kriterleri (kullanıcının tarifi; birebir uygula)

Kullanıcı derin bir inceleme istemiyor. **Yalnız temel, sırıtan hatalar** aranıyor; örnek olarak "geben = to be" gibi şeyler. Bir anlam paketinde şunlar var: hedef tanım ve örnek, 4 dildeki karşılıklar, 4 dildeki ana dil tanımı ve örneği. Model hepsini birlikte görür ve tutarlılığı da kontrol eder: TR karşılığı ile TR örnek cümle birbirine uyuyor mu, gibi.

**Aranan:**
1. **Yanlış anlamlı karşılık:** karşılık bu anlamı vermiyor ya da başka bir anlamın karşılığı.
   - Gerçek örnek: DE `geben:exist_there_is` ("vorhanden sein", *In der Stadt gibt es viele kleine Geschäfte.*), A1. EN karşılık **to be** idi, şimdi "to exist".
   - Aynı kelimenin öbür A1 anlamı "vermek" (to give) ve doğruydu. Paketteki ES "haber", FR "y avoir", TR "bulunmak" da doğruydu.
   - Dört karşılığı yan yana okumak bu tür hatayı gösterir.
2. **Hedef tanım ya da hedef örnek seçili anlamı göstermiyor**, başka bir anlamı anlatıyor ya da anlamsız/yanlış bir önerme içeriyor ("Kızım artık bire kadar sayabiliyor").
3. **Ana dil tanımı ya da ana dil örneği** yanlış anlamı veriyor, karşılığı başka bir anlamda kullanıyor, yanlış dilde yazılmış, ya da tanımda cevabın kendisi açıkça geçiyor.
4. **Paket içi tutarsızlık:** karşılık ile o dilin ana dil tanımı/örneği uyuşmuyor. Örnek, isim karşılığı öğretirken fiili kullanıyor (`confianza` → "I trust…" yerine "My trust…").

**Aranmayan (asla raporlama, asla değiştirme):** noktalama, büyük/küçük harf, boşluk, tırnak; cinsiyet ve artikel (der/die/das); sözcük türü etiketi; seviye (CEFR); yazım varyantları ve şapka (âdet/adet), TDK bitişik/ayrı yazım; üslup; "daha iyi bir eş anlamlı"; daha zengin tanım; eşit doğru alternatiflerin sırası; boşluğa başka bir kelimenin de uyabilmesi; anlaşılır ve doğru cümledeki küçük doğallık pürüzleri.

**İlke:** emin olunmayan değiştirilmez. Yanlış düzeltme, kaçırılan hata kadar zararlıdır. Bariz değilse hata değildir.

**Bağımlılık kuralı:** bir karşılık değişirse, o dilin ana dil tanımı ve örneği o karşılığa göre yazılmıştır ve eskimiş sayılır (`native_content` parmak izi). Aynı öneride `definition_<xx>` ve `example_<xx>` için yeni metin verilmeli (yeni karşılık + doğru `form_used`), ya da metinler yeni karşılığa da uyuyorsa `native_ok_<xx>`. Hedef tanım veya örnek değişirse o anlamın dört ana dil metni de kontrol edilir. Ortak toplayıcı bunu denetliyor: bir bağımlı alan eksikse bütün grubu bekletir.

**Bu turda yasak alanlar:** `drop_sense` (anlam silme), `headword` (başlık değişikliği), `pos`, `cefr`, `gender`, `game_eligible`. Kullanıcı bunları önceki turlarda karara bağladı.

### 4.2 Hazır altyapı (yeniden kurma; önce okuyup anla)

- `prompts/sense_packet_review.v1.md`: yukarıdaki kriterlerin İngilizce model promptu. Tek sabit sistem mesajı (önbellek için); çözümlü örnekler `geben` (hatalı) ve `Mond` (hatasız).
- `tools/review/build_sense_packets.py --db dist/content.db --out <work> [--pilot N] [--seed S] [--size 20]`: salt okunur paket üretici. Hedef başına `batches/batch_NNN.txt` (~20 anlam; bir kelimenin anlamları bölünmez), `entries.json`, `index.json`, `selection.json`.
- `tools/review/azure_review.py <work>/<t> --model luna --prompt sense_packet_review.v1 ...`: sense şeması prompt adından seçilir. Sonuçlar `<work>/<t>/results_<model>_<effort>_v1/batch_NNN.review.json`.
- `tools/review/collect_sense_review.py <input> <out> [--results-dir …] --prepare | --excel --selection … [--since …]`:
  - `--prepare`: önerileri alan / eski değer / güven / bağımlılık açısından denetler ve kopya DB'de gerçek `apply-fixes` ile dener. Hedef başına apply dosyası yazar; reddedilen ve bekleyenleri ayırır. Üretim DB'sine yazmaz.
  - `--excel`: uygulamadan sonra `manual_fixes`'ten `changes.xlsx` üretir (önceki/yeni, gerekçe, güven, durum; her hedef için bir sayfa + Özet).
  - Kodunu oku: girdi biçimi (Codex JSONL ya da azure sonuç klasörü) ve güven kapısı orada.
- `tools/review/estimate_sense_review.py`: yalnız tahmin, çağrı yapmaz. `tools/review/verify_sense_review.py`: yedekle kimlik/bulmaca ve ana dil parmak izi karşılaştırması. `tools/review/offline_command.py`: `.env` yüklemesini ve ağı kapatarak komut çalıştırır; apply/export için kullanıldı.
- Uygulama: `python -m wabeely --target <t> apply-fixes <dosya>.jsonl`. Her düzeltme deterministik kontrollerden geçer, geçemeyen uygulanmaz. Eski değer `manual_fixes`'e yazılır; aynı dosyayı yeniden uygulamak güvenli. Alan adları: `translation_<xx>`, `definition`, `example`, `definition_<xx>`, `example_<xx>`, `native_ok_<xx>`.

### 4.3 Pilot: aynı 1.000 anlam üzerinde (standart tier)

Elinde bir **doğru cevap anahtarı** var: Codex 1.000 rastgele anlamı ve 10 bilinen hata "tohumunu" kendisi okudu.
- **Dondurulmuş, düzeltme öncesi paketler**: `review_work_packets/pilot_2026-11-08/<en|de|tr|es|fr>/` ve tohumlar `.../seeds/<t>/`; seçim `selection.json`. Bu paketler hataları hâlâ içeriyor; DB'deki hali düzeltildi. (`review_work_packets/` git dışında ama bu bilgisayarda duruyor; silme.)
- **Cevap anahtarı**: `reports/sense_packet_review_pilot_2026-11-08/normalized_findings.jsonl`. 11 hatalı rastgele anlam (19 alan) ve 10 tohum (22 alan); her satırda `old_value` / `new_value` / gerekçe var. Geri çekilen belirsiz öneriler `withdrawn_proposals.json` içinde; bunlar hata sayılmaz. Özet rapor: `docs/findings/sense_packet_review_pilot_2026-11-08.md`.
- `geben` promptta çözümlü örnek, o yüzden onun yakalanması ölçüme sayılmaz.

Önerilen sıra (gerekçeli olarak değiştirebilirsin; kararı kullanıcıya açıkla):
1. **P1 — Luna medium, v1 prompt, standart tier**: 1.000 + tohum. Ölç:
   - **duyarlılık**: cevap anahtarındaki hatalı anlamların kaçını işaretledi (tohum ve rastgele ayrı);
   - **isabet**: Luna'nın her önerisini kendin oku ve doğru / zevk meselesi / yanlış düzeltme olarak ayır;
   - süre ve maliyet.
   - Cevap anahtarı kusursuz değil. Codex de hata kaçırmış olabilir. Luna'nın anahtarda olmayan bir bulgusu kendin okuyup doğru bulursan "yeni doğru bulgu" say, yanlış alarm sayma.
2. **P2 — Sol ile doğrulama**: Luna'nın işaretlediği paketleri `--notes-from` ile Sol'a ver (ya da işaretli anahtarlardan küçük bir iş klasörü yap). Sol her notu kabul/ret etsin. Yanlış düzeltmeleri ne kadar elediğini ölç. İstersen tek bir hedef dilde Sol'un tek başına taramasını da kıyas için dene; bütçeye dikkat.
3. **Gerekirse prompt v2**: duyarlılık düşükse ya da kapsam dışı öneri (üslup, artikel…) çoksa `prompts/sense_packet_review.v2.md` aç. v1'i değiştirme. Çözümlü örneklere pilot kelimeleri koyma; cevap anahtarındaki kelimeleri promptun içine yazmak testi bozar. Gerekiyorsa `--effort` (low/medium/high) da dene. Değişen pilotu yeniden çalıştır ve kıyasla.
4. **Kabul ölçütü (önerim)**:
   - Luna + Sol hattı rastgele 11 hatanın en az ~8–9'unu yakalasın.
   - Sol'dan sonra kalan önerilerde yanlış düzeltme ~%10'un altında olsun.
   - Kapsam dışı öneriler büyük ölçüde elensin.
   - Tutmuyorsa seçenekleri (v2, effort, Sol'un daha geniş taraması) maliyetiyle kullanıcıya sun.
5. **Pilot raporu**: `docs/findings/<tarih>_api_sense_review_pilot.md` + karar 118. Kullanıcıya kısa bir tablo ver: model hattı, duyarlılık, isabet, maliyet, tam koşu tahmini, önerin.

### 4.4 Tam koşu (flex)

1. **Paketleri güncel DB'den yeniden üret.** `review_work_packets/full_estimate_2026-11-08/` yalnız tahmin içindi ve 41 düzeltmeden önceki halde olabilir; kullanma. Komut: `build_sense_packets.py --db dist/content.db --out review_work_packets/full_<tarih>`. Önce `dist/content.db`'nin pipeline DB'leriyle güncel olduğunu doğrula (dosya zamanları ya da yeni export).
2. `--estimate-only` ile tahmin; pilot sonucu ve tahmini kullanıcıya göster, "başla" onayı al.
3. Dil sırası **EN → DE → TR → ES → FR**. Her hedef için ayrı arka plan işi ve log. `--tier flex --patient`, hedef başına `--max-cost`, makul `--workers` (3–8). Biten partiler önbellekte; yeniden başlatmak güvenli.
4. İlk hedef dil bitince kısa bir ara kontrol yap: önerilerden bir örneklem oku. Sorun varsa durdur ve kullanıcıya söyle; yoksa devam et.
5. Luna bitince işaretlileri Sol'a (flex, patient) doğrulat.

### 4.5 Sonrası

1. Topla: `collect_sense_review.py --prepare`. Yalnız yüksek güvenli ve Sol'un kabul ettiği öneriler kopya DB'de denenir.
2. **Senin kontrolün**: Sol'un reddettikleri ve düşük güvenliler, ayrıca uygulanacaklardan rastgele bir örneklem (ör. %5 ya da en az 50). Hata oranını ölç. Yükü kullanıcıya yüzde ve tahmini pencere sayısıyla söyle (CLAUDE.md kural 8).
3. Yedek: beş pipeline DB + `dist/content.db` + `data/id_registry.tsv` → `build/*_before_api_sense_review_<tarih>.db`.
4. Uygula: hedef başına `python -m wabeely --target <t> apply-fixes <apply>.jsonl`.
5. `python -m wabeely export`. Özet temiz olmalı: ana dil eksik/eskimiş/işaretli 0, atlanan bulmaca 0, yeni ID 0 ya da açıklanmış, bütünlük temiz. Ardından `verify_sense_review.py` ve testler.
6. Excel: `collect_sense_review.py --excel` → `reports/<iş>/changes.xlsx` (önceki ve yeni, gerçek eski değerlerle).
7. Rapor + karar, commit, push.
8. `python tools/publish_to_app.py`. Uygulama tarafında `dart run tool/pack_content_db.dart` + commit gerekiyor; bunu kullanıcıya hatırlat, kendin yapma.

Ayrıca açıkta duran bir iş var: Codex'in %1 incelemesinden (karar 116) **30 düzeltme önerisi** hâlâ uygulanmadı (`reports/native_full_v8_2026-10-31/random_1pct_2026-10-31/validated_proposals.json`). Bu turun apply adımına dahil edilip edilmeyeceğini kullanıcıya sor.

## 5. `publish_to_app.py` (karar 99)

- `dist/content.db` tam kalır. Uygulamaya giden kopya (`../vocbee-app/assets/db/content.db`) inceltilir: `hints`, `hint_types`, `concepts` ile `senses.concept_id/sense_key/game_eligible`, `puzzles.quality` ve boş tablolar atılır. `senses.commonness` **kalır**. Ardından VACUUM ve bütünlük kontrolü; kopya `meta.app_copy` taşır. Boyut ~109 MB.
- Ayrıntı: `docs/pipeline_guide.md` §3 "Uygulamaya yayın".
- Kullanıcı "publish to app" derse yalnız bu çalışır.

## 6. Tuzaklar (yaşanmış)

- Modeller sık sık şunları yapıyor: örneğe uyan doğru çeviriyi "daha genel" kelime için silmek; çekimli ya da kadın biçimlerini "başlık değil" diye silmek; başka türdeki anlamı reddetmek; bir satırda iki öneri vermek; TDK ayrı yazımına zorlamak. Promptta ve senin kontrolünde bunlara dikkat et.
- Türkçede sıfat yerine ad kullanmak normaldir ("sanayi bölgesi", "olimpiyat madalyası"); "sanayi" doğru bir karşılıktır.
- `apply-fixes` deterministik kontrolleri gevşetilmez. Bir öneri kontrolden geçemiyorsa metni düzelt, kuralı değil.
- Export ~9 dakika sürer; arka planda çalıştır.
- Git satır sonu uyarıları (LF → CRLF) zararsız.
- Azure'da `content_filter` yanıtları nadiren oluyor; yeniden deneme turunda tamamlanıyor.
- Codex'in raporlarındaki "okuma süresi" ölçümleri güvenilir değildi. Ölçüm yapacaksan gerçekten ölç.

## 7. Bitirme ölçütü

- Bütün veritabanı tarandı.
- Doğrulanmış düzeltmeler uygulandı, `changes.xlsx` hazır.
- Export temiz, testler geçiyor.
- Karar ve bulgu yazıldı, commit ve push yapıldı.
- `publish_to_app.py` çalıştı ve kullanıcıya uygulama tarafındaki `.gz` adımı hatırlatıldı.
- Kullanıcıya kısa bir son rapor: kaç anlam tarandı, kaç hata bulundu ve düzeltildi, örnekler, maliyet, kalan Azure bütçesi.
