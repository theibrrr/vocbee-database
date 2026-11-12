# Kararlar

## Kullanıcı kararları — 2026-09-26

1. **Openjam C1 için kullanılıyor.** Test aşamasında olduğumuz için lisans konusu şimdilik kenara bırakıldı. Bilinen sorunlar:
   - C1 seviyesi gerçek bir CEFR sınıflaması değil, sıklık sırasından türetilmiş (5001–7000. sıra).
   - Veri wordfreq'ten geliyor ve wordfreq verisi CC BY-SA.
   - Yayından önce yeniden değerlendirilecek.
2. **ABD yazımı esas.** `color/colour` gibi satırlarda `color` ana lemma olur. Openjam'deki İngiliz yazımları (`centre`) CEFR-J'deki ABD karşılığına (`center`) birleştirilir.
3. **Seviye karışımı toleransı (karar bana bırakıldı).** Doğrulayıcı şu kuralları uygular:
   - Hedef seviyeden en az `floor(n × 0.75)` kelime olmalı: 4 kelimede 3, 5–6 kelimede 3–4, 7 kelimede 5.
   - Sadece komşu seviyeler kullanılabilir.
   - Üst seviyeden en fazla 1 kelime olabilir.
   - Tam %75 oranına yaklaşmak bulmaca puanlamasının işi.
   - *(Bulmaca başına %75 kuralı karar 8 ile kalktı. "En fazla 1 üst seviye" kuralı karar 13 ile geri geldi.)*

## Pilot 1 sonrası kararlar — 2026-09-26

4. **Kabul eşiği (kullanıcı onayı):** CEFR'de ±1 seviye fark ve çeviride iki modelin birbirinin önerisini kabul etmesi "uyuşma" sayılır. Tam eşleşme oranları raporda ayrıca gösterilir. Eşik %85 (`config.yaml → acceptance`).
5. **Hakem daha ucuz modele geçti (kullanıcı isteği):** `gpt-6-sol` yerine `gpt-6-luna`, `reasoning_effort=high`.
   - Pilot 1'de hakem toplam maliyetin %61'ini tutuyordu ($0.19 / $0.32).
   - `gpt-4o-mini` değerlendirildi ama güncel fiyat listesinde yok. Eski fiyatı ($0.15/$0.60) `gpt-6-luna`'dan ($0.10/$0.50) zaten daha pahalıydı, bu yüzden B modeli olarak luna kaldı.
   - Risk: hakem, B ile aynı model. Alternatif hakem: `deepseek-v4-pro`.
6. **Prompt v2:**
   - `senses_propose.v2`: phrasal verb, deyim ve bileşik anlamlar ile yakın tekrarlar hariç; çoğu kelime için 1–2 sense.
   - `senses_vote.v2`: CEFR seviye tanımları eklendi, kaynak seviye çapa olarak veriliyor.
   - `translate_check.v2`: modeller hangi karşılığın daha iyi olduğunu da söylüyor (`better`). "Daha kısa olan birincil olsun" kuralı kaldırıldı; bu kural couch için yanlış yazımı ("kanape") seçmişti.
   - Hakemin alternatif karşılıkları ≤3 kelimeyle sınırlandı.

## Bulmaca/ünite kararları — 2026-09-27

Ayrıntılar `docs/findings/puzzle_feasibility_findings.md` dosyasında.

7. Tekrar sınırı seviye başına: bir kelime aynı seviyenin en fazla 3 bulmacasında grid kelimesi olabilir.
8. %75/%25 kuralı kelime dağarcığı içindir: seviyenin N kelimesine komşu seviyelerden N/3 kelime eklenir. Bulmaca başına oran kuralı yok. *(2026-10-11: N/3 kuralı karar 14 ile değişti.)*
9. Kelime kendi seviyesinde en az 3, en fazla 4 kez görünür. Grid ve eşleştirme sayılır, bonus sayılmaz.
10. **Her bulmacada en az 2 hedef seviye kelime olmalı** (kullanıcı onayı).
11. **8+ harfli (ve 1–2 harfli) kelimeler A1–B1'de müfredata girer.** Bunlar sadece eşleştirmeyle öğretilir.
12. **Bir bulmacadan sonra en fazla 1 eşleştirme gelir.**
    - Açık sorun: 10–12 numaralı kararlar ile 9 numaralı karar (en az 3 görünme) birlikte her seviyede tutmuyor. Kapasite yetmiyor, çözüm yolu kullanıcıyla konuşulacak.

## Seviye karışımı ve ipucu kararları — 2026-10-11

13. **Bulmaca başına en fazla 1 üst seviye kelime** (sert kural, kullanıcı kararı).
14. **Ödünç alma sınırı (karar 8'deki N/3 kuralının yerine geçer):**
    - N, seviyenin kendi oyuna uygun anlam sayısıdır.
    - Bir alt seviyeden en fazla `N × %15`, bir üst seviyeden en fazla `N × %15` anlam alınabilir. Bu bir üst sınırdır, zorunluluk değil. *(İlk hali %12'ydi; kullanıcı aynı gün %15'e çıkardı.)*
    - A1'in alt komşusu yoktur. B2'nin üst komşusu C1'dir; C1 kaynağı hâlâ açık konu.
    - Karar 10 (en az 2 hedef kelime) ve sadece komşu seviye kuralı geçerli.
    - **Simülasyon (eski veri, her lemma tek anlam varsayımı, seviye başına 3 kullanım, A1–B2):**

      | | Eski kural (N/3, bulmaca sınırı yok) | Sadece 10+13 eklenince (N/3) | Yeni kural (12+12, 10+13) |
      |---|---|---|---|
      | Bulmaca | 897 | 807 | 647 |
      | Bulmaca başına hedef kelime (ort.) | 3,3–4,2 | — | 4,0–5,2 |
      | Zayıf bulmaca (<0,65) | 63 | 45 | 35 |
      | Ortalama kalite | 0,72 | — | 0,72 |
      | Bulmacada geçen hedef kelime (A1/A2/B1/B2) | %67/52/52/49 | %56/52/49/47 | %56/47/46/40 |

      Düşüşün çoğu %12 sınırından geliyor. B2 bu çalıştırmada 47 C1 (Openjam) kelimesi ödünç aldı. Rakamlar anlam bazlı tam üretimden sonra yeniden hesaplanacak.
    - **%15 ile aynı simülasyon:** 727 bulmaca (A1 148, A2 169, B1 236, B2 174). Bulmacada geçen hedef kelime %56,5 / 49,9 / 47,0 / 41,9. Zayıf bulmaca 39. Bulmaca başına hedef kelime 3,7–5,1.
15. **Yıldız = ipucu.** Kelime çözülmeden yıldıza basılınca kelime değil, ipucu verilir.
    - Sıra (kesin): 1) tarif (hedef dilde tanım) → 2) ana dildeki karşılık → 3) boşluklu örnek cümle (`cloze`).
    - Harf açma merdivende yok; Flutter isterse ayrı buton olarak ekler (veritabanı gerektirmez).
    - Varsayım: kelime çözüldükten sonra yıldız tam öğrenme kartını açar (tanım + örnek + karşılık).
    - İpuçları `content.db`'de tür etiketli ayrı satırlar olarak saklanır (`hint_types`, `hints`).
    - Hangi ipucunun ücretsiz, reklamlı ya da jetonlu olacağına Flutter karar verir; veritabanında fiyat tutulmaz.
    - İpucu cevabı ele vermemeli:
      - Tarifte aynı kökten kelime yasak (caller → call).
      - Karşılık cevaba çok benziyorsa (raket → RACKET) `gives_away=1` işaretlenir.
16. **Bulmaca sonu özet popup'ı.** Her bulmaca bitince grid'deki her kelime için ana dil karşılığı ve hedef dildeki örnek cümle gösterilir.
    - Yeni tablo gerekmez: `puzzle_words` → `translations` (rank 1) + `examples` (rank 1).
    - Bonus kelimeler özete girmez (anlamları puzzle'a bağlı değil).
    - Örnek cümle bağlamdan tahmin edilebilir olmalı, çünkü hem özet hem boşluklu ipucu aynı cümleyi kullanıyor.
17. **Model ve fiyat kontrolü (2026-10-11):** Config'teki modeller ve fiyatlar hâlâ geçerli.
    - `deepseek-flash` (DeepSeek-V4.1-Flash): giriş 0,30 / çıkış 1,20 $ (yoğun saat); yoğun saat dışı yarı fiyat. Yoğun saat: hafta içi 01–04 ve 06–10 UTC.
    - `gpt-6-luna`: 0,10 / 0,50 $.
    - Sol'un güncel adı `gpt-6.1-sol` (2 / 10 $).
    - Alternatif hakem `deepseek-v4-pro`: 1,32 / 3,96 $ (yoğun saat).

## v2 veri modeli — 2026-10-11 (kullanıcı onayı, koda geçti)

18. **Yazılış + anlam modeli.** `words` (lang + lemma) birimdir; anlam aşaması bir kelimenin tüm sözcük türlerini birlikte görür. Her anlamın kendi POS'u ve CEFR'i var. `lexemes` (lemma + pos) artık sadece kaynak kaydı.
    - Kelime başına en fazla 4 anlam (`limits.max_senses_per_word`).
    - Prompt'lar: `senses_propose.v3`, `senses_vote.v3`, `senses_merge.v2`.
    - Birleştirilen grubun POS'u: iki öneri aynıysa o; değilse kaynak listede önce gelen (en düşük kaynak seviyesi) POS.
19. **Anlam bölme kuralı:** Anlam ancak belirgin şekilde farklıysa bölünür. Pratik test: öğrenci iki anlamı çoğu dilde farklı kelimelerle çevirir mi? (needle → 1 anlam, bank → 2 anlam). Aynı anlamın farklı POS'ları tek anlamdır.
20. **Kavram katmanı:** Her onaylı anlam bir `concepts` satırına bağlanır. v1'de anlam başına bir kavram, AI çağrısı yok. Kavram anahtarı `en.bank.money_institution`. İkinci hedef dil eklenince kavram eşleme adımı yazılacak.
21. **İpucu güvenliği (içerik aşaması):** Tanımda kelimenin kendisi, çekimleri ve aynı aileden kelimeler deterministik olarak reddedilir (caller → call). Örnek cümle, kelime boşlukla değiştirilince tahmin edilebilecek bağlam içermeli. Prompt'lar: `content_generate.v2`, `content_audit.v2` (yeni kontrol: `example_gives_context`), `content_arbiter.v2`. `examples.form_used` saklanır (boşluklu cümle için).
22. **Çalışma veritabanı** `build/pipeline_v2.db`. Eski `build/pipeline.db` (pilot 1–2) dokunulmadan duruyor; kod eski şemalı dosyayı açmayı reddeder.
23. **Kalıcı ID'ler:** `data/id_registry.tsv` (word / sense / concept / example). `content.db`'deki ID'ler buradan gelir, asla değişmez ve tekrar kullanılmaz. Yayından önce sense ID'si sense_key'e bağlı; yayından sonra yayınlanmış anlam silinmez, `retired` olur.
24. **`export` komutu:** `dist/content.db` (içerik şeması v2) ve `dist/content_summary.txt` yazar. Sadece içerik aşaması `done` olan ve tanım + örnek + her ana dil için birincil karşılığı olan anlamlar girer. Curricula ve puzzles tabloları şimdilik boş oluşturulur.
25. **Pilot 3 = aynı 92 kelime** (`data/pilot/pilot_words_v1.txt`, pilot 1–2'deki 100 lexeme'in yazılışları). Komut: `python -m wabeely run --pilot`.

## Pilot 3 sonrası — 2026-10-11 (kullanıcı onayı, koda geçti)

Ayrıntılar `docs/findings/pilot_3_findings.md` dosyasında.

26. **Çeviri parmak izi.** `senses_propose.v4` her anlam için tr/de/es karşılık verir.
    - Aynı kelimenin iki anlamı bu dillerin en az 2'sinde aynı karşılığı alıyorsa kod birleştirir. Bu oylamadan önce olur ve ek çağrı gerektirmez.
    - Birleşen aday `sense_candidates`'te `status='merged'`, `merged_into=<anahtar>` olarak durur.
    - Ayar: `senses.fingerprint_langs`, `senses.fingerprint_min_shared`.
    - Örnekler: needle (iğne/Nadel/aguja) tek anlam olur. chicken kuş/et (tavuk ama Huhn/Hähnchen, gallina/pollo) iki anlam kalır.
27. **Daha sıkı oylama (`senses_vote.v4`).** İlk anlamdan sonraki her aday için "emin değilsen atma" kuralı uygulanır. Phrasal/sabit ifade (bank on, in the pipeline, the Pill), bölgesel/teknik/argo (pulse = baklagil) ve yakın tekrar (parmak izine bakarak) atılır. Öneri prompt'undaki örnek 4 değil 2 anlamlı (bank).
28. **İpucu sızıntısı.**
    - Örnek cümlede hedef kelime dışındaki aynı aileden ya da kelimeyle biten sözcük (mail → email) deterministik olarak reddedilir. Pilot 3 verisinde sadece bu tek örneği yakaladı, yanlış alarm yok.
    - `gives_away` eşiği 0,70 (türbülans, inisiyatif artık işaretleniyor; plaka değil).
    - Boşluklu cümlede cevabı ele veren kelime kalırsa ipucu `gives_away=1` olur.
29. **Pipeline şeması v4:** `sense_candidates.fingerprint` ve `merged_into` kolonları eklendi. Mevcut `pipeline_v2.db` açılınca bu kolonlar otomatik eklenir.
30. **Tanım/örnek üreticisi kalıcı anahtarla seçilir.** Seçim `sha256(lemma:sense_key)` paritesiyle yapılıyor, artık sense_id ile değil.
    - Eskiden `--redo` sonrası sense_id değiştiği için üretici model değişebiliyor, önbellek kaçıyor ve testler arada bir başarısız oluyordu.
    - Artık aynı anlam her zaman aynı modele gider ve tekrar çalıştırmada önbellekten gelir.

## Pilot 4 sonrası — 2026-10-11 (kullanıcı onayı: "kusursuz veri seti")

Ayrıntılar `docs/findings/pilot_4_findings.md` dosyasında.

31. **Parmak izi birleştirmesi oylamadan sonra.** Sadece onaylı adaylar arasında yapılıyor ve en yaygın olan (oylardaki commonness) tutuluyor. Pilot 4'te oylamadan önce yapılıyordu; derby'nin tüm anlamları bu yüzden kaybolmuştu. Birleşen aday oylarını saklar ve `status='merged'` olur.
32. **4 dil, eşik 3.** `senses_propose.v5` = v4 + Fransızca. `fingerprint_langs: [tr, de, es, fr]`, `fingerprint_min_shared: 3`. band (şerit / müzik) gibi Almanca–İspanyolca eşsesli tesadüfler artık birleşmez. needle (iğne/Nadel/aguja/aiguille) birleşir.
33. **Kardeş anlam metinleri farklı olmalı:** Aynı kelimenin başka bir anlamının tanım ya da örneğiyle kelime örtüşmesi (Jaccard) ≥ 0,6 ise deterministik geri bildirimle yeniden yazdırılır.
34. **ABD yazımı tanım ve örnekleri de kapsar** (karar 2'nin devamı).
    - Kurallar veri olarak `languages/en.yaml → spelling` altında (`words`, `stems`, `ise_stems`).
    - Hedef kelimenin kendi biçimleri hariç tutulur.
35. **Tanım biçimi:** Export'ta son nokta atılır. İlk kelime sözlükteki sıradan bir kelimeyse küçük harfle başlar.

## Pilot 5 sonrası — 2026-10-11

Ayrıntılar `docs/findings/pilot_5_findings.md` dosyasında. Elle kontrol: 50 anlamın 47'si doğru (%94); 3 hata da çeviriden.

36. **Parmak izi birleştirmesinde ana dil şart.** 4 dilin en az 3'ü ortak olmalı VE bu dillerin içinde her zaman ana dil(ler) bulunmalı (`senses.fingerprint_required: [tr]`). Sebep: free "müsait" ile "özgür" ve initiative "girişim" ile "inisiyatif" birleşmişti, çünkü Almanca/İspanyolca/Fransızca iki anlam için aynı (çoğu zaman İngilizceyle aynı kökten) kelimeyi kullanıyor. Türkçe iki anlamı ayırıyorsa öğrenci için iki ayrı anlamdır.
37. **Anlam sınırında eşitlik bozma:** `max_senses_per_word` aşılınca commonness eşitse düşük CEFR seviyesi kalır (right: "exactly" A2, "suitable" B1'in önüne geçer).
38. **Fiil tanımları "to" ile başlar.** Deterministik kontrol, kural `languages/en.yaml → definition.verb_prefix` altında veri olarak duruyor (head, plant, steal).
39. **Çeviri örnek cümleden SONRA ve onu görerek yapılır.** Bulmaca sonu özeti karşılık ile örnek cümleyi yan yana gösterdiği için karşılık o cümleye uymak zorunda.
    - `translate.v2`, `translate_check.v3` ve `translate_arbiter.v2` örnek cümleyi ve kelimenin diğer anlamlarını görür.
    - Çevirmen, başka bir anlamla aynı genel kelimeye düşüyorsa ve doğal, daha özel bir karşılık varsa onu seçer. Eskimiş kelimeler istenmez.
    - Pilot 5'teki hatalar: figure "vücut şekli" (cümlede siluet), shadowy "gizemli" ("shadowy deals"), grocery "bakkaliye", match "uyum sağlamak" (ayakkabı ceketle uyuyor).
    - **Alternatif karşılık sadece iki çevirmen de önerdiyse tutulur** (birincil ya da alternatif olarak); en fazla 3 tane. Hakem kararlarında hakemin alternatifleri kullanılır.
40. **Kardeş anlamlarda farklı birincil karşılık (export).**
    - Durum: bir anlamın birincil karşılığı daha yaygın bir kardeşininkiyle aynı, ama kendi doğrulanmış alternatifleri arasında boşta olan ve cevabı ele vermeyen bir karşılık var.
    - Kural: o alternatif birincil olur, eski birincil 2. sıraya iner.
    - Pilot 5 verisinde 3 değişiklik: head "leader" baş → yönetici, face "surface" yüz → ön yüz, compete "rival" yarışmak → rekabet etmek. target ("hedef" ×2) gibi alternatifi olmayanlar aynı kalır.
    - `content_summary.txt` değişenleri listeler.
41. **CEFR seviyesi kaynağı izler.** Ana anlamın seviyesi CEFR-J/Openjam'den gelir (widely A2, turbulence B1). Bazıları EVP'ye göre düşük görünse de bu bilinçli bir karar: lisanslı kaynak esas alınıyor.

## Pilot 6 sonrası — 2026-10-11

Ayrıntılar `docs/findings/pilot_6_findings.md` dosyasında.

42. **Çeviride öncelik sırası: önce anlam, sonra örnek cümle** (`translate.v3`, `translate_check.v4`, `translate_arbiter.v3`).
    - Karşılık, anlamın genel ve sözlük tipi karşılığı olmalı: 1–3 kelime, açıklama değil. Örnek cümleyle de çelişmemeli.
    - Pilot 6'da v2 bazı karşılıkları sadece örneğe uydurdu: cease "dinmek" (The rain ceased), band "yüzük", collapse "katlayıp düzleştirmek".
    - Hakem çoğunlukla dar ya da uzun olanı seçmişti. Artık ikisi de doğruysa kısa ve genel olan kazanıyor.
    - Prompt'taki hata örnekleri pilot listesinde olmayan kelimelerden seçildi (wash, flatten, strap); pilot ölçümü şişmesin diye.
43. **Yazım varyantı alternatif sayılmaz** (siluet/silüet, mahkum/mahkûm).
    - Şapka atılınca eşitse ya da 5+ harfli, ilk 3 harfi aynı ve tek harf farklıysa alternatif listesinden düşer.

## Pilot 7 sonrası — 2026-10-11

Ayrıntılar `docs/findings/pilot_7_findings.md` dosyasında. Birincil karşılıklarda açık hata kalmadı; pilot aşaması kapandı.

44. **Hakemin alternatifleri de iki model onayı ister.** Hakemin önerdiği alternatif ancak çevirmenlerden en az biri de önermişse tutulur (3 modelin 2'si). Pilot 7'de hakem tek başına "afedersin" yazım hatasını eklemişti. Önbellekten (API'siz) denendi: birincil karşılıkların hiçbiri değişmedi, sadece alternatif listeleri temizlendi ("afedersin", "bakkaliye" düştü).
45. **Pilotlardan sonra ölçek testi.** Tam çalıştırmadan önce `--limit 500` ile tabakalı 500 kelime çalıştırılır.
    - Amaç: pilot listesinde olmayan sorunları görmek (çok anlamlı A1 fiilleri get/take/make, fonksiyon kelimeleri, rate limit).
    - `run.concurrency`: 10.

## 500 kelimelik ölçek testi sonrası — 2026-10-11

Ayrıntılar `docs/findings/scale_500_findings.md` dosyasında.

46. **Bilinen model kaymaları doğrulamadan önce onarılır** (`llm/schemas.py → REPAIRS`). DeepSeek `translate_check`'te "better" alanına own/proposed/equal yerine çevirinin kendisini yazdı ("müfettiş", "sahip"); 6 deneme de başarısız oldu ve 2 kelime düştü. Değer own ya da proposed ile aynıysa ona çevrilir, değilse "equal" sayılır. Şema ve prompt değişmediği için önbellek bozulmaz.
47. **Kardeş anlamlarda birincil karşılığı zorla farklılaştırma kapandı** (karar 40 geri alındı, `export.distinct_primaries: false`).
    - 500 kelimede 32 değişikliğin yaklaşık yarısı daha kötü bir kelime seçti: family "aile" → "grup", devil "şeytan" → "canavar", wrong "yanlış" → "kötü", place "yer" → "koltuk".
    - Türkçe iki anlam için aynı kelimeyi kullanıyorsa aynı karşılığı göstermek doğrudur. `translate.v3` diğer anlamları zaten görüyor.
48. **Tanımlıklar (a, an, the) içerik almaz** (`languages/en.yaml → content_skip`). Türkçede kelime karşılıkları yok; "belirli tanımlık" gibi sözlük dışı karşılıklar çıkıyordu. Diğer dilbilgisi kelimeleri (zamirler, edatlar, would/should…) kalır.
49. **İçerik prompt'ları v3** (`content_generate.v3`, `content_audit.v3`, `content_arbiter.v3`):
    - **Örnek tanımı tekrar etmez.** "She wore a dress with a top and skirt joined together" gibi cümleler çıkıyordu. Boşluklu cümle üçüncü ipucu (tanım ve karşılıktan sonra), kelimeyi tek başına belli etmesi gerekmez.
    - **Hassas konu politikası:** kelime zaten din, siyaset, savaş, suç ya da hastalık alanındaysa nötr ve olgusal cümle serbest (monk, Christianity, revelation incelemeye düşüyordu). Saldırgan, ayrıntılı şiddet içeren, cinsel ve nefret içerikli cümle yasak.
    - **Hakem otomatik kontrol hatalarını mutlaka düzeltir ve anlamı değiştirmez.** conversion "din değiştirme" örneği vejetaryenliğe kaydırılmıştı.
    - Prompt örnekleri test setinde olmayan kelimelerden seçildi (coat, aunt, classroom, Buddhism).
50. **Deterministik kontroller:**
    - Örnekte kelime tam bir kez geçer ("Workers bottle juice in sealed bottles" iki boşluk üretiyordu).
    - Ön ekli düzensiz fiiller tanınır (undo → undid, mislead → misled, overcome → overcame).
51. **Tam çalıştırma:**
    - `run.concurrency: 16`, `run.max_cost_usd: 15`.
    - Önce aynı 500 kelimeyle v3 doğrulaması (`run --limit 500 --redo`), sonra `run --redo` ile tüm kelimeler. Daha önce yapılmış anlam aşaması önbellekten gelir.
    - Bütün veri aynı prompt sürümleriyle üretilir.

## İçerik v3 doğrulaması sonrası — 2026-10-11

52. **v3 kabul edildi, tam çalıştırma `run --redo`.**
    - Aynı 500 kelimede ilk denetimden geçme %81,6 → %91,7, içerikte hakem %8 → %2, inceleme kuyruğu 11 → 2, tanımı tekrar eden örnek 27 → 7.
    - Ayrıntılar `docs/findings/scale_500_v3_findings.md` dosyasında. 6 dil maliyet modeli `docs/findings/cost_model_multilang.md` dosyasında.
53. **Tam çalıştırmadan sonra Claude incelemesi.**
    - Bütün anlamlar partiler halinde Claude'a okutulur; sadece hatalar düzeltme önerisiyle döner.
    - Düzeltmeler deterministik kontrollerden geçer ve `decided_by='claude_review'` olarak pipeline veritabanına yazılır, sonra export edilir.
    - Paralel ajanlar kullanılacaksa kullanıcının açık onayı gerekir (kullanım limiti).

54. **C1 şimdilik content.db'ye girmez** (kullanıcı kararı, 2026-10-11).
    - Pipeline C1 kelimelerini yine işler (maliyeti yaklaşık $0,4); veri saklanır.
    - Export'ta `export.levels: [A1, A2, B1, B2]` ile seviye bazında süzülür: anlam seviyesi C1 olan anlamlar dışarıda kalır. Openjam'den gelen bir kelimenin B2 sayılan anlamı içeride kalır.
    - Sebep: C1 kaynağı (Openjam) sıklıktan türetilmiş ve zayıf; yaklaşık %30'u özel isim. Tam çalıştırmada yalnızca 300–450 C1 anlamı bekleniyor, bu yüzden bulmaca seviyesi ince kalırdı.
    - İleride listeye C1 eklenip `export` çalıştırılarak geri getirilir; daha iyi bir C1 kaynağı bulunursa yeniden üretilir.
    - Kalıcı ID'ler ilk export edildikleri anda verilir.

## Claude incelemesi — 2026-10-12

55. **Bitmiş veri seti Claude ile tam incelendi.**
    - 11.310 anlam, inceleyici ve ikinci kontrol ajanları.
    - 1.220 düzeltme `wabeely apply-fixes` ile uygulandı; her düzeltme deterministik kontrolden geçti ve `manual_fixes` tablosuna kaydedildi (`decided_by='claude_review'`).
    - Düzeltme dosyaları (`reports/claude_fixes*.jsonl`) kalıcı kayıttır; `run --redo` sonrasında tekrar uygulanır.
    - Model kaymaları için ek onarım: `senses_vote`'ta fazladan anahtar.
    - Sonuç: 6.682 kelime, 11.132 anlam (A1–B2). İnceleme kuyruğu 0. Toplam API maliyeti $10,99.

## Repo düzeni — 2026-10-14

56. **İki repo, yerel Claude Code.**
    - `vocbee-database` (bu repo): pipeline, prompt'lar, kararlar, bulgular, düzeltme kayıtları. Çıktısı `dist/content.db`.
    - `vocbee-app`: Flutter uygulaması. `content.db`'yi `assets/db/content.db` olarak taşır; şema ve veri sözleşmesi orada `docs/content_db.md`.
    - Git'e girmeyen ama saklanması gerekenler: `.env`, `build/pipeline_v2.db` (LLM önbelleği; ayrıca yedeklenir).
    - Bulmaca/eşleştirme dengesi açık konu: son veriyle tahmin ~700 bulmaca / ~5.080 eşleştirme (`docs/findings/puzzle_estimate_2026-10-14.md`). Kullanıcı uygulamanın kompakt ve bulmaca ağırlıklı olmasını istiyor; karar verilmeden bulmaca aşaması kodlanmaz.

## A1 geliştirme fazı — 2026-10-15 (kullanıcı kararı)

57. **5 dil × 5 dil, A1 ile başla; uygulama önce, veri en son.**
    - Diller: EN, TR, DE, ES, FR; her biri hem ana dil hem hedef dil (20 çift).
    - TR → EN mevcut haliyle A1–B2. Diğer 19 çift şimdilik sadece A1.
    - Uygulama seviye listesini veriden okur (o çiftte o seviyede çevirisi olan anlam var mı); sabit kural yazılmaz.
    - Geliştirme fazında lisansı ticari kullanıma uygun olmayan A1 listeleri de kullanılabilir (Goethe A1, FLELex/ELELex/DAFlex, OCR GCSE Turkish, TheLernen). `SOURCE.json`'da "DEV ONLY" yazar; yayından önce değiştirilir ya da izin alınır.
    - Sıra: uygulama (çok dilli test veritabanıyla) → pipeline'ın çok hedefli hale gelmesi → A1 listeleri → ücretli üretim. Plan: `docs/plan_a1_multilang.md`.
    - Dil profilleri taslak: `languages/de.yaml`, `es.yaml`, `fr.yaml`, `tr.yaml` (hedef alanları). Çarkta aksanlar, Türkçe fiil biçimi ve artikel gösterimi için varsayılanlar planda; kullanıcı onayı bekliyor.

58. **Hedef dil gösterim kararları (kullanıcı, 2026-10-15):**
    - **Çark ve ızgara (`play_form`):** FR tüm aksanlar atılır (œ → OE); ES á é í ó ú ü atılır, Ñ ayrı harf; DE Ä Ö Ü ayrı harf, ß → SS; TR tüm Türkçe harfler ayrı (Ç Ğ I İ Ö Ş Ü), şapkalı â î û → A I U. Asıl yazım özet, kelime kartı ve ipuçlarında görünür.
    - **Türkçe fiiller (güncellendi aynı gün):** çark ve ızgarada **-mak/-mek atılmış kök**: gelmek → GEL, okumak → OKU, yazmak → YAZ. Sözlük biçimi (`words.lemma` = gelmek) özet, kelime kartı ve çevirilerde kalır. Sadece `pos = verb` için uygulanır (kaymak, yamak gibi isimler etkilenmez). 3 harften kısa kökler (ye, iç, al, ol, et, de) çarka girmez, eşleştirmeye gider. Kök bir isimle aynı olabilir (yaz, gül, at); anlam `sense_id` ile ayrıldığı için sorun değil, aynı bulmacaya ikisi birden konmaz.
    - **Artikel:** bulmacada (çark/ızgara) gösterilmez. İpucu, özet ve kelime kartında isteğe bağlı gösterilebilir (der Tisch); öncelikli değil. Veri `senses.grammar.gender` olarak her durumda üretilir.

## Bulmaca aşaması — 2026-10-17 (kullanıcı kararı)

59. **Bulmacalar üretildi; uygulama bulmaca ağırlıklı.**
    - Oran: **2 bulmacada 1 eşleştirme** (uygulamada `PathConfig.matchingEvery = 2`). Karar 12 ile uyumlu.
    - Karar 9'daki "her kelime seviyesinde en az 3 kez görünür" **esnek hedef**: tutmazsa 2'ye inebilir; bulmaca ritmi önceliklidir (karar 12 ile çelişkinin çözümü, karar 56'daki açık konu kapandı).
    - Boyut: çark **5–7 harf**, bulmaca başına **4–8 kelime**, ızgara en fazla **9 × 9** (`config.yaml → puzzle`).
    - Kurallar 7, 10, 13, 14 aynen: seviye başına en fazla 3 kullanım, en az 2 hedef kelime, en fazla 1 üst seviye kelime, komşu seviyeden en fazla %15 × N ödünç.
    - **Anlam bazlı:** bir kelime, anlamı olduğu her seviyede o seviyenin en yaygın oyuna uygun anlamıyla yer alabilir (ör. row A1 "sıra"; B2'de kendi B2 anlamıyla). Bu yüzden toplam ~700 tahmininden fazla.
    - **Kalıcı ID:** `dil_no × 1 000 000 + seviye_no × 10 000 + sıra` (en A1 → 1 010 001). Bulmacalar `data/puzzles/<dil>.json`'a dondurulur; `export` bu dosyayı content.db'ye kopyalar. `puzzles --force` yeniden üretir ve ID'leri değiştirir (uygulamadaki ilerleme eşleşmez) — yalnızca bilerek.
    - Seviye içi sıra kolaydan zora: küçük çark, az kelime önce.
    - Sözleşme: `vocbee-app/docs/puzzle_data_contract.md`; her bulmaca yazılmadan önce `check_puzzle` ile denetlenir.
    - Sonuç: content.db **1.1.0-en-tr**, 1.182 bulmaca (A1 137, A2 315, B1 448, B2 282). Ayrıntı: `docs/findings/puzzles_2026-10-17.md`.

## Kapsam: 5 dilli son veritabanı — 2026-10-17 (kullanıcı kararı)

60. **Tüm çiftlerde A1–C1, ticari kaynaklar** (karar 57'deki "diğer 19 çift sadece A1" kalktı). Görev tanımı: `docs/task_full_multilang_db.md`, ilerleme: `docs/progress_multilang.md`.
    - Tek, son `dist/content.db`: 20 çift (EN, TR, DE, ES, FR her biri ana dil ve hedef dil), her çiftte A1–C1.
    - TR → EN: mevcut A1–B2 verisi (1.1.0-en-tr, incelenmiş, 1.182 bulmaca) korunur; üstüne C1 eklenir. EN kelime, anlam ve bulmaca ID'leri değişmez.
    - Seçimi belirleyen kelime listesi kaynakları ticari kullanıma açık ve share-alike'sız olmalı. Openjam (wordfreq kökenli, CC BY-SA) C1 kaynağı olmaktan çıkar (karar 1 ve 54'teki sorun).
    - Karar 57'deki DEV ONLY listeler (Goethe, CEFRLex, OCR, TheLernen) son seçimi belirlemez.
    - Görev 1 bulguları: `docs/findings/commercial_wordlists_2026-10-17.md`.

61. **Ticari kelime listesi kaynakları ve aday seçimi** (Görev 1, kullanıcı onayı 2026-10-17). Ayrıntı: `docs/findings/commercial_wordlists_2026-10-17.md`.
    - Seçimi belirleyen kaynaklar:
      - kavram köprüsü (kendi verimiz; seviye CEFR-J'den);
      - sıklık: Tatoeba (CC BY 2.0 FR, ağırlık 0,5), Common Voice cümleleri (CC0; Vikipedi cümleleri dahil, 0,25), Google Books Ngram 2020 (CC BY 3.0, 0,25; TR'de yok);
      - doğrulama: Wikidata Lexemes (CC0) ve TR için Zemberek sözlüğü (Apache 2.0).
    - Seviye çapası: köprü seviyesi, sıklıkla en fazla ±1 kayar, köprü en fazla B2 verir. C1 = B2 sınırından sonraki en sık 1.500 lemma/dil (EN dahil; Openjam'in yerine).
    - Kuyruk (hiçbir lisanslı derlemde sık geçmeyen köprü kelimeleri) ve bileşimsel çok kelimeli ifadeler üretime girmez; dosyada `tier=tail` olarak durur. Çekirdekteki çok kelimeli ifadeler sadece eşleştirme içindir.
    - DE/ES/FR isim cinsiyeti: Wikidata + artikel sayımı (`tools/corpus_grammar.py`). Bu bir ipucudur; son değeri anlam aşaması verir.
    - CEFRLex ve Leipzig izni beklenmez. İzin gelirse ek seviye/sıklık sinyali olur. E-posta taslakları: `docs/findings/permission_emails_2026-10-17.md`.
    - Çekirdek: TR 9.859, DE 9.133, ES 8.989, FR 8.712, EN C1 1.500 (`data/derived/candidates/<dil>.tsv`).

62. **Dile göre parametreli prompt sürümleri** (Görev 2 / G4, 2026-10-17; kullanıcı isteği: "yeni prompt sürümlerini yaz, eskiler değişmesin").
    - **Yeni sürümler** (TR/DE/ES/FR hedefleri, `config.yaml → prompts_multitarget`):
      - `senses_propose.v6`, `senses_vote.v5`;
      - `content_generate.v4`, `content_audit.v4`, `content_arbiter.v4`;
      - `translate.v4`, `translate_check.v5`, `translate_arbiter.v4`.
      - `senses_merge.v2` ve `senses_arbiter.v1` dilden bağımsız olduğu için aynen kalır.
    - **EN hedefi eski sürümlerde kalır** (v5/v4/v3). Aşamalar yeni değişkenleri her zaman verir, ama eski prompt'larda bu yer tutucular yok. İşlenmiş metin, dolayısıyla `pipeline_v2.db` önbellek anahtarı değişmez (`tests/test_prompts_multitarget.py`).
    - **Dile özgü metinler** kodda değil, `languages/<dil>.yaml` içinde (`wabeely/prompt_vars.py` okur):
      - `prompt` (hedef dil olarak): örnek kelime ve çıktı, CEFR rehberi, tanım kuralları, kelime ailesi örnekleri, kötü/iyi örnek cümleler, örnek uzunluğu (TR 4–10, diğerleri 5–12), cinsiyet kuralı;
      - `translation` (ana dil olarak): biçim notu ve tipik hatalar.
    - `sense_key` ve `gloss` her dilde İngilizce kalır; diller arası ortak kavram anahtarı bunlar.
    - Kaynak listesi POS vermediyse ("unknown") modeller POS'u ortak kümeden seçer (`prompt_vars.allowed_pos`).
    - **Cinsiyet:** `content_generate.v4` DE/ES/FR isimleri için `gender` üretir (DE m/f/n, ES/FR m/f). Denetimde `gender_ok` kontrolü var. Deterministik kontrol: isimde cinsiyet zorunlu, ES/FR'de n yok. Değer `senses.grammar = {"gender": …}` olarak saklanır (pipeline şemasına `senses.grammar` kolonu eklendi). Aday listesindeki Wikidata/artikel cinsiyetiyle karşılaştırma G5'te yapılacak.
    - **İngilizce ana dilde fiil biçimi:** "to wash" ("to" + yalın biçim). Bunu Claude seçti; kullanıcı değiştirebilir.
    - **Prompt örneklerinde kullanılan kelimeler pilot listelerine konmaz:**
      - en: bank, coat, aunt, caller, teacher, classroom, Buddhism, wash, peel, strap;
      - de: Bank, Mantel, Tante, Lehrer, Klassenzimmer, fahren;
      - es: banco, abrigo, tía, enseñar, panadería, cocinar;
      - fr: glace, manteau, tante, enseigner, boulangerie, cuisiner;
      - tr: yüz, palto, teyze, öğretmen, yazar, gözlük, yıkamak, düzleştirmek, kayış.
      - Ayrıca her dilin CEFR rehberindeki örnek kelimeler.
    - **Parmak izinde zorunlu dil** (G1): EN hedefinde tr (karar 36), diğer hedeflerde en. Kullanıcı onayı bekliyor.

63. **Çok dilli morfoloji, deterministik kontroller, pilot listeleri** (Görev 2 / G5–G6, 2026-10-17; kullanıcı kararı: "UniMorph yerine Wikidata biçimleri (CC0)").
    - **Morfoloji** (`wabeely/morph/`):
      - DE/ES/FR: Wikidata Lexeme biçimleri (CC0, `data/derived/wikidata/<dil>_forms.tsv`) + kurala dayalı yedek. DE'de çoğul/ümlaut, çekim, ayrılabilen önek; ES'te -ar/-er/-ir tabloları ve enklitikler; FR'de -er/-ir/-re ve dişil/çoğul.
      - TR: Zemberek çözümleyicisi (zeyrek, MIT). Yedek kural: ünsüz yumuşaması, ünlü düşmesi, fiil kökü.
      - UniMorph ve Vikisözlük (CC BY-SA) hiç kullanılmıyor. Böylece derleme kontrollerinde de share-alike kaynak kalmadı.
      - Arayüz `morph.is_form(dil, token, lemma)`: Türkçede biçimler listelenemediği için kontroller bu soruyu soruyor. EN davranışı aynı.
    - **Kontroller** (`wabeely/checks.py`):
      - FR elizyonda kelime kesme işaretinden sonra gelir (l'eau → eau); EN ve TR'de önce.
      - DE birleşik kelimeler aynı aile sayılır (Klassenzimmer ~ Klasse/Zimmer, Bankkonto ~ Bank).
      - Fiil tanımı biçimi `languages/<dil>.yaml → definition`: TR -mak/-mek, DE -en/-n ile biter; ES/FR mastarla başlar.
      - Örnek uzunluğu `prompt.example_length`'ten (TR 4–10).
    - **Cloze ve vurgu aralığı** (`hints.word_spans`): TR/DE/ES'de kelime + ekleri birlikte (yüzümü, Ankara'ya), FR'de elizyondan sonrası (l'____), EN eskisi gibi (____'s).
      - EN'in 11.132 örneğinde cloze çıktısı eski fonksiyonla birebir aynı (regresyon kontrolü yapıldı).
      - Pipeline `examples.highlight_start` / `highlight_end`: karakter konumu, 0 tabanlı, bitiş hariç.
      - **content.db ve uygulama sözleşmesine eklenmesi G8'de.** `vocbee-app/docs/content_db.md` güncellemesini uygulama tarafı yapar (bu repo vocbee-app'e yazmaz). Dart UTF-16 kullanıyor; bu dillerde BMP dışı karakter olmadığı için konumlar aynı.
    - **Cinsiyet ipucu:** aday listesindeki cinsiyet ve sıra ingest ile `words.extra`'ya taşınır. Model cinsiyeti ipucuyla uyuşmazsa `gender_hint` karşılaştırması kaydedilir ve inceleme kuyruğuna `gender` türünde bir satır eklenir (`wabeely review`: accept = modelinki, edit = `translation` sütununa m/f/n). Belirsiz ipucu (der/die/das Band) kullanılmaz.
    - **Kelime düzeyi play_form** (`LanguageProfile.word_play`): TR'de en yaygın anlam fiilse kök (KAY), isimse tam kelime (KAYMAK). Diğer okumanın anlamları çarka girmez. Export'ta kullanılacak (G8).
    - **Hedef başına rapor:** `reports/report_<dil>.txt`, `check_50_senses_<dil>.csv`. EN dosyaları değişmez.
    - **Pilot listeleri** `data/pilot/pilot_words_<dil>.txt` (`tools/make_pilot_lists.py`):
      - 90 kelime, seviye başına 18;
      - içerik: çok anlamlı köprü kelimeleri, diğer köprü kelimeleri, sadece sıklıktan gelenler, varsa 2 çok kelimeli ifade;
      - karar 62'nin prompt örnek kelimeleri hariç;
      - `targets.<dil>.pilot_list`.

64. **`senses_vote.v6` ve TR aday düzeltmeleri** (Görev 2, TR pilot 1 bulguları, kullanıcı onayı 2026-10-17; `docs/findings/pilot_tr_1_findings.md`).
    - `senses_vote.v6`: kelimeden türemiş başka bir kelimeye ait anlam tutulmaz (görüş ~ görüşme). Örnek her dilde satış ~ satıcı (`languages/<dil>.yaml → prompt.derived_word_example`). Tüm yeni hedeflerde (`prompts_multitarget`) geçerli; EN eski sürümünde kalır.
    - TR aday listesi (`tools/build_candidates.py`):
      - Sıklıktan gelen ve Tatoeba'da en az %90 oranında etmek/olmak ile geçen kelime bileşik fiil olarak alınır (empoze → empoze etmek; 66 kelime). "olarak" sayılmaz.
      - Yanlış bitişik yazım (birgün, herşey) yalnızca ayrı yazımı da aday olduğunda düşer (birtakım, binyıl gibi doğru kelimeler kalır).
      - `languages/tr_game_blocklist.txt`: bulmaca çarkına girmeyecek kelimeler.
    - DE çok kelimeli ifadeler: sadece sözlükte isim olan parça büyük harfle yazılır (heute Abend, Rad fahren); sözlükte ya da sıklık listesinde tireli biçim varsa tire geri gelir (E-Mail).
    - Pilotlar (TR 2, DE, ES, FR): model uyuşması %92–94, elle kontrol 47–50/50 (`docs/findings/pilots_multilang_2026-10-17.md`).

65. **Tek content.db, birden çok hedef; kapsam şimdilik TR ↔ EN** (Görev 2 / G7–G9; kullanıcı kararı 2026-10-17: "şimdilik TR EN C1; EN-TR tamamını yapalım … TR ve EN hem anadil hem hedefdil olarak net çalışabilir olmalı").
    - **Kapsam:**
      - EN hedef, TR ana dil: A1–B2 (1.1.0, incelenmiş) aynen kalır, üstüne C1 eklenir;
      - TR hedef, EN ana dil: A1–C1;
      - DE/ES/FR sonraya kaldı. Pipeline DB'leri ve pilotları duruyor; `export.targets`'a eklenince aynı yoldan girer.
    - **Eksik ana dil çevirisi (aşama 3b, `run --natives`):** var olan anlamlara sadece eksik ana dillerin çevirisi eklenir; anlam ve içerik yeniden üretilmez. Prompt sürümü ana dile göre seçilir (`targets.en.prompts_by_native`: EN→TR v3 kalır, EN→DE/ES/FR v4).
    - **Kapatılan kaynak:** ingest, devre dışı kaynağın `lexeme_sources` satırlarını siler. Kaynağı kalmayan kelime export'a girmez; ID'ler silinmez.
    - **Yayımlanmış EN kelimeleri korunur:** 1.x'te yayımlanmış ama yalnızca Openjam'den gelen EN kelimeleri (`data/id_registry.tsv`) lisanslı bir sıklık kaynağında (Tatoeba / Common Voice / Ngram) geçiyorsa aday listesine `published` olarak geri girer; bu 148 kelimedir. Kaynağı olmayan 23 kelime düşer (halloween, promising, thai, swiss, thanksgiving …); bunları kullanan dondurulmuş bulmacalar export'ta atlanır. C1 kotası (1.500) bu kelimelerden sonra doldurulur.
    - **Export (`wabeely/export_multi.py`):** `export.targets` doluysa ve `--target` verilmemişse kullanılır. Her hedefin pipeline DB'si salt okunur açılır.
      - Kalıcı ID'ler dil önekli tek `data/id_registry.tsv`'den gelir; EN ID'leri değişmez.
      - content.db'ye yazılanlar: `meta.pairs` (çift başına seviyeler), `languages.is_target` / `is_native`, `attributions` (`export.attributions`: tatoeba, google_books_ngram, common_voice, wikidata; Openjam yok), `words.freq_rank`, `senses.grammar` (cinsiyet), `examples.highlight_start` / `highlight_end`.
      - Eski tek hedefli yol (`export.targets` yok) aynen çalışır (testli).
    - **Bulmacalar:** her hedef dil için ayrı dondurulmuş `data/puzzles/<dil>.json` dosyası. Var olan dosya korunur, yalnızca kapsamadığı seviyeler üretilip sona eklenir (EN: A1–B2'ye C1 eklenir).
      - ID = dil no × 10⁶ + seviye no × 10⁴ + sıra (en 1, tr 2, de 3, es 4, fr 5). Çakışma olursa üretim durur.
      - Izgara anlamının, hedefin tüm ana dillerinde birincil çevirisi olmalı.
    - **İlerleme:** `tools/progress.py [--watch N] [hedefler]` (salt okunur, API yok).
    - **Ölçek çalıştırması (2026-10-17):** EN C1 $2,05; TR A1–C1 $12,51 (9.759 kelime). Uyuşma EN %92,4, TR %91,7; elle kontrol EN 50/50, TR 48/50.

66. **Claude incelemesi: TR hedef ve EN'in 1.1.0 sonrası anlamları** (kullanıcı isteği, 2026-10-18: "TR-EN C1 ve EN-TR A1–C1 tüm kelimeleri tek tek review edeceksin ve sorunlu olanların sorunlarını çözeceksin"). Bulgular: `docs/findings/claude_review_tr_en_2026-10-18.md`.
    - **Yöntem:** Workflow aracı olmadığı için Claude Code alt ajanlarıyla çalışıldı (`tools/review/AGENT_REVIEW.md`, `AGENT_VERIFY.md`). Parti başına bir inceleyici ve şüpheci bir doğrulayıcı; ikisi de partinin tamamını okudu.
      - Sonuçlar `<work>/results/<parti>.review|verify.json` dosyalarına yazıldı, `tools/review/merge_agent_results.py` ile birleştirildi ve `collect_review.py <hedef> <ana dil>` ile toplandı.
      - Kurallar: TR için `RULES_tr.md` (TDK, fiil tanımı mastarla biter, İngilizce karşılık "to" + fiil); EN için `RULES.md` (C1 artık kapsamda).
    - **EN kapsamı:** 1.1.0'da yayımlanmamış her anlam (`build_review_batches.py --new-vs`). 1.1.0'daki anlamlar zaten incelenmişti.
    - **İnceleme kuyruğu:** export'a girmediği için normal partilerde görünmüyor. `tools/review/build_queue_batches.py` ile ayrı partiler oluşturulup ajanla karara bağlandı (`AGENT_QUEUE.md`). Düzeltme ve silmeler `apply-fixes` ile uygulandı, kuyruk satırları `review --import` ile kapatıldı (`apply_queue_decisions.py`).
    - **Uygulanan düzeltmeler:**
      - TR: 1.627 (`reports/claude_fixes_tr.jsonl`) + kuyruk 96 (`claude_fixes_tr_queue.jsonl`);
      - EN: 261 (`claude_fixes_en_c1.jsonl`) + kuyruk 3 (`claude_fixes_en_queue.jsonl`).
      - `run --redo` sonrasında bunlar da yeniden uygulanır (CLAUDE.md kural 7).
    - **Kontrol düzeltmeleri:** TR türemiş fiil biçimleri, büyük İ, form_used geri dönüşü, bağlaçlarda tekrar, zeyrek kilidi (ayrıntı bulgu dosyasında).

67. **OpenAI istem önbelleği: açık (explicit) önbellek noktası** (2026-10-19, kullanıcı isteği: "openai önbelleği de çalışsın").
    - **Bulgu:** TR çalıştırmasında OpenAI'nin 39,4M giriş token'ından yalnızca 1.068'i önbellekten geldi (DeepSeek'te bu oran %78).
      - GPT-5.6 ve sonrasında örtük (implicit) önbellek noktası son kullanıcı mesajının sonuna konuyor. Bizim kullanıcı mesajımız her çağrıda farklı, bu yüzden yazılan önbellek hiç okunmuyor.
      - Ayrıca önbelleğe alınacak önek en az 1.024 görünür token olmalı ([OpenAI prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)). Bizim sistem mesajlarımız tahminen ~250–900 token (karakter/3,6 ile sayıldı).
    - **Uygulandı:** `providers.openai.prompt_cache: explicit` (hakem de devralıyor).
      - İstekte `prompt_cache_options: {mode: explicit}` gönderiliyor ve sistem mesajının sonuna `prompt_cache_breakpoint` ekleniyor.
      - Bu alanlar gönderim anında ekleniyor; yerel LLM önbellek anahtarı değişmiyor, eski sonuçlar geçerli kalıyor.
      - Önbelleğe yazma 1,25 × giriş fiyatından hesaplanıyor (`pricing.cache_write`, `Usage.cache_write_tokens`).
      - Explicit mod, örtük modun her çağrıda yaptığı (ve hiç okunmayan) yazmaları da durduruyor.
    - **Kalan:** Sistem mesajları 1.024 token'ın altında kaldıkça indirim gelmez. Yeni dillerin prompt sürümlerinde sabit kısım ~1.150 token'ın üstüne çıkarılmalı (daha fazla çalışılmış örnekle), ardından küçük bir pilotla önbellek okuması doğrulanmalı. Beklenen kazanç: ~10 bin kelimelik bir çalıştırmada OpenAI giriş maliyeti ~$4 → ~$1.
    - **Doğrulandı (2026-10-19, kullanıcı onayıyla):** `smoke` yerel önbellekten geldiği için API'ye hiç gitmedi. Bu yüzden ayrı bir test yapıldı: aynı uzun sistem mesajı (~1.920 token) ve farklı kullanıcı mesajıyla iki gerçek gpt-6-luna çağrısı, aralarında 60 sn.
      - 1. çağrı: 1.923 token önbelleğe yazıldı, maliyet $0,000248.
      - 2. çağrı: 1.923 token önbellekten okundu, maliyet $0,000027 (~9 kat ucuz).
      - Toplam test maliyeti ~$0,0003. Strict json_schema ile birlikte çalışıyor.

68. **DE prompt sürümleri: çalışılmış örnekler** (2026-10-19, kullanıcı isteği: "DE için yeni prompt sürümlerini hazırla (sabit kısım 1.024 tokenın üstünde, daha fazla çalışılmış örnekle)").
    - **Yeni sürümler:** `senses_propose.v7`, `senses_vote.v7`, `content_generate.v5`, `content_audit.v5`, `translate.v5`. Her biri önceki sürümle aynı, sadece sistem mesajının sonuna "Worked examples" bölümü eklendi. Çıktı şemaları değişmedi.
    - **Örneklerin kaynağı:** `languages/de.yaml → prompt.worked_examples`, metne `wabeely/prompt_vars.py` (`worked_*`) çeviriyor.
      - Kullanılan kelimeler: Schloss, Flasche, schnell, Hand, ging (uygunsuz), Blatt, Wohnung, aufräumen, Fahrer, Glück, Ausflug, Kühlschrank, gemütlich. Hiçbiri DE pilot listesinde yok (testli).
      - Çeviri örneklerinde ana dile göre (en/tr/es/fr) cevap var.
      - İçerik örnekleri deterministik kontrollerden geçiyor (testli).
    - **Boyut ve önbellek:** DE için oluşturulan sistem mesajı ~4.200–5.500 karakter (~1.160–1.530 token), yani 1.024 token minimumunun üstünde (karar 67). Mesaj kelimeden bağımsız, birebir aynı kalıyor (testli).
    - **Kapsam:** Sadece `targets.de` (`config.yaml → prompts_de`, `prompts_multitarget`'ten türetildi). TR/ES/FR eski sürümlerde kaldı, önbellekleri korunuyor. Örnekler diğer dillere de eklenirse aynı sürümler kullanılabilir.
    - **Pilot sonucu (2026-10-19, $0,1112):**
      - OpenAI girişinin %88'i önbellekten geldi (yeni prompt'larda %87–96).
      - Genel uyuşma %94,4'ten %95,1'e, anlam listesi birebir eşleşmesi %38,9'dan %50'ye çıktı.
      - Kelime başı maliyet ~%17 düştü.
      - Ayrıntı: `docs/findings/de_pilot_worked_examples_2026-10-19.md`. Claude incelemesi henüz yapılmadı.

69. **DE Claude incelemesi bulutta, kullanıcının $100 bulut kredisiyle** (2026-10-19). Kullanıcının isteği: "kaliteden ödün vermek istemiyorum", "cloud opus limit bitene kadar yapsın", "buradaki limite ihtiyacım var".
    - **Yöntem:** Repo GitHub'da private (`theibrrr/vocbee-database`). İnceleme partileri `review/de` dalında, `review_inbox/de/` altında; `tools/review/build_cloud_batches.py` ile üretildi.
      - Bulut oturumu `tools/review/CLOUD_REVIEW.md` talimatını izledi: her partide Opus inceleyici ve Opus doğrulayıcı, ikisi de partinin tamamını okudu. Sonuçlar her 4 partide bir push edildi.
      - Pipeline DB'leri bilgisayardan hiç çıkmadı. Uygulama yerelde yapıldı (`apply-fixes`).
    - **Kalibrasyon:** Aynı partide Sonnet, tek bir Opus inceleyiciyle aşağı yukarı aynı seviyede çıktı (Opus'un 7 hatasından 4'ünü yakaladı ve 5 yeni bulgu ekledi). Kullanıcı kalite için Opus'u seçti.
    - **Sonuç:** DE anlamlarının 79 partisinin tamamı incelendi (11.692 anlam).
      - Doğrulayıcı kararları: 1.560 öneriden 1.475 kabul, 60 düzeltilerek kabul, 25 red.
      - Deterministik kontrolden geçemeyen 35 düzeltme yerelde yeniden yazıldı: fiil tanımları mastarla bitmiyordu, örneklerde ayrılabilir fiil bölünmüştü. Toplam 1.535 düzeltme `reports/claude_fixes_de.jsonl` dosyasında.
      - Kredi DE kuyruğunun 28/148 kaydına ve çevirilerin 4/87 partisine (doğrulamasız) yetti.
    - **apply-fixes yeni alanlar:** `translation_<dil>` (ilk ana dil dışındaki çeviriler, ör. `translation_tr`) ve `gender` (sadece isim, m/f/n).
    - **Kalan:** DE kuyruğunun 120 kaydı; EN-DE ve TR-DE çevirileri. Çeviriler için kullanıcı seçici incelemeye yöneliyor: deterministik kontrol + modellerin anlaşamadığı ~%20'lik grubun tamamı + anlaşılan gruptan örneklem.

70. **Her seviyede en az 150 bulmaca: B1–C1'de 9 harfli çark, gevşetilmiş kurallar** (2026-10-19, kullanıcı kararı: "Karma 9 harf").
    - **Neden:** 7 harflik çark ve karar 7/10/14'ün kurallarıyla DE'de çok az bulmaca çıkıyordu: A1 69, A2 213, B1 254, B2 128, C1 12. Almanca kelimelerin yarısından fazlası 8 harf ve üstü (bileşik isimler), bu yüzden çarka sığmıyordu.
    - **Kurallar** (`config.yaml → puzzle`, seviyeye göre `puzzle.levels`):
      - Çark: A1–A2 en fazla 7 harf; B1, B2 ve C1 en fazla 9 harf. Izgara her seviyede en fazla 9 × 9; kuru provada 10 × 10 daha az bulmaca verdi.
      - Bulmaca başına en az 4 kelime, her çark boyunda (önce 6 ve 7 harflik çarkta 5'ti). En fazla 8 kelime (uygulama sözleşmesi).
      - Bir kelime aynı seviyede en fazla 5 bulmacada kullanılabilir (karar 7'de 3'tü).
      - Komşu seviyeden ödünç alma en fazla %25 (karar 14'te %15'ti). C1'de alt seviyeden %50.
      - C1 bulmacasında en az 1 C1 kelimesi (karar 10'da 2'ydi). C1 kelime havuzu küçük; geri kalanı B2'den gelir.
    - **Uzun kelimeler API'siz açıldı:**
      - `limits.word_max_len` 7'den 9'a çıktı, 9 harfe kadar kelimeler artık `play_form` alıyor.
      - Aşama 2c'de bu kelimeler yalnızca uzun oldukları için `game_eligible = 0` yazılmıştı. Modellerin oyu (aile dostu mu, özel isim mi) `sense_candidates` içinde saklı.
      - `tools/refresh_game_length.py --target <dil>` bu oyu geri yazar: anlaşma varsa iki modelin ortak oyu, hakem kararıysa hakemin oyu. Claude kuyruğundan geçmiş anlamlara dokunmaz.
      - Ardından Claude düzeltmeleri yeniden uygulanır (`apply-fixes`).
      - Uzun kelimelerin tanım, örnek, çeviri ve ipuçları zaten vardı ve Claude tarafından incelenmişti (DE: 3.224 anlam açıldı).
    - **Tek dil yeniden üretimi:** `python -m wabeely puzzles --force --lang de`. EN ve TR'nin dondurulmuş bulmacaları ve ID'leri korunur.
    - **Kuru prova (DE, incelenmiş veri, dosyaya yazılmadı):** A1 151, A2 437, B1 1.096, B2 703, C1 179; toplam 2.566.
      - Çark boyu dağılımı: 5 harf 20, 6 harf 203, 7 harf 632, 8 harf 640, 9 harf 1.035.
      - Ortalama kalite 0,67–0,73 (önce 0,73).
      - Simülasyonda EN ve TR'de de her seviye 150'yi geçiyor (EN 3.890, TR 3.773). Ancak bunlar dondurulmuş dosyalar; yeniden üretilirse ID'ler değişir, ayrı karar gerekir.
    - **Uygulama tarafı:** 8–9 harflik çark için `letter_wheel.dart` harf boyutu ayarlanmalı ve sözleşmede (`puzzle_data_contract.md`) çark ile kelime uzunluğu 3–9 olmalı. Not: `docs/findings/puzzles_len9_2026-10-19.md`.
    - **Son DE üretimi:** kuyruk ve çeviri incelemesi bittikten sonra yapılır.
    - **Güncelleme (2026-10-20, kullanıcı kararı):**
      - Her seviyede çark 9 harfe kadar, A1–A2 dahil. Sıralama kolaydan zora: önce küçük çark ve az kelime.
      - Kuru prova (DE): A1 216, A2 691, B1 1.096, B2 706, C1 180; toplam 2.889.
      - Bulmaca başına ortalama 5,3–6,3 kelime. Çark boyuna göre ortalama: 5 harf 4,4 · 7 harf 5,1 · 9 harf 6,6 kelime.
      - `puzzle.levels` altında yalnızca C1 kuralı kaldı.

71. **Almanca çevirilerin seçici incelemesi ve DE kuyruğu** (2026-10-19, kullanıcı onayı: "kuyruk + seçici çeviri incelemesine başla"). Yerel Claude, Opus ajanları.
    - **Kapsam (EN-DE ve TR-DE):**
      - modellerin anlaşamadığı (hakem ya da çapraz kontrol kararı) bütün Almanca birincil karşılıklar;
      - otomatik kontrolün işaretledikleri: artikel, küçük harfli isim, mastar olmayan fiil, alfabe dışı karakter;
      - anlaşılan gruptan hedef başına 750'lik bir örneklem (tohum 71).
      - Toplam: EN-DE 3.424, TR-DE 3.332 karşılık; 300'lük partiler.
      - Araçlar: `tools/review/select_translations.py` ve `build_cloud_batches.py --keys`.
    - **Kuyruklar:**
      - DE: 148 kayıt (28'i bulutta karara bağlanmıştı). EN ve TR kuyruklarındaki Almanca çeviriler: 13 + 34 kayıt.
      - `apply_queue_decisions.py` artık çeviri düzeltmesini kaydın diline göre `translation_<dil>` alanına yazıyor, cinsiyet düzeltmesini de `gender` alanına.
      - Noktalama içeren 8 öneri (`Pardon?`, `-de/-da`, `Nanu?` …) alfabe kontrolünden geçmedi; mevcut değerler kaldı.
      - 2 içerik düzeltmesi yerelde kurala uygun hale getirildi.
    - **İpucu:** Kelime cümlede bulunamazsa kayıtlı `form_used` aynen aranıyor (`hints.word_spans`). Örnek: E-Mail, T-Shirt, U-Bahn, "stellte sich heraus".
    - **Uygulandı (bölüm 1):**
      - DE kuyruğu: 54 düzeltme ve 113 kuyruk satırı kapandı; DE'ye 90 anlam girdi (11.592).
      - EN kuyruğu: 8 Almanca çeviri.
      - EN-DE: bulutun 4 partisi (doğrulandı, 30 düzeltme) ve seçici partiler 1, 2, 4 (54 düzeltme).
      - Dosyalar: `reports/claude_fixes_de_queue*.jsonl`, `claude_fixes_en_queue_de.jsonl`, `claude_fixes_tr_queue_de.jsonl`, `claude_fixes_en_trans_de_part1.jsonl`.
    - **Bulgu:** Seçici partilerde düzeltme önerisi oranı %5–13 (ortalama yaklaşık %8). Doğrulayıcı önerilerin %95'ini kabul etti.
    - **Bölüm 2 (2026-10-20, tam yöntem: doğrulayıcı da partinin tamamını okudu; kullanıcı: "kaliteden ödün vermek istemiyorum"):**
      - Seçici partilerin hepsi incelendi ve doğrulandı. Toplam 48 ajan.
      - EN-DE: 12 parti, 3.424 karşılık. 260 öneriden 241 kabul, 10 düzeltilerek kabul, 9 red. 251 düzeltme uygulandı.
      - TR-DE: 12 parti, 3.332 karşılık. 276 öneriden 256 kabul, 12 düzeltilerek kabul, 8 red. 266 düzeltme uygulandı. Virgül veya üç nokta içeren 2 öneri alfabe kontrolünden geçmedi.
      - Bulutun EN-DE partileriyle birlikte, incelenen Almanca karşılık sayısı 7.954 (anlaşılan grubun %7'si örneklem). Uygulanan düzeltme: 547, kuyruklardan 11.
      - Dosyalar: `reports/claude_fixes_en_trans_de_part1.jsonl`, `claude_fixes_en_trans_de_part2.jsonl`, `claude_fixes_tr_trans_de.jsonl`.

72. **EN, TR ve DE bulmacaları karar 70 kurallarıyla yeniden üretildi; EN ve TR bulmaca ID'leri değişti** (2026-10-20, kullanıcı: "ID'lerin değişmesi sorun değil").
    - **EN ve TR'de uzun kelimeler açıldı:** `tools/refresh_game_length.py --target en|tr`.
      - EN: 1.924 kelime, 2.762 anlam. TR: 1.410 kelime, 1.524 anlam.
      - Claude'un game_eligible düzeltmeleri (TR'de 3) yeniden uygulandı; zaten aynıydılar.
      - Yedekler: `build/pipeline_{v2,tr}.backup_before_len9_2026-10-20.db`.
    - **`puzzles --force` sonucu (bulmaca sayısı):**

      | | A1 | A2 | B1 | B2 | C1 | Toplam |
      |---|---|---|---|---|---|---|
      | EN | 285 | 774 | 1.414 | 1.277 | 412 | 4.162 (önce 1.227) |
      | TR | 278 | 934 | 1.322 | 1.124 | 333 | 3.991 (önce 1.614) |
      | DE | 216 | 691 | 1.096 | 706 | 180 | 2.889 |

      Toplam 11.042 bulmaca.
    - **Kontroller:** atlanan bulmaca yok; integrity=ok; foreign_key_check=0. Her ızgara kelimesinin anlamı aktif ve oyuna uygun, `answer` her yerde `play_form` ile aynı.
    - **Karar 59'daki kalıcı ID kuralı:** EN ve TR'nin eski ID'leri geçersiz. Uygulama henüz yayımlanmadığı için sorun değil. Bundan sonra `puzzles` bu dosyaları korur.
    - **Uygulamaya almadan önce** uygulamada 8–9 harflik çark desteği gerekir (karar 70; `docs/findings/puzzles_len9_2026-10-19.md`). İstatistikler: `docs/findings/puzzle_stats_2026-10-20.md`.

73. **DeepSeek ile yalnızca raporlayan son inceleme** (2026-10-22, kullanıcı: "full veritabanını … deepseek review yaptırmak istiyorum. Ama fix yok. Bana uygun bulmadıklarının listesini versin. Ben manual verify edip fixlemek istiyorum"; "pro thinking modunda hazırla pilotu").
    - **Araç:** `tools/deepseek_review.py`. Prompt `content_review.v1`, şema `content_review`.
      - Rol `providers.reviewer`: deepseek-v4-pro, thinking açık, reasoning_effort high.
      - Bir partide tek hedef dil ve en fazla 20 anlam; bir kelimenin anlamları aynı partide.
      - Her anlam için tanım, örnek, cinsiyet, CEFR, gloss ve bütün ana dil çevirileri gönderilir. İpuçları gönderilmez, çünkü bunlardan türetiliyor.
      - Sistem mesajı her partide aynı (EN/TR/DE kuralları ve 3 çalışılmış örnek), bu yüzden DeepSeek önbelleğinden gelir. Örnek kelimeler pilot listelerinde yok (testli).
    - **Hiçbir şey uygulanmaz:** çağrılar ayrı bir DB'ye (`build/deepseek_review.db`) yazılır, liste `reports/deepseek_review/<ad>.csv` dosyasına. Kullanıcı elle doğrular. Düzeltmeler sonra mevcut `apply-fixes` yolundan girer.
    - **Yoğun saat koruması:** yoğun saatte çalışmaz; zorlamak için `--allow-peak`.
    - **Pilot (202 anlam, $0,43):** 12 bulgu (%5,9). Claude'un ön değerlendirmesi: 7'si gerçek, 2'si tartışılabilir, 3'ü yanlış alarm.
      - Maliyetin %93'ü düşünme token'ı (anlam başına ~1.000).
      - Tam veritabanı tahmini ~$77 ≈ €66 (indirimli saat). Ayrıntı: `docs/findings/deepseek_review_pilot_2026-10-22.md`.
    - **Karşılaştırma (aynı 202 anlam):** yeni rol `providers.reviewer_flash` ve `--effort` seçeneği eklendi.
      - Maliyet: Pro low $0,154, Flash high $0,126, Pro high $0,430.
      - Tam veritabanı tahmini: Pro low ~€24, Flash ~€20, Pro high ~€66.
      - Modellerin bulguları az örtüşüyor; tek bir model gerçek sorunların ~%35–55'ini buluyor.
      - Model seçimi kullanıcıda.

74. **Export Almanca tanımların baş harfindeki ismi küçültmüyor** (2026-10-22, kullanıcı: "tidy_definition hatasını düzelt"). DeepSeek pilotunda bulundu (korrigieren, karar 73).
    - **Hata:** `checks.tidy_definition`, tanımın ilk kelimesi bilinen sıradan bir kelimenin biçimiyse onu küçük harfe çeviriyor. Almanca isimler küçük harfli başka kelimelerin biçimleriyle çakışıyordu: "Waren" (mallar) ile "sein" fiilinin "waren" biçimi, "Fehler" ile "fehl", "Arbeit" ile "arbeiten", "Essen" ile "essen". Claude'un ve modellerin doğru yazdığı **71 Almanca tanım** content.db'ye küçük harfle girmişti. Pipeline DB'leri doğruydu.
    - **Düzeltme:** İsimleri büyük harfle yazan dillerde (`nouns_capitalized`) ilk kelime bir isim biçimiyse büyük harf korunur.
      - Kaynak 1: bizim kelime listemizdeki isimlerin biçimleri.
      - Kaynak 2: Wikidata'daki Almanca isimler (`morph.wikidata.nouns`).
      - Bizim listemizde isim ya da fiil olmayan kelimeler ("etwas", "ein") isim sayılmaz; bu kelimeyle başlayan tanım yine küçük harfe çevrilir.
    - **Sonuç:** export'ta 71 tanım ve onların ipucu kopyaları düzeldi, başka hiçbir satır değişmedi. Büyük harfle başlayan 571 Almanca tanımın hepsi isimle başlıyor. EN ve TR etkilenmedi.

75. **DeepSeek incelemesi yalnızca anlam sorunlarına bakar: `content_review.v2`** (2026-10-22, kullanıcı: "büyük küçük harf gibi sorunlardan ziyade anlam problemlerini yakalamak istiyorum … o şekilde kalsa da olur").
    - **v2 neyi raporluyor:**
      - yanlış ya da gereksiz anlam;
      - iki ve daha fazla seviyelik CEFR hatası;
      - yanlış cinsiyet;
      - başka bir anlamı anlatan, çok genel ya da çok dar tanım;
      - anlama uymayan, saçma ya da dilbilgisi açıkça bozuk örnek;
      - anlamı yanlış, ters yönde ya da farklı türden çeviri;
      - oyuna uygun olmayan anlam.
    - **v2 neyi raporlamıyor:** büyük/küçük harf, noktalama, bitişik/ayrı yazım, biçim kuralları, kelime ailesi kuralı, zevk meselesi.
    - **Diğer değişiklikler:**
      - Çalışılmış örnekler, biçim hatalı ama anlamı doğru kayıtların raporlanmadığını da gösteriyor.
      - `config.yaml → prompts.content_review: v2`. v1 `--version v1` ile çalıştırılabilir.
      - Araçta yeni seçenek: `--pilot-words N` (dil başına eşit sayıda rastgele kelime).
    - **Pilot (Flash thinking, 201 kelime, 312 anlam, $0,086):**
      - 10 bulgu, hiçbiri biçim. Claude'un ön değerlendirmesi: 4'ü gerçek, 5'i tartışılabilir, 1'i yanlış alarm.
      - Tam veritabanı tahmini ~€9, ~1.200 satır. Ayrıntı: `docs/findings/deepseek_review_pilot_2026-10-22.md`.
    - **Aynı 312 anlam Pro low ile ($0,218):**
      - 30 bulgu. Claude'un ön değerlendirmesi: 9'u gerçek, 12'si tartışılabilir, 9'u yanlış alarm.
      - Tam veritabanı tahmini ~€20, ~3.600 satır.
      - Gerçek sorunların birleşimindeki 11 sorunun 9'unu Pro low, 4'ünü Flash buldu.
      - Model seçimi ve tam çalıştırma kullanıcıda, beklemede.

76. **"Yakında" dilleri doğrudan content.db'de** (2026-10-22, kullanıcı: "content.db'yi yayınlarken ES ve FR'nin 'yakında' satırlarını doğrudan onun içine koyarsa … tek dosyayla çalışırız").
    - **Ayar:** `config.yaml → export.upcoming: [es, fr]`.
    - **Export:** verisi olmayan bu dilleri `languages` tablosuna `is_target=0, is_native=0` olarak, listenin sonuna yazar. Uygulama bunları "yakında" gösterir (dil listesi veriden okunuyor). `meta.upcoming_langs` alanı bu dillerin listesini tutar.
    - **Veri gelince:** dil hedef ya da ana dil olarak eklenince kendiliğinden gerçek dil sayılır, export bir uyarı satırı basar. Dili `upcoming` listesinden çıkarmak yeterli.
    - **Sonuç:** üretilen dil satırları, uygulamadaki dev kopyasıyla (`tools/add_upcoming_langs.py` ile üretilen `content_dev.db`) birebir aynı. Başka hiçbir tablo değişmedi.
    - **Uygulama tarafı** (kullanıcıda): `content_dev.db` artık gerekmiyor. pubspec'ten ve uygulamanın iki dosyalı yükleme yolundan çıkarılabilir.

77. **Kalan EN-DE ve TR-DE karşılıklarının tam incelemesi tamamlandı** (2026-10-23).
    - **Kapsam:** EN-DE 8.945, TR-DE 8.932; toplam 17.877 anlam, 30'ar parti. Her parti baştan sona incelendi; öneri olan partiler ayrı ve şüpheci doğrulama turundan geçti.
    - **Sonuçlar:**
      | | İncelenen | Öneri | Kabul | Düzeltilerek kabul | Red | Uygulandı | Atlandı |
      |---|---:|---:|---:|---:|---:|---:|---:|
      | EN-DE | 8.945 | 52 | 52 | 0 | 0 | 52 | 0 |
      | TR-DE | 8.932 | 52 | 52 | 0 | 0 | 51 | 1 |
      | Toplam | 17.877 | 104 | 104 | 0 | 0 | 103 | 1 |
    - TR'deki atlanan öneri `en:most_superlative` için `am ...-sten / ...-ste` biçimiydi. Deterministik alfabe denetimi tire ve üç noktayı kabul etmedi; genel sözlük karşılığı bu işaretler olmadan korunamadığı için mevcut değer bırakıldı.
    - **Uygulanan dosyalar:** `reports/claude_fixes_en_trans_de_full.jsonl` (52), `reports/claude_fixes_tr_trans_de_full.jsonl` (51). Her iki pipeline DB dışa aktarıldı.
    - **Export:** `integrity=ok`, `foreign_key_check=0`, yeni ID 0; EN 4.162, TR 3.991 ve DE 2.889 bulmaca, her dilde `atlanan 0`. TR dışarıda sayımında 1 içeriği tamamlanmamış kayıt vardı.
    - **Testler:** `python -m unittest discover -s tests` — 166 test OK. İlk deneme sandbox geçici dizin izinlerine takıldı; yazılabilir geçici dizine yönlendirilen tekrar başarılı oldu.
    - Bulmaca üretimi tekrarlanmadı; mevcut bulmaca ID'leri ve dosyaları korundu.

78. **ES hedef dil ve ana dil olarak eklendi; content.db 2.2.0-dev** (2026-10-26, kullanıcı: "ES dilini ekleyelim … API ile yapacağız her zaman yaptığımız gibi. Çalışmayı başlat").
    - **Hazırlık (API yok):**
      - ES ingest'i karar 70'ten önce yapılmıştı. Yeniden ingest edildi: 8–9 harfli 2.881 kelime çarka açıldı. Yedek: `build/pipeline_es.backup_before_reingest_2026-10-26.db`.
      - DE ile aynı prompt sürümleri (`prompts_es` = `prompts_de`). Çalışılmış örnekler `languages/es.yaml → prompt.worked_examples` altında; ES pilot listesinde olmayan kelimelerden (testli).
      - Testler DE ve ES'yi birlikte kapsıyor.
    - **Pilot ($0,18):**
      - 90 kelime, 144 anlam. Uyuşma %93,1.
      - OpenAI önbelleği %86–92.
      - Elle kontrol 48/50: honorar (pay_fee) yanlış, coger Latin Amerika'da kaba.
      - Bulgu: `docs/findings/es_pilot_worked_examples_2026-10-26.md`.
    - **Tam çalıştırma ($14,95):**
      - 8.903 kelime → 8.918 kelime ve 13.384 anlam. Uyuşma %93,8. Çağrı hatası yok.
      - İnceleme kuyruğu: content 44, gender 63, translation 44. İçeriği kuyrukta olan 84 anlam export'a girmedi.
    - **Mevcut hedeflere ES ana dili (aşama 3b, $6,48):** EN 13.567 anlam ($2,38), TR 12.269 ($2,31), DE 11.595 ($1,79). Mevcut anlam ve içeriğe dokunulmadı.
    - **Toplam API maliyeti:** $21,61. Tahmin ~$20,6'ydı.
    - **Bütçe sınırı:** `run.max_cost_usd` 25'ten 40'a çıktı (kullanıcı: "durmasın devam etsin"). Bu çalıştırmalar sınıra ulaşmadı.
    - **Export:**
      - `export.targets` içine es eklendi (natives en, tr, de); en, tr ve de'nin ana dillerine es eklendi.
      - `upcoming` listesinde yalnızca fr kaldı. Sürüm 2.2.0-dev.
      - 12 çift (EN, TR, DE ve ES her yönde).
      - ES: 8.891 kelime, 13.300 anlam, 67.996 çeviri.
      - Kontroller: integrity=ok, foreign_key_check=0, 48.791 yeni ID (yalnızca ES). EN, TR ve DE bulmacalarında atlanan 0.
      - Eski content.db ile satır satır karşılaştırıldı: silinen ya da değişen satır yok. Eklenenlerin hepsi ES kelimeleri ya da ES ana dili satırları. EN/TR/DE içeriği birebir aynı.
      - Önceki dosyanın kopyası: `build/content_2.1.0-dev_2026-10-26_before_es.db`.
    - **Bulmacalar:** `python -m wabeely puzzles --lang es` → `data/puzzles/es.json`. Diğer dillerin dosyaları ve ID'leri korundu.
      - Bulmaca sayısı: A1 239, A2 841, B1 1.330, B2 1.186, C1 284; toplam 3.880.
      - Çark boyu: 5 harf 12, 6 harf 142, 7 harf 753, 8 harf 1.424, 9 harf 1.549. Ñ 59 çarkta var, aksanlı harf hiç yok (karar 58).
      - Izgara en fazla 9×9, bulmaca başına 4–8 kelime (ortalama 6,2).
    - **Kalan:**
      - ES'nin tam Claude incelemesi, kuyruk dahil (~9 pencere), kullanıcı haber verince.
      - Kullanıcı `python tools/publish_to_app.py` çalıştırır.

79. **Codex'in Almanca düzeltmeleri Claude ile kontrol edildi; Codex'in ES incelemesi iptal** (2026-10-26, kullanıcı: "benim codex'e olan güvenim kalmadı … Codex'in etkilerini silmek istiyorum"; "103 düzeltmeyi kontrol et").
    - **DE (karar 77):** Codex'in uyguladığı 103 düzeltme tek tek kontrol edildi.
      - 49'u kaldı.
      - 39'u geri alındı: eski değer geri yazıldı.
      - 15'i düzeltildi: sorun gerçekti ama Codex'in değeri kötüydü; doğru değer yazıldı.
      - Dosyalar: `reports/claude_fixes_{en,tr}_trans_de_full_recheck.jsonl`.
      - Export'ta yalnızca 54 anlamın Almanca karşılıkları değişti.
    - **Birleşik kelime ön ekleri kuralı:** Almanca sıfat karşılığı olarak birleşik kelime ön eki (`Küsten-`, `Haupt-`, `Lieblings-`) kabul edilir. Doğal bir bağımsız sıfat yoksa tercih edilen biçim de budur. Veritabanında 85 birincil karşılık bu biçimde.
      - Ön ekin tiresi eksikse (`Notfall`, `Sport`, `Miet`) eksik sayılır, tire eklenir.
    - **Codex'in kapsamı:** EN-DE `review_work_en_de_full` (30 parti, 8.945 anlam) ve TR-DE `review_work_tr_de_full` (30 parti, 8.932 anlam).
      - Öneri oranı %0,6 (Claude'un seçici incelemesinde %5–13). Bu kapsamda kaçırılmış hata olabilir; ileride yeniden bakılacak.
    - **ES:** Codex 31 parti inceledi (4.784 anlam), hiçbir şey uygulamadı. Klasörler `build/codex_es_review_archive_2026-10-26/` altına taşındı.
      - ES tam incelemesi Claude ile yapılacak. Kurallar: `tools/review/RULES_es.md`, `RULES_translation_es.md`.
      - `tools/review/CODEX_*.md` dosyaları yalnızca tarihçe olarak duruyor.
    - Ayrıntı ve 103 kaydın tam listesi: `docs/findings/codex_de_recheck_2026-10-26.md`.
80. **FR hedef dil ve ana dil olarak eklendi; content.db 2.3.0-dev** (2026-10-27, kullanıcı: "FR API işini yapacağız"; "Onay: FR tam çalıştırmasını --yes ile arka planda başlat").
    - **Hazırlık (API yok):**
      - FR yeniden ingest edildi (9 harf, karar 70): çarka uygun kelime 4.310 → 6.710. Yedek: `build/pipeline_fr.backup_before_reingest_2026-10-27.db`.
      - DE/ES ile aynı prompt sürümleri (`prompts_fr` = `prompts_de`). Çalışılmış örnekler `languages/fr.yaml → prompt.worked_examples` altında; FR pilot listesinde olmayan kelimelerden (testli).
    - **Pilot ($0,18):** 90 kelime → 132 anlam, uyuşma %95,2, OpenAI önbelleği %88–94. Elle kontrol 49/50.
    - **Tam çalıştırma ($16,11):** 8.709 kelime → anlamı olan 8.559 kelime, 12.569 anlam. Uyuşma %93,9. Çağrı hatası yok.
      - İnceleme kuyruğu 200: content 111, gender 32, translation 57. İçeriği kuyrukta olan 158 anlam export'a girmedi.
      - `wabeely/db.py`: SQLite bekleme süresi 5 sn'den 120 sn'ye çıktı. `progress.py --watch` okurken commit kilitlenmiş ve çalıştırma durmuştu.
    - **Mevcut hedeflere FR ana dili (aşama 3b, $9,05):** EN $2,34, TR $2,37, DE $1,94, ES $2,40. Mevcut anlam ve içeriğe dokunulmadı.
    - **Toplam API maliyeti:** ~$25,6 (FR DB $16,54 + ana dil $9,05). Tahmin ~$25'ti.
    - **Export:**
      - `export.targets` içine fr eklendi (natives en, tr, de, es); diğer dört hedefin ana dillerine fr eklendi.
      - `upcoming` boşaldı. Sürüm 2.3.0-dev: 5 hedef dil, 20 çift.
      - FR: 8.485 kelime, 12.411 anlam, 84.991 çeviri.
      - Eski content.db ile satır satır karşılaştırıldı: silinen ya da değişen satır yok. Eklenenlerin hepsi FR kelimeleri ya da FR ana dili satırları.
      - Önceki dosyanın kopyası: `build/content_2.2.0-dev_before_fr.db`.
    - **Bulmacalar:** `python -m wabeely puzzles --lang fr` → `data/puzzles/fr.json`. Toplam 3.857: A1 213, A2 794, B1 1.337, B2 1.150, C1 363. Diğer dillerin bulmacaları ve ID'leri korundu.
    - **Kalan:**
      - FR'nin tam Claude incelemesi, kuyruk dahil (~11 pencere). Önce `tools/review/RULES_fr.md` ve `RULES_translation_fr.md` yazılmalı.
      - Kullanıcı `python tools/publish_to_app.py` çalıştırır.
    - Ayrıntı: `docs/findings/fr_pilot_worked_examples_2026-10-27.md`.
81. **ES/FR'de sıfat olarak işaretli isimler düzeltildi; apply-fixes'e `pos` alanı** (2026-10-27, kullanıcı: "İLK İŞ: ES ve FR'de sıfat olarak işaretli isimlerin POS ve cinsiyet düzeltmesi"; iki cinsli isimler için "sen dilbilimci gözüyle karar vereceksin").
    - **apply-fixes `pos`:**
      - Değer `COMMON_POS` içinden olmalı (`unknown` hariç). Mevcut tanım yeni POS'un tanım kalıbından (`check_definition_form`) geçmeli.
      - Dosyadaki `pos` düzeltmeleri önce uygulanır. Böylece aynı dosyadaki `gender` düzeltmesi, isme dönen anlamda kabul edilir.
      - İsim olmayan bir POS'a geçen anlamın `grammar` alanı (cinsiyet) silinir.
      - Değişiklik `manual_fixes`'e yazılır; dosya `run --redo` sonrası tekrar uygulanabilir (kural 7).
    - **Düzeltmeler** (`source: claude_pos_fix`): `pos → noun` ve cinsiyet, toplam 24 satır.
      - `reports/claude_fixes_es_pos.jsonl`, 10 anlam: canario, casero (landlord), conductor, corresponsal, acreedor, adolescente, fundador, gobernante, matemático (person), antibiótico. Codex'in 4 bulgusu, Claude sorgusunun 5 bulgusu ve yeni taramadan antibiótico.
      - `reports/claude_fixes_fr_pos.jsonl`, 2 anlam: comptable (accountant), générateur (device).
      - Hepsi `m`.
    - **İki cinsli isimler** (el/la adolescente, gobernante, corresponsal; le/la comptable): `m` yazılır.
      - Gerekçe: sözlüklerde temel madde biçimi eril. Şema yalnızca m/f taşıyor; yeni bir `mf` değeri uygulamada değişiklik gerektirirdi.
      - Mevcut veride bu tür isimler tutarsız (ES artista, estudiante, cantante `f`; turista `m`). Bu tutarsızlık ES/FR incelemelerinde aynı kuralla düzeltilecek.
    - **Tarama:** Sıfat anlamların tanımının ilk kelimesine bakıldı. Kalanlar POS hatası değil:
      - Tanımı sıfat gibi yazılmış anlamlar (adicto, ahorcado, polaire "fait d'un tissu…").
      - Belirleyiciler (cualquier, otro, plusieurs, quel).
      - DE'de sorun bulunmadı.
    - **Etki:** ES/FR'de `verb_strip_suffixes` yok; `word_play` bütün POS'ları çarka koyar. Bu yüzden game_eligible ve play_form değişmedi. Cinsiyet ipucu yok; hints değişmedi.
    - **Export:** Eski dosya `build/content_before_pos_fix.db` ile satır satır karşılaştırıldı.
      - Yalnızca bu 12 anlamın `senses` satırı değişti (pos ve grammar); `meta.built_at` dışında başka fark yok.
      - Bulmacalarda atlanan 0, integrity=ok, foreign_key_check=0, yeni ID 0.
82. **DE, ES ve FR incelemeleri Azure GPT-6.1 Sol ile, son kontrol Claude'da** (2026-10-28, kullanıcı: "Eğer memnun kalırsak DE ES FR review'lerini bu azure ile yapacağız"; "Stratejimiz belli. DE bitince sen DE'de gereken last review/fix yapacaksın").
    - **Araç:** `tools/review/azure_review.py`. Azure AI Foundry, Responses API.
      - Ayarlar `config.yaml → azure_review`; uç nokta ve anahtar `.env`'de.
      - Varsayılan katman flex: standart fiyatın yarısı, kapasite yoksa 429.
      - Her çağrı `build/azure_review.db`'ye yazılır; aynı istek iki kez ödenmez.
      - `prompt_cache_key` ve ilk partinin tek başına gönderilmesiyle sistem mesajı önbellekten okunur.
    - **Yöntem:** Sol medium, talimat v3 (anlam önce; biçim ikincil; sıra, büyük harf ve zevk yok), parti başına 25 kayıt.
      - Ardından yalnızca önerilere v3 doğrulama (`--verify`).
      - Kural dosyaları mevcut `tools/review/RULES_*.md`; yama kuralı eklenmez.
    - **Son kontrol (Claude):** Sol'un kabul edilen önerileri ve %5 rastgele denetim; gerekirse riskli kısım.
    - **Gerekçe** (`docs/findings/azure_de_pilot_2026-10-28.md`):
      - 200 rastgele anlam ve karar 79'un 103 etiketli kaydı üzerinde Sol ile Astra karşılaştırıldı; Astra üstün değil, 4,5–6 kat pahalı.
      - v3 + v3 doğrulama: 25 anlam hatasından 14'ünü yakaladı, 39 doğru kayıtta 1 yanlış alarm verdi.
      - Birincil karşılıktaki ince anlam kaymalarında tavan ~%40–50. Bu yüzden Claude denetimi kalıyor.
      - Codex'e göre (karar 79, isabet ~%48) belirgin biçimde iyi.
    - **Tahmin:** DE + ES + FR, flex ~$28 (aralık $20–43), standart ~$56. Bütçe: Azure'da $200.
    - **Testlere harcanan:** $4,91.
    - **Not:** Claude ajanlarıyla tam inceleme (22,5 pencere) yerine Claude'un payı ~2–3 pencere.
83. **DE karşılıklarının kalan kısmı Sol ile incelendi, Claude son kontrolü yaptı** (2026-10-28, kullanıcı: "commit et ve DE'yi flex ile başlatmayı dene … DE bitince sen DE'de gereken last review/fix yapacaksın").
    - **Kapsam:** Codex'in kapsamı (karar 77, 79). EN-DE 8.945 ve TR-DE 8.932 anlam; 725 parti × 25; güncel content.db'den. Klasör `review_work_azure_de/` (git dışında).
    - **Sol (flex, v3 + v3 doğrulama):**
      - İnceleme 473 öneri (%2,6), doğrulama 395'ini kabul etti.
      - Maliyet $3,94; çağrı hatası yok.
      - Flex sık sık 429 verdi (toplam ~450 tekrar), ama hepsi geçti. Sistem mesajı önbellekten okundu.
    - **Claude son kontrolü:**
      - Kabul edilen 395 önerinin 66'sı veto edildi (`review_work_azure_de/{en,tr}/claude_veto.txt`), 5'i düzeltildi.
      - Veto nedenleri: örnek cümleye uyan karşılığın silinmesi (set `decken`, şurup `Hustensaft`, batarya `Akku`, specialist `Facharzt`), tanımlayıcı ifade (`nicht spezialisiert`, `mit Abschluss`), zevk değişikliği, karar 79'da verilmiş değerin bozulması (tire, service, transitional).
      - Sol'un doğrulayıcısı zevk değişikliklerine fazla izin veriyor (~%17 veto). ES/FR'de de bu son kontrol gerekli.
      - %5 rastgele denetim: Sol'un işaretlemediği 894 kayıtta kaba anlam hatası 0, küçük kayma 3 (box `Kiste`, remove `entlassen`, hepsi `alles`).
    - **Uygulama:** `reports/claude_fixes_en_trans_de_azure.jsonl` (184) ve `reports/claude_fixes_tr_trans_de_azure.jsonl` (145; biri zaten aynıydı). Kontrolden geçemeyen 0.
      - Örnek düzeltmeler: kaçak `Flüchtling` → `Flüchtiger`, moor `Moor` → `Heide`, met `Gezeiten` → `Flut`, don `Frost` → `Reif`, meanwhile `währenddessen` → `hingegen`, dusty (renk) `staubig` → `gedämpft`; yanlış anlamlı alternatifler silindi (korozyon `Rost`, nomad `Wanderer`).
      - Yedekler: `build/pipeline_{v2,tr}.backup_before_de_azure_2026-10-28.db`, `build/content_before_de_azure_2026-10-28.db`.
    - **Export:** Yalnızca EN'de 184 ve TR'de 144 anlamın Almanca karşılıkları değişti; bunların 83'ünde Almanca ipucu da değişti. Başka tablo yok (`meta` hariç). Bulmacalarda atlanan 0, integrity=ok, yeni ID 0.
    - **Azure toplam harcama** (testler dahil): $8,86.
84. **Talimat v4 ve ES cinsiyet kuralı; ES pilotu** (2026-10-28, kullanıcı: "Yes, improve first").
    - **v4 = v3 + iki genel ilke** (`azure_review.py → INSTRUCTIONS_V4`, varsayılan):
      - Örnek cümle bu anlamın gerçek bir kullanımıdır; ona uyan doğru bir karşılık "daha genel" bir kelime için silinmez ya da birincillikten düşürülmez. Genel kelime de doğruysa alternatif olur.
      - Ana dilde ilk, gündelik anlamı başka olan ve öğreniciyi yanıltan bir karşılık hatadır (Almanca `Gift` zehir demek, hediye değil).
      - Örnekler test setlerinde olmayan kelimelerden.
      - Kaynak: DE ve ES pilotundaki vetoların en sık kalıbı (decken, Hustensaft, Facharzt, food poisoning) ve ES pilotunda kaçan creyente `Gläubiger` (Almancada önce "alacaklı").
    - **`RULES_es.md`:** iki cinsli isimler `m` (karar 81). Örnekler ES pilotunda olmayan kelimelerden.
    - **Ölçüm:**
      - DE 103 etiketli kayıt, v4 + v4 doğrulama: anlam hatası 14/25 (v3 ile aynı), gerçek yanlış alarm 1 → 0.
      - ES pilotu (148 anlam + 200 karşılık): creyente ve artista'nın cinsiyeti yakalandı; intoxicación'ın `food poisoning`'i artık silinmiyor.
      - Yeni bulgular: sufrir TR `çekmek` → `acı çekmek`, `uğramak` → `maruz kalmak`, cobro alternatifi `payment` silindi.
      - Kaçanlar: barón `Machtgröße`, piscina `Schwimmbad`.
    - **ES pilotunun ilk sonucu** (v3): `docs/findings/azure_es_pilot_2026-10-28.md`.
    - **Tam ES tahmini** (flex, pilotun gerçek maliyetinden): ~$20 (aralık $18–28). Claude son kontrolü ~3.000 öneri ve %5 denetim, ~1–1,5 pencere. Tam çalıştırma kullanıcının nihai onayıyla.
    - **Azure toplam harcama:** $9,25.
85. **ES ve FR gece planı (A), FR kuralları, gece betiği** (2026-10-28, kullanıcı: "A olsun. Acelemiz yok ama kalite çok önemli. Sen commit edebilirsin ama dikkatli olacaksın").
    - **Sıra; her adım bir öncekinin bitmesini bekler:**
      1. FR pilotu;
      2. ES tam çalıştırma (Sol);
      3. Claude'un ES son kontrolü (Sol'un kabul ettikleri + %5 rastgele denetim);
      4. FR tam çalıştırma (Sol);
      5. Claude'un FR son kontrolü.
      - Claude son kontrolden sonra dikkatle uygular: yedek, `apply-fixes`, `export`, satır satır fark, bulmacalar, testler, commit. Push yok.
    - **Bildirimler** yalnızca önemli anlarda: ES bitti, FR başladı, son kontrol sonuçları, sorunlar.
    - **`tools/review/azure_night.py`:**
      - Bir dilin bütün setleri için inceleme ve doğrulama; ikişer set yan yana.
      - Hata veren partiler 3 tura kadar yeniden gönderilir; biten partiler önbellekten okunur, ödenmez.
      - Her turdan önce maliyet sınırı kontrol edilir (ES $35, FR $40). Durum `WORK/status.txt`'e yazılır.
      - Önbellekli ES pilotunun kopyasıyla denendi: $0, çıktılar birebir aynı.
    - **`RULES_fr.md`, `RULES_translation_fr.md`:** `RULES_es.md` yapısında. İki cinsli isimler `m` (karar 81). Fransızcadaki yanıltıcı benzerler (actuel, librairie, éventuellement).
    - **FR pilotu** (`docs/findings/azure_fr_pilot_2026-10-28.md`):
      - FR anlamlarında %18, X→FR'de %3,5 öneri; isabet yüksek.
      - même (sözcük türü), funèbre `traurig`, chanceux `glücklich` ve tanımlarda aynı kökten kelime (raviver `vif`, découpage `couper`) yakalandı.
      - $0,16.
    - **Tahminler (flex):** ES ~$20 (37.423 karşılık + 13.300 anlam, 2.064 parti), FR ~$22 (50.723 + 12.411, 2.569 parti). Partiler `review_work_azure_es/` ve `review_work_azure_fr/` altında kurulu.
    - **Kapsam dışı (sonraya):** ES kuyruğundaki 84 ve FR kuyruğundaki 158 anlam.

86. **ES incelemesi tamamlandı; kadın biçimi ve örneğe uyan karşılık ilkeleri genelleştirildi** (2026-10-29, kullanıcı: "Sonra sen ES sonuçlarını review etsen (karar verdiğimiz gibi SOL işaretledikleri + 5% random)"; "Sen commit edebilirsin ama dikkatli olacaksın").
    - **Sol tam çalıştırma** (v4, flex): 2.064 parti, $17,28.
      - Öneri sayısı: ES anlamları 1.691 (kabul 1.453), X→ES karşılıkları 1.256 (kabul 963).
    - **Claude son kontrolü:** kabul edilen 2.416 öneri tek tek okundu; 77 veto/düzeltme (%3,2).
    - **Kadın biçimi ilkesi** (RULES_es'teki "ayrı listelenen kadın biçimi silinir" kuralının yorumu):
      - En az bir ana dilde ayrı bir sözcük karşılığı olan kadın biçimi **kalır** (hija, niña, abuela, nieta, tía, novia, señora, viuda, actriz, duquesa, heroína). Zamirler de kalır (ella, ellos).
      - Ana dillerin hepsinde aynı sözcük kullanılıyorsa silinir (candidata, enfermera, prima…).
      - Biçim silinirken taban maddesi yoksa (vacaciones, varios, turnarse, embarazada) anlam kalır.
    - **v4 ilkesi genelleştirildi:** sözcük türü farklı olsa da örneğe uyan karşılık silinmez, ikincil karşılık olarak kalır (bien, cerca, lejos, lo siento, acabar de, gustar, hay, tener razón, tener que…). Üç kelime sınırını aşmayan karşılık "fazla uzun" diye silinmez.
    - **%5 rastgele denetim:** 2.536 kayıt; kaba anlam hatası 0; 2 küçük düzeltme (`dicho` örneği, `liegen` → `estar`).
    - **Uygulama:**
      - `apply-fixes`: ES 1.419, EN 398, TR 325, DE 232.
      - 181 ES anlamı çıktı.
      - ES bulmacaları yeniden üretildi: 3.842 (ID'ler değişti; henüz yayımlanmadı).
      - Testler 167/167. Bulgu: `docs/findings/azure_es_full_2026-10-29.md`.
    - **FR için:**
      - Partiler ES düzeltmelerinden sonra güncel content.db'den yeniden üretildi (2.560).
      - Son kontrolde aynı iki kalıba özellikle bakılacak: kadın biçimi (fille, tante, actrice…) ve örneğe uyan karşılık.

87. **FR incelemesi tamamlandı; tiresi düşmüş FR kelimeleri silinmez, lemma düzeltmesi ayrı adım** (2026-10-29, kullanıcı: "Sonra sen FR sonuçlarını review etsen (karar verdiğimiz gibi SOL işaretledikleri + 5% random)").
    - **Sol tam çalıştırma** (v4, flex): 2.560 parti, $21,91.
      - Öneri sayısı: FR anlamları 1.992 (kabul 1.714), X→FR karşılıkları 1.610 (kabul 1.123).
    - **Claude son kontrolü:** kabul edilen 2.837 öneri okundu; 105 veto/düzeltme (%3,7).
    - **Tire hatası (pipeline):**
      - FR bileşik kelimeleri tiresiz kaydedilmiş (`après midi`, `grand mère`, `peut être`, `dix huit`, `week end`… 40 anlam). Sol bunları "yanlış yazım" diye silmek istedi; hepsi kaldı.
      - Kök neden: A1 kaynak listesi tiresiz geldi, tireyi geri getirme yalnızca köprü adaylarında var.
      - Düzeltme ücretsiz ve ayrı bir adım: tireyi geri getirmek ve lemma düzeltmek (vacance→vacances, lors→lors de, tandis→tandis que, clin→clin d'œil…). FR yayımlanmadığı için ID değişimi sorun değil.
    - **Lemması yanlış ama anlamı başka maddede olmayan kayıt silinmez** (karar 86'daki "taban maddesi yoksa kalır" ilkesinin genişletilmesi). Kalıp ifadede yaşayan anlamlar da kalır (avoir raison, valoir la peine, à l'aise, en principe, langue maternelle).
    - **Karar 86'daki iki ilke uygulandı:**
      - Kadın biçimi: actrice, serveuse, sorcière, veuve, petite amie ve ils kaldı; amie, candidate, chanteuse, infirmière… silindi.
      - Örneğe uyan karşılık geri kondu: DE yön zarfları (herein→entrer, zurück→revenir…), gern→aimer bien, afraid→avoir peur, zorunda→devoir, debajo→sous…
    - **`game_eligible`:** `queue` gibi temel A1–A2 kelimeleri yalnızca argo kullanımı yüzünden çarktan çıkarılmaz.
    - **%5 rastgele denetim:** 3.148 kayıt; kaba anlam hatası 0.
    - **Uygulama:**
      - `apply-fixes`: FR 1.645, EN 348, TR 322, DE 210, ES 209.
      - 198 FR anlamı çıktı (çoğu İngilizceden geçmiş yanlış anlam: axe, date, temple, race, course…).
      - FR bulmacaları yeniden üretildi: 3.808.
      - Testler 167/167. Bulgu: `docs/findings/azure_fr_full_2026-10-29.md`.
88. **FR lemma düzeltmesi: ad değişir, içerik ve ID'ler korunur** (2026-10-29, kullanıcı karar 87'deki açık işe "Evet, düzelt" dedi).
    - **Araç:** `tools/rename_lemmas.py --target <dil>`, eşleme `data/lemma_renames/<dil>.tsv`. API'siz ve tekrar çalıştırılabilir.
      - Kelimenin adı değişir (words, lexemes, kavram anahtarı, `manual_fixes`). ID kaydındaki anahtarlar ve `reports/claude_fixes_<dil>*.jsonl` anahtarları da yeni adla yazılır. Böylece ID'ler aynı kalır ve sonraki `run --redo` + `apply-fixes` eski düzeltmeleri bulur.
      - Anlamın bir kısmı başka bir lemmaya aitse bölünür: `vacance` (boş kadro) kalır, tatil anlamı yeni `vacances` kelimesine geçer.
      - Pilotun tireli ikizleri (après-midi, peut-être… 15 kelime; içerikleri `review`'de kalmıştı, hiç yayımlanmadı) silinmez. `lang = 'fr~retired'` ile emekliye ayrılır.
      - `game_length_ok` yeniden hesaplanır. Örnek vurgusu, yeni ad eskisini kapsıyorsa genişler (clin → clin d'œil).
    - **Ölçüt:** tireli biçim Wikidata FR lexeme'lerinde ya da iki sıklık derleminde geçmeli ve yazım kılavuzuna uymalı. Sıklık derlemlerindeki gürültü (`petit-ami`, `en-haut`, `nulle-part`, `plus-tard`) alınmadı.
      - Boşluklu kalanlar doğru yazım: au revoir, bien sûr, petit ami, quelque chose, à propos…
      - `petite fille` (küçük kız) boşluklu kalır; `petite-fille` torun demek.
      - `petit déjeuner`, `appareil photo`: iki yazım da kabul görüyor, olduğu gibi kaldı.
    - **Uygulanan:** 39 kelime tire aldı (42 anlam). 3 kelime çoğula geçti (abats, obsèques, représailles), 1 kelime bölündü (vacances). 3 kalıp ifade düzeldi (lors de, tandis que, clin d'œil).
      - `lors`, `tandis`, `clin` artık çarkta değil: tek başına kelime değiller. FR bulmacaları 3.808 → 3.780.
    - **Kök neden:** FR adayları (2026-10-17 17:39) köprüdeki tireyi geri getirme adımından (ada3f55, 20:42) önce üretildi. Aynı gün DE için eklenen adım FR'ye hiç uygulanmadı. `build_candidates.py fr` yeniden çalıştırılırsa tireler doğru gelir.
      - Çoğul isimler (vacances) sıklık lemmatizer'ının tekilleştirmesinden geliyor. Köprüdeki `vacances` `inflected_form` diye elendi.
    - **Açık kalan:** Pilotta tireli üretilip içeriği `review`'de kalan 6 kelime content.db'de yok: là-bas, celui-ci, celui-là, centre-ville, demi-heure, eux-mêmes. Boşluklu biçimleri de yok. Bunlar ücretli içerik üretimi ya da pilot içeriğinin incelenmesiyle eklenebilir.
    - **Eklendi (aynı gün, kullanıcı: "Evet, ücretsiz yol"):** 6 kelime ve 8 anlam pilot içeriğiyle geldi. İçerik kuyruğu `review --import` ile kapandı.
      - Claude 3 düzeltme yaptı (`reports/claude_fixes_fr_pilot_hyphen.jsonl`):
        - `celui-ci` (bu) tanımı yanlış anlamı anlatıyordu;
        - `celui-ci` (ikincisi) örneği iki anlama da uyuyordu;
        - `là-bas` seviyesi B1'den A2'ye indi.
      - Fark edilen: FR'de 134 anlam hâlâ inceleme kuyruğunda bekliyor, bu yüzden content.db'de yok (café, belle-mère "kaynana", crêpe…). ES'de de 84 anlam bekliyor.
89. **FR inceleme kuyruğu kapandı; kuyrukta kalan anlam yayımlanmıyordu** (2026-10-29, kullanıcı: "Evet, FR kuyruğu").
    - **Durum:** Pilot ve üretim kuyruğunda 183 açık kayıt vardı. 134 FR anlamı content.db'ye hiç girmemişti; aralarında café (kafe), crêpe, autant, belle-mère (kaynana), défendre (yasaklamak) da vardı.
    - **Kayıtlar:** 95 içerik, 57 çeviri, 31 cinsiyet.
      - İçerik kayıtlarının çoğu yanlış alarmdı: kontrol çekimli biçimi tanımadı (croît, défend), tanım 16–18 kelimeydi ya da kök tanımda geçiyordu.
      - Çeviri kayıtlarında hakemin seçimi doğruydu (crêpe, ne → -ma/-me, ni → weder … noch).
      - Cinsiyetlerin hepsi doğruydu (la basket, le casse, la greffe, le poêle…).
    - **Claude kararları** (`reports/claude_fixes_fr_queue.jsonl`, 58 satır):
      - **31 anlam silindi.** Çoğu pilotun İngilizceden geçmiş yanlış anlamı: argument=kavga, balance=denge, lecture=konferans, sensible=mantıklı, rock=kaya, plate=tabak, tenant=kiracı, stand=tribün, skate, sentence, relief…
        - Yanlış lemmalar da silindi: diner, prive, tenu, mat=direk, olive=ağaç, violet=çiçek, trompette=hortum.
        - `il` kişisiz özne de silindi: TR/ES karşılığı "—" çıkıyordu.
        - Doğru Fransızca kelimelerin hepsi zaten veritabanında var.
      - **24 tanım/örnek düzeltildi.**
      - **2 sözcük türü düzeltildi:** bref → zarf, soi → zamir.
      - **2 TR karşılığı düzeltildi:** cinquième → yedinci sınıf, quatrième → sekizinci sınıf (Fransız sınıfları yaşa göre).
    - **Uygulama:**
      - Kalan kayıtlar `review --import` ile kabul edildi; açık kayıt kalmadı.
      - FR 12.221 → 12.324 anlam. İçerik bitmemiş: 0.
      - FR bulmacaları yeniden üretildi: 3.786. Testler 167/167.
    - **Ders:** Export özetindeki "içerik bitmemiş" sayısı her dilden sonra sıfırlanmalı. ES'de de 84 anlam aynı durumda.
    - **ES kuyruğu da kapandı** (aynı gün, kullanıcı: "Evet, ES kuyruğu"):
      - Durum: 155 açık kayıt, 84 anlam.
      - Claude kararları (`reports/claude_fixes_es_queue.jsonl`, 45 satır):
        - **25 anlam silindi.** Yanlış lemmalar: aksansız `adonde`, `cual`, `cuanto`, `te` (tea), `sabana` (çarşaf), `ensenar`. İngilizceden geçmiş yanlış anlamlar: `relieve`, `realización`, `temple`, `web`, `introducir`. Ayrıca `plagar` (plagiar değil), `respectar`, `investir`, `confirmar` = rezervasyon yapmak.
        - **14 tanım/örnek, 4 sözcük türü, 1 cinsiyet, 1 DE karşılığı** düzeltildi (adelante → herein).
        - Doğru kelimelerin hepsi veritabanında var.
      - 63 cinsiyet kaydının hepsi doğruydu (el agua, el hacha, la radio, el caza…).
      - Sonuç: ES 13.119 → 13.178 anlam. İçerik bitmemiş: 0.
      - **Eksik FR karşılıkları üretildi** (kullanıcı: "Evet, üret"):
        - FR koşusu ES kuyruğundaki anlamları atlamıştı. `--target es run --natives fr` yalnız aşama 3b'yi çalıştırdı (aşama 2–3'te bekleyen yoktu): 148 çağrı, **$0,0187**.
        - Claude 59 karşılığı okudu; 1 düzeltme yaptı: ala (şaşkınlık) "allez" → "ça alors".
        - Artık 20 çiftin hepsinde eksik ana dil yok (TR→EN'de 1 anlam hariç).

90. **Ana dilde tanım ve örnek: ipucu merdiveni, veri modeli, ücretsiz kontroller; boşluk kapatma** (2026-10-29, kullanıcı: "app'in hint kısmında göreceklerim: 1. hedef dil definition 2. hedef dil örnek cümle 3. ana dil definition 4. ana dil örnek cümle 5. kelimeyi aç"; "eksik bulduğun şeyi ekleyebilirsin"; "Tamam farkı araştır ve sonra uygun gördüğün düzeltmeleri yap").
    - **Merdiven:** `hint_types` sırası definition 1, cloze 2, `native_definition` 3, `native_example` 4, translation 5. Uygulama kendi merdivenini kullanır; çeviri onun merdiveninde yok, kelime kartında kalır.
    - **Veri modeli (pipeline):**
      - Ana dil metinleri `definitions` / `examples` tablolarında `lang = <ana dil>` satırları; örnekte `form_used` ana dildeki karşılığın cümledeki hali.
      - Yeni tablo `native_content(sense_id, lang, src_hash, flag, flag_reason, decided_by, updated_at)`.
      - Parmak izi: hedef tanım + hedef örnek + sözcük türü + o ana dildeki karşılıklar (birincil önce). Biri değişince metin eskimiş sayılır: export dışarıda bırakır, `native.stale_or_missing` yeniden üretim listesini verir.
      - İçerik aşaması yeniden çalışınca yalnız hedef dil metinleri silinir; `--redo` ve `drop_sense` ana dil satırlarını da siler.
    - **content.db:**
      - Ana dil tanımı `definitions`, örneği `examples` (rank 1, vurgu karşılıkta) satırı olur. Örnek ID'si kayıt defterine girmez: `dil sırası × 10⁹ + sense_id` (252 bin satır kayıt defterini şişirmesin diye).
      - Uygulamanın tanım/örnek sorguları `lang = w.lang` filtreli; yeni satırlar mevcut ekranları bozmaz.
      - İpucu satırları `native_definition` ve `native_example` (gives_away: hedef kelimeye benzeyen kelime ya da karşılık).
      - Export özetine "ana dilde tanım + örnek" satırları eklendi: yazılan, eksik, eskimiş, işaretli. Yayından önce eksik, eskimiş ve işaretli 0 olmalı. Sol'un işaretlediği kayıt Claude bakana kadar yayımlanmaz.
    - **apply-fixes:** `definition_<dil>`, `example_<dil>`, `native_ok_<dil>` (metinleri olduğu gibi kabul eder, işareti kaldırır). Her biri güncel parmak izini basar. Tek metin düzeltmesi, eskimiş bir eşini güncel gösteremez: ikisi aynı dosyada gelir ya da öteki `native_ok` ile kabul edilir. Çeviri düzeltmeleri dosyada ana dil alanlarından önce uygulanır.
    - **Ücretsiz kontroller** (`wabeely/native.py`):
      - Tanım: en fazla 15 kelime, karşılığın (birincil ve alternatifler) ya da ailesinin geçmemesi, hedef kelimenin geçmemesi, hedef tanımın kopyası olmaması, fiil tanımı biçimi (ana dil profili), yazım, harfler, yanlış dil.
      - Örnek: uzunluk (TR 4–10, diğerleri 5–12), birincil ya da alternatif karşılığın geçmesi (çekimli, tireli, `to`/`sich`/`se` ve someone/birini gibi yer tutucular olmadan), hedef örneğin kopyası olmaması, yanlış dil.
      - Karşılığı aranamayan kayıtlar (ekler `-e`, `…mesin diye`; `du / de la / des`; yalnız edat/tanımlık) "doğrulanamaz" sayılır ve Claude'a gider.
      - Mevcut 62.925 hedef metin üzerinde ölçüm: yanlış alarm %0,0–0,2 (örnekte karşılık bulunamadı TR %1, düzensiz fiiller); yanlış dil yakalama %71–99 (ES↔FR en zayıf).
    - **Prompt:** `prompts/native_content.v1.md` (config `prompts.native_content: v1`). Karşılıklar değiştirilmez; örnekte birincil kullanılır, olmazsa alternatif, Sol kendi kelimesini getirmez; işaretler grammar / idiom / ambiguous. Örnek kelimeler (ladder, doch, tomar el pelo) pilot seçiminde dışarıda tutulur.
    - **Uygulama koruması:** `tools/publish_to_app.py` DB'deki ipucu tiplerini uygulamanın `HintType` enum'unda arar (snake_case ya da camelCase); yoksa kopyalamaz.
    - **Boşluklar kapandı:**
      - TR `metres` (metres) EN karşılığı yoktu: `mistress`, alternatif `kept woman`. TR→EN artık eksiksiz.
      - Öğreniciye görünen yer tutucu karşılıklar: EN `to` (mastar) FR "—" → `de` / `à`; DE `es` (Es gibt) TR "—" → `var`; TR `mı` EN "no direct equivalent" → `question particle`, ES "sin equivalente" → `partícula interrogativa`; TR `mu` ES "¿...?" → `partícula interrogativa` (mi/mü ile aynı).
      - `mu` (A1 soru eki) açık ES kuyruk kaydı yüzünden hiç yayımlanmamıştı; artık var. TR "içerik bitmemiş" 1 → 0.
      - EN, TR ve DE'de açık kalan 71 çeviri kuyruk kaydı (hepsi hakemin seçimiyle zaten yayındaydı) `review --import` ile kabul edildi (`reports/queue_close_*_2026-10-29.csv`). Açık kalan tek kayıt pasif `birgün` (kaynağı yok, yayımlanmaz).
      - İnceleme araçları ve `review --import` tanım/örnek sorgularına dil filtresi eklendi (yoksa ana dil satırlarını da okur ya da üzerine yazardı).
    - **Ders:** Export sistem Python'uyla (zeyrek yok) çalışınca Türkçe kaba kurala düştü ve 17 ipucunu bozdu ("uçak" uçmak'ın biçimi sayıldı). O dosya kullanılmadı. Export artık zeyrek yoksa durur (`WABEELY_ALLOW_NO_ZEYREK=1` yalnız test için). Komutlar `.venv` ile çalışır.
    - **Sonuç:** content.db: +1 kelime/anlam (mu), 5 karşılık düzeldi, +2 karşılık (metres); bulmacalar aynı. Testler 177/177. API çağrısı yok.
    - **Açık:** ana dil metinlerinin üretimi (Azure Sol, flex) ve pilotu kullanıcıyla konuşulacak; uygulamada `HintType`'a `nativeDefinition`, `nativeExample` (enum'un sonuna) ve merdiven.

91. **Ana dil pilotu: Sol ve Luna kıyası, 5 × 100 rastgele kelime** (2026-10-29, kullanıcı: "GPT 6.1 sol ve gpt 6 luna ile flex modunda 5 dilden 100'er rastgele kelime seçelim … claude bunları review etsin … Eğer çok fark yoksa luna ile de yapabiliriz"; "Her 2 API de cache ve flex'te çalışmalı").
    - **Araç:** `tools/native_pilot.py` (`select` / `run` / `report`). Azure altyapısı `tools/review/azure_review.py`: flex, `prompt_cache_key`, ilk çağrı önbelleği yazar, `build/azure_review.db` önbelleği (aynı istek iki kez ödenmez), 429'da bekleyip tekrar.
      - Her yanıt `wabeely/native.py` kontrollerinden geçer; geçemeyen kayıtlar sorunlarıyla birlikte bir kez geri gönderilir.
      - Pilot çıktıları yalnız `native_work/pilot/` altında (git dışında); pipeline DB'lerine yazılmaz.
      - `report` modelleri yan yana koyar; Claude inceleme dosyası her modelde işaretli/sorunlu olan her kayıt + geri kalanın aynı rastgele %10'u. Claude kararları `claude_verdicts.jsonl` (ok / minor / meaning_error / form_error) ile sayılır.
    - **Luna:** `config.yaml → azure_review.models.luna` (`gpt_6_luna_endpoint`, `gpt_6_luna_key`; fiyat OpenAI listesinden $0,10 / $0,01 / $0,50, Azure faturasıyla doğrulanacak). Uç nokta taban adres (`…/openai/v1`) de olabilir: `/responses` eklenir.
    - **Seçim** (seed 91): her hedef dilde 100 rastgele kelime, her birinden rastgele 1 anlam; içerik bitmiş, aktif kelime, 4 ana dilde karşılık var. Prompt örnekleri (ladder, doch, tomar el pelo) hariç. 500 anlam × 4 = model başına 2.000 kayıt, 25 çağrı (20 anlam/çağrı).
    - **Prompt:** genel sözlük prompt'u `native_content.v1` (karar 90). Diğer dillerdeki desteği 4 ana dildeki karşılıklar veriyor; hedef dillerin anlamları birbirine bağlı olmadığından başka hedefin tanımı verilemez.
    - **Tahmin** (`--estimate-only`, flex): Sol low ~$1,1–1,3, medium ~$1,3–1,5; Luna low/medium ~$0,06–0,08.

92. **Ana dil pilotu sonucu: Luna Sol'a yakın, 25 kat ucuz; kontroller gevşedi, prompt v2** (2026-10-29, kullanıcı: "Sonra claude bunları review etsin. 6.1 sol ile 6 luna performanslarını karşılaştırsın. Eğer çok fark yoksa luna ile de yapabiliriz"; "standart çalıştırabiliriz bu pilotu").
    - **Pilot** (`docs/findings/native_pilot_2026-10-29.md`): 500 anlam × 4 ana dil, model başına 2.000 kayıt.
      - Luna medium flex: $0,057. Sol medium standart: $1,486; flex ~8 dk kapasite vermedi.
      - Claude 231 kayıt × 2 modeli okudu. Anlam hatası Luna 1, Sol 0; küçük sorun 6 / 7; yararlı işaret 1 / 1 (detener → TR "tutuklamak", murmurer → TR "mırıldanmak": veritabanındaki karşılık sorunları).
    - **Kontroller** (`wabeely/native.py`): tanımda yalnızca birincil karşılık ve ailesi yasak (alternatifler serbest); çok kelimeli karşılıkta ifadenin tamamı ya da bütün içerik kelimeleri gerekir; aksan değişimi ve DE ayrılabilen fiil `form_used` ile tanınır; karşılığın kendi harfleri serbest (éclair). Pilot çıktılarında kontrol sorunu Luna 23 → 9, Sol 3 → 1.
    - **Prompt `native_content.v2`** (config varsayılanı): yalnızca birincil karşılık tanımdan uzak tutulur, doğal tanım yapay tanıma tercih edilir; dönüşlü fiil işaretlenmez; birincil başka anlama aitse örnekte alternatif + "ambiguous".
    - **`native_pilot.py`:** `--prompt` sürümü (varsayılan config); v1 dışı sonuçlar `results_<model>_<effort>_<sürüm>/`.
    - **Tam koşu tahmini** (251.704 kayıt): Luna flex ~$7, Sol flex ~$94 (standart ~$187). Claude: işaretli + geçemeyen (~%1) + %2 rastgele, çiftlere eşit → ~7.500 kayıt, ~1,5–2 pencere.
    - **Öneri:** Luna v2 mini pilot (~$0,08), sonra Luna tam koşu; işaretli/geçemeyen kayıtlara Sol ikinci görüşü; Claude son kontrolü. Tam koşu kullanıcının nihai onayıyla.

93. **Ana dil prompt'u v3: koalisyonun içerik prompt'undan alınanlar** (2026-10-29, kullanıcı: "deepseek ve openai api ile yaptığımız koalisyonda güzel definition ve örnek cümleler oluşturmuştuk istersen o promptu incele").
    - `content_generate.v5` / `content_audit.v5` / `languages/<dil>.yaml → prompt` ile `native_content.v2` karşılaştırıldı. v3'e alınanlar:
      - kelimenin diğer anlamları ("bunları tarif etme"); `native_pilot.py select` her anlama aynı kelimenin öteki anlamlarını ekler (pilotta 500'ün 194'ünde var);
      - örnek tanımı tekrar etmez, gerçek bir durum gösterir (dil dosyalarındaki örnek çiftiyle);
      - beş dilin üslup kuralları tek, sabit sistem mesajında (önbellekten okunur): küçük harf, Almanca isimlerin büyük harfi, fiil tanımı kalıbı, Amerikan / TDK yazımı, kelime ailesi örnekleri;
      - örnek cümlenin sözcük ve dilbilgisi de CEFR seviyesine uygun.
    - Alınmayan: iki model + denetim + hakem süreci. Burada üretici tek, ücretsiz kontroller + bir tekrar turu + Claude son kontrolü var (karar 92).
    - v2 hiç çalışmadı. Config varsayılanı v3. Pilot seçimi aynı (seed 91, aynı 500 anlam); yalnızca parti metinleri diğer anlamlar satırını aldı (v1 partileri `native_work/pilot/batches_v1/`).
    - Luna v3 mini pilot tahmini ~$0,08 (sistem mesajı ~600 token uzadı).

94. **Luna v3 pilotu: v1'in sorunları çözüldü; kontroller biraz daha gevşedi** (2026-10-29, kullanıcı: "Evet, Luna v3").
    - **Çalıştırma:** aynı 500 anlam × 4, Luna medium flex, prompt v3: **$0,054**. İlk turda kontrol sorunu 160 (v1: 300; 80'i yine içerik filtresine takılan EN partisi), tekrardan sonra 16.
    - **Claude incelemesi** (`native_work/pilot/review_v3.md`): v1'de sorunlu bulunan 15 kayıt, v3'te işaretli ya da kontrolden geçemeyen 21 kayıt ve 100 rastgele v3 kaydı.
      - v1 sorunlarının 13'ü düzeldi: ocupar anlam hatası, primarily, pensar, 500, Juwel, oje, frapper, çiğ; dönüşlü fiillerde gereksiz işaret yok.
      - Kalan küçük sorunlar: murmurer (nehir "mırıldanıyor"; işaret yok), felino (yalnız aslan ve kaplan).
      - 100 rastgele kayıtta anlam hatası 0, küçük sorun ~2 ("tous les deux" ve "zorla" tanımları ağır).
      - Yeni yararlı işaret: tesettür → EN birincil "hijab" yalnız başörtüsü.
      - Yeni hata türü: iki kayıtta tanım birincil karşılığı kullandı (verschweigen → ocultar / cacher); kontrol yakaladı.
    - **Kontroller:** ES zamir ekli mastar (darle, ponerlo); DE ünlü değişen ayrılabilen fiil (hielten … inne, hat … inne); bölünmüş `form_used` (… ile ya da kelime kelime). Kalan sorunlu kayıt: Luna v1 8, Sol 1, Luna v3 12; hepsi gerçek sorun.
    - **Azure toplam:** ~$50,2 / $200.
    - **Öneri:** tam koşu Luna medium + v3 (~$7). İşaretli ve kontrolden geçemeyen kayıtlara Sol ikinci görüşü (~%1, ~$1–2). Claude son kontrolü: işaretliler + %2 rastgele, çiftlere eşit (~1,5–2 pencere).
      - Önce ücretsiz iki iş: `native_pilot.py`'ye tüm anlamlar kipi ve sonuçları pipeline DB'lerine `native.record` ile yazan içe aktarma.
      - Tam koşu kullanıcının nihai onayıyla.

95. **Ana dil tam koşusu için araç: tüm anlamlar, ikinci görüş, içe aktarma** (2026-10-29, kullanıcı: "Evet yaz"; "Full run sonunda verisetine anadilde definition ve anadilde example cümle eklenecek doğru mu? Her dil için fulli").
    - **Kapsam:** 5 hedef dilin her anlamı, hedef dil dışındaki 4 ana dilde birer tanım ve örnek: 62.926 anlam × 4 = 251.704 kayıt, 20 çiftin hepsi. Kontrolden geçemeyen ya da işaretli kalan kayıtlar Claude düzeltene kadar yayımlanmaz; yayın öncesi export özetinde eksik / eskimiş / işaretli 0 olmalı.
    - **`native_pilot.py`:**
      - `select --all`: tüm anlamlar (örnek kelimeler dahil), parti başına 20 anlam, kelimenin anlamları yan yana → 3.149 parti (`native_work/full/`, git dışında).
      - `run --second-from <sonuç>`: yalnız o koşunun işaretli/sorunlu kayıtları, başka modelle.
      - `run --max-cost`: sınıra gelince yeni çağrı gönderilmez.
      - `import <temel> <ikinci>… --yes`: kontroller içe aktarmada güncel haliyle yeniden çalışır. Temel kayıt geçiyorsa ve işaretsizse o yazılır; değilse geçen ilk ikinci görüş. İşaretler korunur (Claude okur). Hiçbir yerde geçemeyen kayıt yazılmaz. `select`'ten sonra kaynağı değişen kayıt (parmak izi farkı) yazılmaz. Yazım `wabeely.native.record` ile.
    - **Tahmin** (`--estimate-only`, formül cömert): Luna medium flex ~$8,4 (tekrar dahil ~$9,6); pilottan ölçekle ~$7. Sol flex formülle ~$167, pilottan ölçekle ~$93. Luna ikinci görüş için Sol: işaretli/sorunlu ~%1 → ~$1–2. Süre: 6 paralel çağrıyla ~3,5–4 saat.
    - **Sıra:** Luna tam koşu → Sol ikinci görüş → DB yedekleri → `import` → `export` → Claude son kontrolü (işaretliler + %2 rastgele, çiftlere eşit) → `apply-fixes` → `export` (eksik/eskimiş/işaretli 0) → `publish_to_app` (uygulamada HintType hazır olunca).

96. **4. ipucu ana dilde boşluklu cümle (`native_cloze`)** (2026-10-29, kullanıcı: "2 numara gibi olsun. Böylece format uyumlu olur: 1- tanım 2- boşluklu cümle 3- tanım (anadilde) 4- boşluklu cümle (anadilde)").
    - Merdiven: tanım → boşluklu cümle → ana dilde tanım → ana dilde boşluklu cümle → kelimeyi aç. `hint_types`: definition 1, cloze 2, native_definition 3, **native_cloze** 4 (strength 2; karar 90'daki `native_example` yerine), translation 5.
    - Üretim değişmedi; yeniden üretim gerekmedi. Ana dildeki tam cümle `examples`'ta kalır (vurgu karşılıkta, kelime kartı için). İpucu metni aynı cümlede karşılığın boşaltılmış hali.
    - `wabeely/native.py`: `cloze_spans` / `cloze_text` önce çözümleyicinin bulduğu biçimi, sonra tireli kelimeyi, en son `form_used` parçalarını (… ile ya da kelime kelime) boşaltır.
    - Kontrol: karşılık boşaltılamıyorsa örnek geçmez (doğrulanamaz dilbilgisi kelimelerinde `form_used` yoksa Claude'a kalır).
    - Export özetine "boşluklu cümle yok" sayısı eklendi; yayın öncesi 0 olmalı.
    - Uygulama: `HintType`'a enum'un sonuna `nativeDefinition`, `nativeCloze`; merdiven `[definition, cloze, nativeDefinition, nativeCloze]`.

97. **Prompt v4: ana dil örneği yeni sahne, gerçekçi ve boşlukla tahmin edilebilir; "source" işareti** (2026-10-29, kullanıcı: "Acaba sıfırdan mı yaptırsak? Daha düzgün prompt ile?"; "Evet, pilot").
    - Sebep: v3 hedef örneğin çevrilmesine izin veriyordu. Anlamsız bir hedef örnek ("Mi hija ya sabe contar hasta el uno.") 4 dile yayıldı ("Kızım artık ____ kadar sayabiliyor."). 4. ipucu da çoğunlukla 2. ipucunun çevirisi oluyordu.
    - `prompts/native_content.v4.md`: model ipucu sırasını bilir; örnek hedef örneğin çevirisi olmaz (yeni sahne); gerçek hayatta doğru ve doğal ("ana dili konuşan biri tuhaf bulur mu?"); boşluk doldurulunca kelimeyi göstermeli (sayı, gün, renk için kesinleştiren bilgi). Yeni işaret `source`: hedef tanım ya da örnek yanlış, mantıksız ya da doğal değil; girdinin bütün ana dillerinde verilir.
    - Pilot (aynı 500 anlam, Luna medium flex, $0,058): 100 anlam × 4 okundu. Yeni sahne ~%95; açık hata 3 kayıt (~%1: "zor durumda soktu", "kritisch kritisieren", binanın isolement'i); tahmini zor boşluk ~%3 (çoğu sıra sayısı / miktar). `source` 8 anlamda (%1,6), 6–7'si haklı (pos etiketi, escritorio, "marcó un gol en la meta", radyum tanımı). 
    - Kod: `source` işareti `FLAGS`'a eklendi (işaretli → export dışında). `cloze_spans`: `form_used` cümlede tek parça olarak geçiyorsa ve çözümleyiciyle çakışıyorsa o boşaltılır ("Kaleci, şutu ____ çizgisinde", "en quelque sorte" bütün).

## Uygulanan yorumlar

- **Ingest:**
  - İçinde nokta olan ya da tamamı büyük harf olan her varyant kısaltma sayılır ve elenir; bu kısaltmanın küçük harfli hali (`am`) de elenir.
  - Büyük harf içeren varyant özel isim sayılır. Tire, kesme işareti veya aksanlı harf içeren varyant `non_alpha` olarak elenir.
  - 1–2 harfli ve 8+ harfli lemmalar sözlükte kalır, sadece `game_length_ok=0` olarak işaretlenir.
- **Çekimli haller:** `languages/en.yaml → blocked_forms` her zaman elenir (am, is, was, did, has…). Küratörsüz kaynaklarda (Openjam, `reject_inflections: true`) aynı POS'taki başka bir adayın çekimi olan kelime de elenir (`promising`/verb → `promise`). Küratörlü CEFR-J'nin `found` ve `glasses` gibi maddelerine dokunulmaz.
- **Openjam'deki özel isimler** (collins, douglas, orlando) deterministik olarak ayıklanamıyor. 2a'da iki model de `unsuitable` derse lexeme düşer.
- **Aşama 2:**
  - `game_eligible` için iki model farklı derse muhafazakâr davranılır: `false`.
  - Çarka sığmayan lemmanın sense'leri her zaman `game_eligible=0` olur.
  - Hakemin C2 dediği sense kapsam dışı kalır ve düşer.
  - Sense birleştirmede belirsizlik (benzerlik 0.2–0.5 arası ya da iki aday için rekabet) varsa tek bir `senses_merge` çağrısı yapılır.
- **Aşama 3 çeviri (v2):** İki model de diğerinin önerisini kabul ederse birincil karşılık `better` oylarıyla seçilir:
  - Oylar eşitse ve iki model de kendi önerisini daha iyi bulduysa karar hakeme gider.
  - Diğer eşit durumlarda daha az kelimeli olan birincil olur.
- **Aşama 3 tanım/örnek:** Deterministik kontrole takılan metin, hata listesiyle birlikte en fazla 2 kez üreticiye geri gönderilir. Bu geri dönüşler "1 yeniden üretim" hakkına sayılmaz; o hak denetimden kalan metin içindir.
- **Model seçimi** (2026-09-26 fiyatları):

  | Rol | Model | Fiyat (USD / 1M token, giriş/çıkış) |
  |---|---|---|
  | A | `deepseek-flash`, düşünme modu kapalı | 0.30 / 1.20 (yoğun saat; indirimli saatlerde yarı fiyat) |
  | B | `gpt-6-luna`, `reasoning_effort=low` | 0.10 / 0.50 |
  | Hakem | `gpt-6-luna`, `reasoning_effort=high` (pilot 1: `gpt-6-sol`, 2 / 10) | 0.10 / 0.50 |

  Reasoning modelleri temperature parametresini desteklemeyebilir; bu yüzden OpenAI tarafında düşük temperature yerine düşük `reasoning_effort` kullanılıyor.
- **Batch API** henüz uygulanmadı (`use_batch_api: false`). Pilot için gerekmiyor.

98. **Tam sözlük incelemesi: önce Luna, sonra Luna'nın notlarıyla Sol** (2026-10-29, kullanıcı: "Önce full database'de Luna çalıştırsak … Daha sonra full SOL çalıştırsak ve o da hem her şeyi sıfırdan incelesin … lunanın tik atmadıklarına notları okuyup"; "Flex (~$47)").
    - Kapsam: hedef tanım ve örnek (1. ve 2. ipucu), 4 dildeki karşılıklar, anlam, eksik anlam, tür, cinsiyet, seviye, başlık yazımı. Ana dil metinleri (3. ve 4. ipucu) dahil değil; inceleme bitince v4 ile temiz kaynaktan yeniden yazılır.
    - `prompts/dictionary_review.v1.md` (Luna) ve `.v2.md` (Sol: Luna'nın düzeltmeleri "yardımcı editörün notları", her nota kabul / ret). Araç: `tools/review/azure_review.py --prompt … --notes-from results_luna_medium_v1 --patient --max-cost`; ilerleme `tools/review_progress.py`.
    - Pilot (202 anlam): Sol, Luna'nın yanlış 7 notunun 7'sini reddetti; bilinen 7 hatanın 5'i bulundu. Bulgu: `docs/findings/dictionary_review_pilot_2026-10-29.md`.
    - Tam koşu flex'te, sınırlar dil başına Luna $1,5, Sol $10.

99. **Uygulamaya giden kopya inceltilir; ipuçları tablolardan üretilebilir** (2026-10-29, uygulama ajanının ölçümü ve önerisi, kullanıcı: "Database temizle ve publish_to_app.py yap").
    - `tools/publish_to_app.py` kopyada şunları atar ve VACUUM çalıştırır: `concepts`, `senses` concept_id / sense_key / commonness / game_eligible, `puzzles.quality`, `hint_types.strength`, boş `example_translations`, `curricula`, `curriculum_items`. `dist/content.db` tam kalır (inceleme araçları sense_key ve concepts kullanır). 197,8 → 186,2 MB.
    - Export'a eklendi: `definitions.gives_away`, `translations.gives_away` (rank 1 çeviri ipucu), `examples.gives_away` ve `examples.highlights` (rank 1 cümlenin boşaltılan aralıkları "a-b;c-d"). Gerçek veritabanında 877.623 ipucunun hepsi bu tablolardan birebir üretiliyor (test: `test_hints_can_be_built_from_the_tables`).
    - `hints` tablosu, uygulama ipuçlarını kendisi üretene kadar kalır; sonra publish onu da atar (~80 MB).
    - Güncelleme (aynı gün, uygulama ajanı): `senses.commonness` uygulamada kullanılıyor (bonus kelimeler, eşleştirme sırası), kopyada kalır. Uygulama ipuçlarını artık kendisi üretiyor: kopyadan `hints` ve `hint_types` da atılır; `publish_to_app.py`'deki HintType kontrolü kaldırıldı (uygulamada `fromDb` yok). Kopya `meta.app_copy` = 2 taşır; eski kurallarla yapılmış kopya yeniden yapılır.

100. **Takip kararlarını Sol verir, Claude yalnız "emin değil"lere bakar** (2026-10-30, kullanıcı: "iyi net bir promptla … SOL"; "tüm önerilerini kabul ediyorum").
    - `prompts/dictionary_followup.v2.md` (görevler: decide = anlam silme / başlık, repair = kontrolden geçemeyen düzeltme, missing = eksik anlam; her kararda güven high/low). Araçlar: `tools/review/build_followup_batches.py`, `azure_review.py --schema followup`, `tools/review/collect_followup.py`.
    - Politikalar: kendi başlığı olan kadın biçimleri kalır (Kellnerin, actriz); Türkçede yaygın bitişik yazım kalır; ortaç sıfatlar ve bilinçli edat/çekimli girdiler kalır; başka türde eksik anlam geçerli.
    - Kullanıcı (aynı gün): şapka/yazım ayrıntısına takılma; önemli olan anlam, bulmaca, tanım ve örnek. **Başlık değişikliklerinin hiçbiri uygulanmadı.** 27 Türkçe çekimli biçim (senin, onun, buraya, dışarıda, başarıyla…) **kalır**.
    - Uygulanan: 431 "emin" karar (~200 silme, ~230 onarım). Export'ta 317 bulmaca (%1,7) atlandı; onarım bekliyor. "Emin değil" 331 madde `reports/dictionary_followup_2026-10-30/<t>_low.jsonl`.
    - Maliyet ~$5,2 (flex, son 3 parti standart; önbellek anahtarı tier'ı içerdiği için standarda geçişte biten partiler yeniden gönderildi, ~$1).

101. **Eksik anlamlar pipeline ile eklenir** (2026-10-30, kullanıcı: "eksik içeriği de tamamlayalım. pilotunu yap kontrolünü sağla full halini … başlat").
    - `tools/add_missing_senses.py`: Sol'un "emin" kabul ettiği eksik anlamları mevcut kelimelere yeni anlam olarak ekler (sense_key gloss'tan, manual_fixes field add_sense); içerik `python -m wabeely --target <t> run` ile (DeepSeek + Luna, iki model + kontroller).
    - Pilot: 5 × 20 anlam, $0,11, içerik iyi. Tam koşu: 3.883 anlam, tahmin ~$4,4.
    - Tam koşu bitti (2026-10-30): 3.883 anlam, $3,98 (pilot dahil); 3.845 done, 38 review. Export temiz; toplam anlam 66.563. Devir belgesi: `claude_to_codex.md`.


102. **V4 hariç hazırlık turu ve özgün 500 kayıtla kör Azure doğrulama pilotu** (2026-10-30, kullanıcı: "veritabanını 1 tam tur hazır hale getir … anadil definition ve anadil example hariç"; ardından "500 pilot’u öne mi alsak … gece … flex").
    - Öncelikler anlam doğruluğu, bulmaca tutarlılığı, doğal/doğru tanım ve örnek; kozmetik yazım kapsam dışı. Hazırlık sürerken kullanıcı gece koşusuna karar verebilmek için pilotun öne alınmasını istedi.
    - `prompts/final_verification.v1.md`: eski inceleyicinin notları verilmeden her anlam ve dört ana dil tek tek kontrol edilir. Native v3 örneğinin hedef örneğin çevirisi olması tek başına kusur sayılmaz; mevcut metinler anlam/doğallık açısından incelenir. Eksik ana dil metni uydurulmaz, unavailable işaretlenir.
    - `azure_review.py --schema final`: tam anahtar ve dil kapsamı doğrulanır. Eksik, tekrarlı veya ilgisiz anahtarlı yanıt tamamlanmış sayılmaz. Ham ücretli yanıt önbellekte tutulur; kapsam hatası ayrı kaydedilir.
    - Pilot girdisi `reports/manual_pilot_2026-10-30/sample.jsonl` dosyasının özgün ve hash’i doğrulanmış 500 kaydıdır. Düzeltme sonrası veriyi kullanıp bilinen hataları testten çıkarmak yok. Sibling bağlamı hâlâ değiştirilmemiş export'tan alındı. Önceki bulgular modele gönderilmez.
    - Başarı ölçütleri: önceki 7 açık bulguyu yakalama, 6 küçük iyileştirmenin ayrımı, ek önerilerin doğruluğu, yanlış düzeltme oranı, 500/500 kayıt ve 20 çift kapsamı. Bu küçük bilinen hata seti tüm veride hatasızlık garantisi değildir.
    - 25 parti × 20 anlam, Sol medium flex. `--estimate-only`: yaklaşık $0,80. Ücretli pilot henüz başlamadı; maliyet gösterildikten sonra işe özel onay alınacak. Standarta kendiliğinden geçilmez.
    - Bulmaca onarım aracı, sağlam dondurulmuş bulmacaların kimlik/payloadlarını korur, etkileneni emekliye ayırıp yeni ID üretir; emekli ID tekrar kullanılmaz. Yeni üretimde sağlam bulmacaların kullanım/ödünç bütçesi hesaba katılır. Henüz tüm veri üzerinde uygulanmış sayılmaz.
    - Hazırlık ve pilot ilerlemesi `reports/readiness_round_2026-10-30/` altında; üretim DB yedekleri `build/readiness_backup_2026-10-30/`.


103. **Son inceleme v2: alternatifler serbest, dil varyantları ve işe yarayan boşluklar korunur** (2026-10-30, kullanıcı: "tamam netleştir ve yeni pilotu çalıştır").
    - V1 kör pilotu tamam: 500/500, 25 parti, $0,774; önceki 7 açık bulgunun 7’si de bulundu. Ancak model, native tanımlarda serbest olan alternatif karşılıkları da yasak saydı; ayrıca kabul edilen dil varyantlarına ve zararsız artikel/noktalama aralıklarına gereksiz itirazlar üretti.
    - `final_verification.v2`: native tanımda yalnız birincil karşılık ve ailesi yasak; alternatifler ve aileleri serbest. Çok kelimeli karşılığın sıradan tek bileşeni tek başına sızıntı değildir. Standart kabul edilen varyantlar düzeltilmez. Boşlukta gramatik zamir/artikel/noktalama için otomatik tam-ifade zorlaması yapılmaz; asıl sözcüksel cevabın açığa çıkması değerlendirilir. Öğrenici tanımı gereksiz ansiklopedik genişletilmez; gerçek anlam hatasıyla yararlı küçük iyileştirme ayrılır.
    - Yeni sürümde pilot kelimelerinden örnek yok; önceki notlar modele gösterilmez. Aynı özgün 500 kayıt, aynı model/effort/flex ve çıktı şemasıyla karşılaştırılacak. Kullanıcı yeni pilotu açıkça başlatmamı istedi; beklenen maliyet yaklaşık $0,80 olarak bildirildi. Bu onay full koşu veya native v4 üretimi onayı değildir.


104. **Son inceleme v3: önce anlam ve olgu, sonra editoryal filtre** (2026-10-30, kullanıcı: “v3’ü hazırla ve tekrar pilot çalıştır. Daha sonra başka 500’lüde de deneriz”).
    - V2 aynı 500 kayıtta 73 not üretti; v1’de reddedilen 51 alan uyarısını tekrarlamadı, ancak bilinen 7 açık hatanın yalnız 5’ini yakaladı. Yeni sürüm problem tespiti ile güvenli düzeltme önermeyi ayırır: düzeltmesi belirsiz sorun boş yeni değer ve açık insan incelemesi notuyla korunur.
    - `final_verification.v3`: her örneğin tüm önermesi, bağlamdaki çok anlamlı sözcükler, dört dildeki bütün karşılıklar ve ana dil metinlerinin bağımsız doğruluğu önce incelenir. Akıcı cümle yanlış anlam veya yanlış olguyu örtemez. Editoryal istisnalar semantik kontrolün yerine geçmez. Alternatiflerin serbestliği ve kabul edilen dil varyantlarının korunması devam eder; sıradan yardımcı fiiller zorunlu gizlenecek sözcüksel cevap sayılmaz.
    - Pilot örnekleri, bilinen hatalar veya geçmiş değerlendirmeler prompt’a eklenmedi. Aynı özgün 500 kayıt, 25 × 20 parti, aynı Sol medium flex, aynı girdi ve çıktı şeması kullanılır. Bu turda girdi zenginleştirmesi/boşluk render değişikliği yapılmadı; değişen yalnız prompt. Ayrı 500 kayıt sonraki bağımsız test için planlı, bu koşuda yok.
    - `--estimate-only`: yaklaşık $0,80. Kullanıcının bu koşuya açık başlatma talimatı kapsamında çalıştırılır; full koşu ve native v4 üretimi kapsam dışı. Standart tier’a geçiş yok. Önceki prompt dosyaları korunur.
    - V3 tamamlandı: 500/500, 85 alan notu / 63 anlam, $0,7267; 192 test geçti. Eski 7 maddeden 6’sı, yeniden değerlendirilen 5 daha açık maddenin 5’i, 6 küçük iyileştirmenin 6’sı bulundu. Koşu sırasında eski insan kıyasında hata saptandı: koza ören kelebek türleri var; capullo kesin hata sayılmamalı. Stark ise bağımsız örnek kabulü ile çeviri sadakati ayrılarak değerlendirilir. Tarihsel kıyas korunur, düzeltme ayrıca belgelenir.
    - Kullanıcının koşu sırasındaki açıklaması: kelimeyi doğrudan vermeyen, anlamı yeterince öğreten tanımlar için teknik sözlük ayrımlarında gereksiz düzeltme yapılmasın (geviş / yeniden çiğneme). Çalışan prompt değiştirilmedi; insan değerlendirmesine ve ilerleme kaydına işlendi. TDK doğrulamasıyla geviş için 13 alanlık toplu değişiklik reddedildi. Hiçbir API önerisi otomatik uygulanmadı. Yeni 500 ve full koşu başlamadı. Rapor: `docs/findings/final_verification_pilot_v3_2026-10-30.md`.


105. **Eksik anlamlar API yerine doğrudan Codex tarafından hazırlanır; gece hazırlığı sürdürülür** (2026-10-30, kullanıcı açık talimatı).
    - Native v4 üretimi, ikinci500 pilotu ve full flex bu gecelik turun dışında. Eksik183 aday için ücretli içerik çağrısı yok; hedef tanım/örnek ve dört karşılık doğrudan yazılır. Mükerrer adaylar gerekçeli elenir.
    - `tools/import_manual_senses.py`: tüm partiyi mevcut dil/çeviri/boşluk kontrolleriyle önce doğrular; sonra tek transaction içinde yazar; tam dört dil, isim gender bilgisi ve kaynak adayla birebir kimlik gerekir. `codex_manual_missing_102` izi sayesinde idempotent. LLM çift onayı varmış gibi etiketlenmez, native tanım/örnek üretmez.
    - Checkpoint:72 anlam eklendi (TR13,DE8,FR14,ES15,EN22), sayfiye1 mükerrer elendi; EN110 aday kaldı. Önceki50 düzeltmeye DE verlegen düzeltmesi eklenerek51 mevcut kayıt düzeltmesi oldu. Export bu yeni verileri henüz içermiyor.
    - Bulmaca ikame üretimi aynı kurallarla8 farklı deterministik yerleşim sırası dener; yeni testlerle197/197 geçti. Kuru koşu tr/C1 için51 yerine49 buldu; asıl dosyalar değişmedi. Güncel export sonrası çözüm bekliyor.
    - 5 saatlik limit100% ve ordinaryUsageAllowed=false olunca ilerleme kaydedildi; devam otomasyonu son kullanıcı talimatlarıyla güncellendi. `reports/readiness_round_2026-10-30/NIGHT_HANDOFF.md` ve progress.json esas alınır. Hazırlık henüz bitmedi.


106. **V4 hariç hazırlık turu tamamlandı; gerçek %1 denetimi ve kimlik koruyan bulmaca onarımı** (2026-10-31).
    - 331 düşük güvenli kayıt sonuçlandırıldı; ilk183 adayın180'i ve uzlaştırmada kurtarılan5 kullanım olmak üzere185 yeni anlam doğrudan Codex tarafından yazıldı.3 mükerrer eklenmedi.174 mevcut alan ve17 iç gloss onarımı uygulandı;53 kuyruk kaydı kapandı, beş dilde açık kuyruk/content review0.
    - İlk150 tabakalı örnek gerçek tarihsel evrenin %1'i değildi. Bu yöntem son kontrolde düzeltildi:26397 uygulanmış eski düzeltmeden (add_sense hariç) eşit olasılıklı264 kayıt seçilip tamamı okundu.150 ek örnekle3 çakışma:411 farklı düzeltme.264 içinde4 yanlış eski silme bulundu (%1,52 örneklem oranı, DB hata oranı değildir): ES granito/pimple_skin ve TR karşıdaki/the_one_opposite,yufka/thin_fragile,yuvalamak/make_nest. İçerikleri doğrudan hazırlanıp aynı tarihsel sense_key ve globalID ile geri alındı. İçe aktarıcı geri alma için önceki uygulanmış drop_sense kanıtı ister; canlı kimliği üzerine yazmaz.
    - Bulmaca denetimi yalnız eski317 atlanan gridi değil, değişen kaynak/seviye/uygunluk ve tekrar bütçelerini de kapsadı:988 geçersiz emekli,969 yeni;17682 eski grid ID/payload korundu.669 gridde yalnız bozuk bonuslar temizlendi; final tamlık denetiminde TR28 gridin32 eksik geçerli bonus bağlantısı da eklendi. Emekli ID'ler tekrar kullanılmadı, --force kullanılmadı.
    - Kotalar/geometri gevşetilmedi. C1 kapasite açığı nedeniyle TR4,DE7,ES1,FR7 toplam19 ikame eksikliği açık sayı azalmasıdır; bozuk grid tutulmaz.18651 geçerli bulmaca kaldı, export atlanan0.
    - Son dist/content.db:43540 kelime,66783 anlam. Integrity ok/FK0; hedef tanım/örnek ve dört birincil karşılık kapsamı tam; vurgu/boşluk aralıkları, eski kimlikler, sağlam grid payloadları, donmuş-export eşleşmesi, tekrar bütçeleri ve bonus tamlığı kontrollerinde hata0.201/201 test geçti. Kaynak export sonrası yalnız mevcut donmuş bulmaca tabloları standart puzzles komutuyla yenilendi.
    - Native v4 üretimi, yeni bağımsız500 ve full flex BAŞLATILMADI; bu turda ücretli içerik API çağrısı yok. Uygulama deposuna aktarım, uygulama kodu değişikliği ve push yok. Yeni500/native v4/full sırası sonraki kullanıcı kararıdır. Hazırlık hatasızlık garantisi değildir.
    - Rapor: docs/findings/readiness_round_2026-10-31.md. Makine kanıtı: reports/readiness_round_2026-10-30/final_verification.json; aynı dizinde uniform_audit_verdicts.jsonl ve progress.json. Tamamlanınca gecelik devam otomasyonu silinir.


107. **Temiz kaynakla native v4 flex pilotu ve1000 çiftin doğrudan incelemesi** (2026-10-31, kullanıcı: her dilden50–100 anlam, flex, Codex review).
    - Güncel kaynaklardan seed20261031 ile her hedef dilden50 kelime/1 anlam seçildi:250 anlam×4=1000 çift;20 yön ve A1–C1 kapsandı. Prompt örnekleri dışarıda; önceki native pilotuyla3 anahtar çakışır. Native v4 değişmedi. Luna medium/flex,25 ilk parti+5 tekrar; ek API inceleyici yok,1000 çiftin tamamını Codex okudu.
    - Tekrar sonrası kapsam1000/1000, otomatik red1, model işareti1. Manuel:912 sorunsuz,26 küçük not,7 dil/anlam/kullanım düzeltme notu,10 zayıf cloze,45 hedef sahneye fazla yakın örnek notu. Son45 anlam hatası değildir; küçük/teknik ayrımlar ayrı tutulur. Yanlış dilde tarde, koşula kayan solange, Blut yerine Blutgruppe, hatalı Fransızca uyum ve birkaç doğal olmayan kullanım görüldü.
    - Speck ambiguous işareti Duden'le yanlış alarm olarak değerlendirildi. Attacher→DE sonlu yan cümleyle biten tanım anlam/dil açısından doğru; otomatik son-mastar şablonu reddi içerik hatası sayılmaz.
    - Kaydedilen29 başarılı yanıtın tamamı flex; maliyeti$0,03886823. Bir FR content_filter yanıtının token/maliyeti mevcut araçta kaydedilmedi; kesin fatura toplamı iddia edilmez. Eksik40 kayıt tekrar turunda tamamlandı. Full öncesi parse edilemeyen yanıt muhasebesi düzeltilmeli.
    - Native v4 full koşusu, v5 koşusu, yeni500 full-review pilotu veya full review başlatılmadı; pipeline'a import yok. Öneri: seçili anlam/sözcük kontrolü, doğal dil son okuması, bağlamı belirleyen boşluk ve bağımsız sahne seçimiyle v5 hazırlayıp aynı250'de karşılaştırma. Rapor docs/findings/native_v4_pilot_2026-10-31.md; kanıt reports/native_v4_pilot_2026-10-31/.


108. **Native v5: anlamı kilitle, doğal dilde son oku, bağımsız sahne seç ve gerçek boşluğu sınayıp düzelt** (2026-10-31; kullanıcı daha güçlü prompt ile devamı kabul etti).
    - V4 değişmeden korunur; native_content.v5 yeni sürümdür, config varsayılanı v5 olur. Full koşu ayrıca onay gerektirir. Öncelik anlam ve doğal dil; teknik ayrımlar veya mutlak tek-cevap zorlamasıyla yapay anlatım istenmez.
    - V5 seçili anlam, aktör/etkilenen kişi, zaman/neden/koşul ilişkilerini korur; yeni birleşik sözcüğü çekim saymaz; doğal dil/tamlayıcı/uyum/yabancı sözcük son okuması ister. Önce farklı olay/iletişim amacı seçer, sonra örneği yazar; hedefteki isimleri değiştirip çevirmez. Gerçek cloze zihnen sınanır; sayı/gün/renkte belirleyici bağlam gerekir, sıradan eş anlamlılar serbesttir.
    - Worked örnekler pilot dışındaki ladder/tomar el pelo/sieben:7 native kayıt çıktı şeması ve gerçek deterministik kontrollerle geçti. Yeni sayı örneği hedefin takvim sahnesini kullanmaz. Türkçe/French/German uzunluk şablonları ve Alman son-mastar şartı açık; flag'ler zorlanmaz, bilinen bir kullanımı daha sık diye doğru öteki kullanım reddedilmez.
    - V4 pilotuyla byte-birebir aynı250 anlam ve25 parti ayrı native_work/pilot_v5_2026-10-31 klasörüne kopyalandı. Model/effort/tier/parti aynı kalır: Luna medium flex. Kaynak anlamlar, karşılıklar ve model çağrı kodu değiştirilmez; değişken yalnız prompttur. İnsan bulguları satır bazında API'ye verilmez; örneklerde pilot sözcükleri yoktur. Bu eşleştirilmiş geliştirme testi bağımsız başarı kanıtı değildir; sonra ayrık örneklem gerekir.
    - Pilot tahmini ve sonuçları reports/native_v5_pilot_2026-10-31/ altında kaydedilir. Full native üretimi veya full verification incelemesi başlamaz. V4 aracındaki content_filter yanıt muhasebesi sınırlaması ayrı kalır; bu prompt karşılaştırmasında çağrı davranışı değiştirilmez.
    - V5 pilotu tamam:30/30 kaydedilmiş yanıt flex,1000/1000 çift, maliyet$0,04323255; otomatik tekrar59, final red1 (gerçek interdire cevap sızıntısı), model işareti0.1000 çiftin tamamı kaynak+gerçek cloze ile doğrudan yeniden okundu;201 test geçti, kaynak DB değişmedi.
    - Eşleştirilmiş manuel karşılaştırma V4→V5: ana dil/anlam/kullanım/sızıntı notu7→3, zayıf cloze10→4, sahne benzerliği45→41; küçük notlu çift26→26. Önceki7 ana nottan6 düzeldi,1 kaldı,2 yeni sorun çıktı. Sahne kategorisinde37 eski not çözüldü ama33 yeni not çıktı; güçlü iyileşme iddia edilmez. Sayılar DB hata oranı değildir.
    - Öneri V5'i sabit tutup ayrık örnekle doğrulamak ve full üretim sonrası son incelemeyi korumaktır. V6, yeni ücretli koşu/full veya import yapılmadı. Rapor docs/findings/native_v5_pilot_2026-10-31.md; ayrıntılı kararlar reports/native_v5_pilot_2026-10-31/codex_verdicts.jsonl.


109. **Native v6: kullanıcının anlam/doğallık hedefi esas, sahne yeniliği ve tek-cevap ikincil** (2026-10-31; kullanıcı V6 istedi ve hedefini doğru, anlamlı, tutarlı tanım/örnek olarak yeniden açıkladı).
    - V5'te41 sahne notu41 yanlış cümle değildir. Dün sipariş verdi, paket bugün geldi doğru/doğal bir örnektir; boşluğa başka bir zaman uyabilmesi yanlış anlamla aynı ağırlıkta değerlendirilmez. Functionality bütün/tek özellik gibi küçük sözlük ayrımları da kullanıcının yeterli öğrenici açıklaması ölçütüyle orantılı değerlendirilir. Önceki raporlar tarihsel deney ölçütlerini taşır; yeni sınıflandırma onların skorunu geriye dönük değiştirmez.
    - Yeni immutable native_content.v6, varsayılan config v6. Üç öncelik: doğru seçili anlam/ilişkiler, doğal dilbilgisel tanım ve örnek, faydalı fakat mutlak tek cevap gerektirmeyen ipucu. Tümden alakasız yeni sahne zorunluluğu kalkar; kendi doğal cümlesi ve taze bağlam tercih edilir, geçerli ortak konu/kalıp hata sayılmaz. Kaynak hatasını yaymama korunur.
    - Gerçek cevap sızıntısı, yanlış anlam, yanlış sözcük, bozuk gramer ve anlamsız olgu hâlâ esas hatadır. Fiil tanımına birincil karşılığı yazarak mastar şablonunu karşılama yasaktır; bir kontrolden kalan metin onarılırken diğer şartlar korunur. Aynı JSON, uzunluk, dil biçimi ve mevcut deterministik denetimler korunur. Kontroller gevşetilmedi.
    - V5'teki somut örnekler kullanıcıya açıklandı: interdire tanımda doğrudan cevap; iki ekip yakından çalıştı anlaşılır ama kalıp doğallığı zayıf. V6 bu hedeflerle sadeleştirildi. Worked örnekler pilot dışı aynı3 başlık;7 native örnek mevcut kontrollerden geçti,25 mevcut parti render edildi.
    - V6 henüz ücretli API ile denenmedi; full, pilot veya import başlatılmadı. Eski v4/v5 prompt ve çıktıları korunur. Hazırlık kanıtı reports/native_v6_preparation_2026-10-31/preflight.json.
    - V5/V6 yeni kıyasta aynı kullanıcı-odaklı rubrikle puanlanmalı; sadece sahne/tek-cevap ölçütü sadeleştiği için düşen sayı prompt iyileşmesi diye sunulamaz. İki somut düzeltme önerisi mevcut dil kontrollerinden geçti, uygulanmadı. Hazırlık raporu docs/findings/native_v6_preparation_2026-10-31.md.
    - Kullanıcının sonraki “pilot çalıştır” talimatıyla V6 flex pilotu tamamlandı: aynı250 anlam/1000 çift, Luna medium,25 ilk+6 tekrar çağrısı, hepsi flex; $0,03793705.85 çift tekrarlandı; final ham çıktıda3 otomatik red,0 model işareti.1000 çiftin tamamı Codex tarafından okundu:983 sorunsuz,16 küçük/biçim notu,1 Almanca çekim hatası (mit einem Konsonant → Konsonanten). V5 interdire cevap sızıntısı V6'da düzeldi.
    - V6 görülmeden V5 aynı güncel rubrikle yeniden sınıflandırıldı:987/12/1. V6'nın kesin üstünlüğü iddia edilmez; aynı geliştirme örneklemi bağımsız test değildir.3 otomatik red yanlış anlam değil: iki geçerli olumsuz mastar ve13 kelimelik örnek. Ham çıktılar korunarak dört doğrudan düzenleme ayrı reviewed_records kopyasında hazırlandı;1000 çift mevcut denetimlerden geçti.13 diğer küçük iyileştirme notu korunur. Denetimler/prompt/kaynak DB değişmedi, import/full yok. Rapor docs/findings/native_v6_pilot_2026-10-31.md; kanıt reports/native_v6_pilot_2026-10-31/validation.json.

110. **Değişmeyen V6 ile farklı500 anlamlık sınama** (2026-10-31; kullanıcı “farklı500de deneyelim sonucu raporla ama tam üretime henüz geçme”).
    - Her hedef dilden100 farklı kelime/1 anlam, seed20261101:500 anlam×4=2000 çift,50 ilk parti. Eski native pilot, v4/v5/v6 ve prompt örneklerinin hedef dil/kelime çiftleri seçimden çıkarıldı; önceki pilot kelimeleriyle çakışma0. Örneklem çıktılara bakılmadan donduruldu.
    - Aynı immutable V6, Luna medium/flex, aynı mevcut denetimler ve güncel kullanıcı odaklı değerlendirme ölçütü. --estimate-only tahmini tekrar dahil $0,09, kullanıcıya bildirildi; kullanıcının açık pilot talimatıyla başlatıldı. Bütçe durdurucusu $0,20. Tam üretim ve veritabanına import kesinlikle bu talimatın dışında.
    - İlerleme reports/native_v6_holdout_2026-10-31/progress.json içinde. Bütün2000 çiftin incelemesi ve sonuç raporu bu pilotun kapsamıdır; sonuç görülmeden prompt değişmez.
    - Pilot tamamlandı:58 başarılı çağrı (50+8), tamamı flex, $0,07651153;163 çift bir kez tekrarlandı.2000/2000 ham çıktı doğrudan okundu:1961 sorunsuz,31 küçük/biçim notu,8 düzeltme gereken kayıt.19 otomatik red/8 model işareti var.8 açık hatanın2'si otomatik kontrolde tutuldu,6'sı geçti; yalnız işaretlileri incelemek yeterli değil. Bir Türkçe örnekte kaynak birincil outgrow karşılığı da doğal olmayan ifade dayatıyor; diğer sorunlar karışık dil, yanlış örnek/anlam ve dilbilgisi içeriyor.
    - 7 kayıt için uygulanmamış alan önerileri mevcut kontrollerden geçti; outgrow için karşılık incelemesi açık. Tüm8 hatanın kendi anahtarındaki ham API cevabı doğrulandı.2000 kayıt yeniden kontrol edildi;1999 boşluk oluşturulabiliyor, achievable/FR alakasız örneğinde oluşturulamıyor. Kaynak/prompt/girdi hash'leri aynı; import, başka pilot ve full yok. Kullanıcının önce emin olma talimatı gereği denetimsiz tam üretime hazır denmedi. Rapor docs/findings/native_v6_holdout_2026-10-31.md; ayrıntılar reports/native_v6_holdout_2026-10-31/.

111. **V7 kalite şüphesi işaretleme pilotu** (2026-10-31; kullanıcı “pilot testi yap”).
    - Son500 anlam, aynı50 ilk parti, Luna medium/flex ile eşleştirilmiş test. Önceki8 hata veya insan notları modele gösterilmez; prompt örneklerine eklenmez. Bu500 artık bilinen geliştirme örneklemidir, yeni bağımsız örneklem diye sunulmaz. Üretim sonrası ikinci API denetçisi bu koşunun parçası değil.
    - Immutable native_content.v7, config v7. Eski içerik ölçütleri korunur; kendi son çıktısında somut çözülememiş anlam/gramer/doğallık/karşılık/boşluk/dil/olgu şüphesini quality_* işaretleriyle belirtir. Bütün kayıtlara içerik üretir, bildiği hatayı önce onarır, işaret oranı kotası veya güven yüzdesi yok. Eski kaynak/kalıp bayrakları ayrı kalır. Eski sürümlerin şema/cache anahtarları değişmez; yeni enum yalnız v7'de. Kalite bayrakları mevcut inceleme kuyruğuna girer ve ikinci görüşte sessiz silinmez.
    - 203 ücretsiz test geçti;50 parti render edildi. Maliyet tahmini tekrar dahil $0,10 kullanıcıya bildirildi. Açık kullanıcı talimatıyla yalnız pilot başlatılır; bütçe durdurucu $0,20. Tam üretim/import yok. Bütün son çıktılar, işaretsizler dahil, değerlendirilecek: esas ölçüt gerçek son-çıktı hatalarının kaçının işaretlendiği ve kaçının kaçtığıdır. Eski8 hatanın düzelmesi ile yeni şüphelerin yakalanması ayrı raporlanır.
    - V7 pilot tamamlandı:2000 çift,59 başarılı flex çağrısı,170 tekrar, $0,07540626.1961 değişen çift doğrudan,39 birebir aynı çift önceki manuel kararla değerlendirildi; işaretler okunurken gizlendi. İlk7'li hata kararı korundu, son denetimde funcionar/TR iyelikli nesne olarak dilbilgisel okunabildiğinden küçük açıklık notuna alındı:6 açık hata. Modelin2 kalite şüphesi2 gerçek sorunu yakaladı;4 açık hata işaretsiz kaldı.17 toplam işaret+11 otomatik red=28 inceleme kaydı; otomatikler6 açık hatayı yakalamadı. Yalnız işaretlilerle inceleme yeterli değil. Özgün kör karar/adjudication ve nihai metrikler ayrı; rapor docs/findings/native_v7_pilot_2026-10-31.md. Full/import yok.

112. **V8 sade içerik sözleşmesi: bildiği hatayı düzelt, doğal karşılığı zorlamadan doğru anlamı öğret** (2026-10-31; kullanıcı son net V8 hazırlığını istedi).
    - Immutable native_content.v8 hazırlandı, config v8. Esas iş doğru seçili anlamı sade tanım ve doğal gramatik örnekle öğretmek. Aynı/gündelik sahne ve sıradan alternatif boşluk cevapları kabul; yapay benzersizlik istenmez. Bütün çıktının istenen dilde olması, özne/nesne ve sebep/sonuç doğruluğu, yerinde karşılık ve gerçek form_used açıkça denetlenir.
    - V7'de fark edilen yabancı sözcüğün işaretlenip bırakılması giderilmek istendi: bilinen düzeltme önce uygulanır; kalite bayrağı yalnız çözülemeyen son şüpheye. Bozuk birincil karşılık yüzünden yapay metin üretilmez; doğal kuruluş/uygun alternatif seçilir, kaynak karşılık sorunu açık işaretlenir ve mevcut aktarım kapısında tutulur. Önceki pilot kelimeleri/düzeltme cevapları prompt örneği yapılmadı.
    - V7/V8 kalite bayrağı şeması aynı; V6/öncesi şemalar değişmedi.50 parti render edildi. Hazırlık raporu docs/findings/native_v8_preparation_2026-10-31.md; makine kanıtı reports/native_v8_preparation_2026-10-31/preflight.json. Bu talimatla ücretli V8 pilotu veya full/import başlatılmadı; hazırlık API başarısı iddiası değildir.
    - Son ücretsiz paket203/203 geçti; eski worked örnekler birebir korundu, kaynak DB hash'i aynı. V8 hazırlığı tamam; API çıktısı üretilmedi.
    - Kullanıcının “pilot test yapmadın mı? v8 performansı nasıl?” devam talimatıyla aynı500 anlam/2000 çiftte V8 pilotu başlatıldı. Hazırlık ile gerçek API performansı ayrımı açıklandı. Aynı Luna medium/flex,50 ilk parti; tahmin tekrar dahil $0,09 kullanıcıya bildirildi, bütçe durdurucu $0,20. Önceki hata notları modele gösterilmez; full/import kapsam dışında. İlerleme reports/native_v8_pilot_2026-10-31/progress.json içinde.
    - V8 tamamlandı:59 başarılı flex çağrısı,188 tekrar çift, $0,06532211.1.972 değişen çift doğrudan okundu,28 birebir aynı V7 metninin kararı kullanıldı; işaretler içerik incelemesinde gizliydi. Kör içerik sonucu1.973 sorunsuz/22 küçük not/5 açık sorun. Ek olarak doğru remonte au örneğinde hatalı form_used nedeniyle boşluk oluşmadı:1.999/2.000 boşluk.24 model işareti beş içerik hatasının hiçbirini yakalamadı;15 otomatik red cevap sızıntısı ve boşluk sorununu tuttu.39 kayıtlık birleşik kuyruk altı esas içerik/boşluk sorununun ikisini yakalıyor, dördü dışarıda kalıyor. V7'nin6 hatasından4'ü düzeldi,2 sürdü,3 yeni hata var. Aynı geliştirme örnekleminde6→5 güçlü üstünlük kanıtı değildir; yalnız işaretlileri inceleme doğrulanmadı. DB/prompt/girdi değişmedi; full/import ve yeni API işi yok. Rapor docs/findings/native_v8_pilot_2026-10-31.md.

113. **V8 tam anadil tanım/örnek üretimine kullanıcı onayı** (2026-10-31).
    - Kullanıcı V8 pilotunu kabul edip mevcut haliyle flex tam üretimi açıkça istedi. Sıra: tüm anadil içeriklerini üret; işaretli/otomatik kontrolden kalanları Codex inceleyip düzeltsin; ardından ayrı bir tam veritabanı review koşusu. Pilotun işaretsiz hataları kaçırdığı biliniyor; sonraki tam review işaretsiz kayıtları da kapsamalı.
    - Kaynak güncel pipeline DB'lerinden donduruldu:66.783 anlam,267.132 native çift,6.680 ilk parti (pilotla aynı10 anlam/parti), beş hedef dil. Aynı immutable V8, Luna medium/flex,4 worker. --estimate-only: ilk tur ~$11,03, tekrar dahil ~$12,68; kullanıcıya başlatmadan önce gösterildi. Yeni çağrı durdurma sınırı $15; mevcut uçuşta çağrılar bitebilir. Model/tier otomatik yükseltilmez.
    - Tek gizli kalıcı worker build/run_native_full_v8_2026-10-31.ps1 ile başlatıldı; başarılı her yanıt mevcut Azure önbelleğine kaydedilir. Sonunda yalnız üretim ve --sample 0 inceleme raporu hazırlanır. Ayrı ücretli reviewer/import/export/publish otomatik başlatılmaz. Kaynak/prompt/girdi hash'leri ve devir: reports/native_full_v8_2026-10-31/progress.json ve HANDOFF.md. Bu karar yalnız başlatmayı kaydeder; tamamlanma iddiası değildir.

114. **V8 onaylı anadil içerikleri veritabanına uygulandı** (2026-10-31).
    - Kullanıcı açıkça DB’ye uygulama talimatı verdi. Beş DB, content.db ve ID kaydı yedeklendi. 267.132 V8 çift, 5.899 onaylı inceleme kararı ve karşılık/kaynak deltaları birlikte uygulandı. Değişen 10 kaynağın 40 anadil çifti tekrar okundu ve kontrol edildi. Kontroller gevşetilmedi.
    - dist/content.db yeniden oluşturuldu; son bir span düzeltmesi mevcut native/export yardımcılarıyla iki DB katmanına da yazıldı. 267.132 native tanım/cloze ve tüm metinler doğrulandı. Kelime/anlam ID’leri ve 18.651 bulmaca korundu; bütünlük temiz, 204 test geçti. wornout → worn-out yazımı mevcut ID’lerle taşındı.
    - Ücretli API, alt ajan, temiz %10 örneklem, uygulamaya publish ve push yok. Ayrı tam-veritabanı review sonraki iştir; güncel DB’den yeni girdi gerekir. Kanıt reports/native_full_v8_2026-10-31/application_2026-10-31/REPORT.md.


115. **V8 sonrası güncel devir ve kalite planı belgelendi** (2026-10-31).
    - Kullanıcı yapılanları yeni sohbetin anlayacağı şekilde belgeleme ve %10 rastgele test / full API review sırasını açıklama istedi. Bu bir çalıştırma talimatı değildir. Üretilip uygulanan sürüm V8; V9 çıktısı bulunmadı.
    - Önerilen sıra: güncel uygulanmış V8’in henüz incelenmemiş işaretsiz havuzundan yaklaşık %10 orantılı rastgele insan incelemesi; bulguların uygulanması; native tanım/örnek/boşluk alanlarını da taşıyan reviewer hazırlığı/pilot/yeni tahmin; bütün DB’nin API review’i; insan kararıyla düzeltme ve son kontroller; uygulamaya geçiş. Henüz örneklem seçilmedi, ücretli koşu veya publish başlatılmadı.
    - Mevcut tools/deepseek_review.py hedef metin ve çevirileri yükler; native definition/example yüklemez. Eski komut yeni kapsamı tamamlamış sayılmayacak. Yeni prompt sürümü ve kapsam kanıtı gerekir; model/bütçe henüz seçilmedi.
    - Güncel giriş docs/handoff_2026-10-31.md; ayrıntılı plan docs/plan_native_final_review_2026-10-31.md. CLAUDE.md, ana görev, ilerleme ve rapor devirleri bu belgelere yönlendirildi. Eski durum notları tarihsel olarak korundu. Bu adım yalnız dokümantasyon; DB/kod değişmedi, API çağrısı yok.


116. **Uygulanmış V8’den %1 rastgele insan incelemesi tamamlandı** (2026-10-31).
    - Kullanıcı %10 yerine önce %1 seçip doğrudan inceleme ve rapor istedi. Güncel DB’den önceki 5.899 karar ve iki ek temiz inceleme dışlandı: 261.231 adaydan 2.612 çift; hedef×anadil×CEFR orantılı, seed 20261107. Seçim içerik okumadan donduruldu.
    - 2.612/2.612 doğrudan okundu: 2.582 sorunsuz, 21 küçük not, 9 esas düzeltme (%0,34; 7 anlam/kapsam/karşılık, 2 dilbilgisel cevap biçimi). Ağır/tamamen ters-alakasız bulgu 0. Bu örneklem bütün DB’de sıfır hata garantisi değildir.
    - 2.612 kayıtlı boşluk/vurgu ve kaynak fingerprint kontrolü başarılı; bir cevap-ailesi uyarısı küçük notlara dahil. 30 öneri mevcut kontroller/boşluk üretimiyle geçti, 204 test geçti. Bu turda öneriler uygulanmadı; DB hash’i aynı. Ücretli API, alt ajan, %10 genişletme ve publish yok.
    - Kanıt reports/native_full_v8_2026-10-31/random_1pct_2026-10-31/REPORT.md ve summary.json; bulgu docs/findings/native_random_1pct_2026-10-31.md. Yeni sohbet ilk önce bu raporu/güncel devri okur. Bu 2.612 kayıt sonraki insan örnekleminde tekrar sayılmaz. Sonraki iş 30 önerinin değerlendirilip uygulanması, native-aware API reviewer pilot/tahmin hazırlığıdır; yeni koşu başlatılmadı.

117. **Ücretsiz 1.000 anlamlık paket incelemesi tamamlandı; tam tarama kararı kullanıcıda** (2026-11-08).
    - Kullanıcı yalnız bariz anlam hataları için ortak paket/prompt/çıktı/toplayıcı istedi. EN → DE → TR → ES → FR, 200'er anlam; seed20261108, CEFR orantılı kelime kümeleri, kardeş anlamlar bölünmedi. Seçim okuma öncesi donduruldu. 66.783 export anlamı pipeline'larla eşleşti; 7 ilk-harf normalizasyonu ayrı kaydedildi. Her anlam dört native karşılığı/tanımı/örneğiyle doğrudan okundu; yeni rastgele anlam sayısı tam1.000, sonraki tarama yok.
    - Tohumsuz11 hatalı anlam (%1,1),19 alan düzeltmesi; ayrı10 bilinen tohumun10'u tespit edildi,22 alan düzeltildi. Tohumlar biliniyordu, geben promptta örnekti; kör yakalama oranı değildir. Önceki %0,34 tek native çift oranıyla doğrudan kıyaslanmaz. Dört belirsiz alan önerisi son değerlendirmede geri çekildi; küçük üslup/yazım/gender/POS/CEFR önerileri uygulanmadı. Eski %1'deki21 küçük öneri kapsam dışı kaldı.
    - Altı DB ve ID kaydı önceden yedeklendi. Ortak toplayıcı eski değer/alan/güven/bağımlılık kontrolünü kopya DB'de gerçek apply-fixes ile yapar; bir bağımlı alan kalırsa anlam grubu bütünüyle bekletilir. Üç öneri metni ücretsiz kontrolden sonra onarıldı, kontroller gevşetilmedi. Toplam41 alan beş pipeline DB'ye CLI apply-fixes ile uygulandı;33 native_ok satırı zaten doğruydu. Son durumda bekleyen/red/low0. Eskimiş native düzeltmelerinde gerçek eski metnin manual_fixes'e kaybolmadan yazılması için kayıt sorunu giderildi ve regresyon testi eklendi.
    - .env ve ağ erişimini engelleyen yerel çalıştırıcı kullanıldı. openpyxl3.1.5 kuruldu ve requirements'a eklendi; Excel uygulama sonrası manual_fixes'ten üretildi, bütün41 eski değer eşleşti;5 hedef+Özet sayfası görsel kontrol edildi. Prompt sense_packet_review.v1 immutable; Azure yeni sense şemasını prompt adıyla seçer, eski şemalar korunur. Windows parti hash'lerinin satır-sonu farkı belgelenip builder'ın sonraki üretimleri bayt düzeyinde kararlı yapıldı; dondurulmuş seçim/paket değişmedi.
    - Export temiz:66.783 anlam,267.132 güncel native çift, eksik/eskimiş/işaretli0; ID eşlemeleri, ID kaydı hash'i ve18.651 bulmaca/kelime/bonus kayıtları yedekle aynı; yeni ID0, atlanan0, bütünlük/yabancı anahtar hatası0.210 test geçti. Bulgular docs/findings/sense_packet_review_pilot_2026-11-08.md; kanıt ve Excel reports/sense_packet_review_pilot_2026-11-08/.
    - Okuma yaklaşık9 dakika; ölçüm kesin kronometre değil, kullanıcı limit yüzdesi görülmedi/bildirilmedi. 250'de yanlışlıkla sonlandırılan sohbet kullanıcı düzeltmesiyle devam etti;500 bildirimi537'de, diğer eşikler kayıtta. Geçici durak bulguları ve geri çekilenler korunur. Tam Codex okuması yaklaşık10 saat (yalnız okuma; hazırlık/onarım/export ek). Gerçek tam paketlerde ücretsiz estimate-only: Luna $5,0799; pilotun hedef bazlı işaretli-anlam oranı varsayımıyla731 anlamlık Sol senaryosu $1,1678; toplam $6,2477, %15 tekrar payıyla $7,1849. Gerçek Luna işaretleri/model başarısı henüz ölçülmedi. Kayıtlı Azure $122,8736/$200; pilot ücretli çağrı0. Flex korunur; kapasitede beklenir, kullanıcı istemeden tier değişmez ve tamamlanmış partiler yeniden gönderilmez. Tam API için ayrı kullanıcı onayı; publish, uygulama değişikliği, force bulmaca, alt ajan ve push yok.

118. **API anlam paketi incelemesi: API yalnız işaretler, son kararı ve düzeltmeyi Claude verir; tam koşu Sol medium v5 + Luna high v5** (2026-11-08, kullanıcı: "bu modeller excel'e yazacak ve son kararı yine sen vereceksin … öneri kısmına ihtiyacımız bile yok. Sadece problemlileri tespit etmek yeterli … tüm verisetinden 1% - 2% oranında yapman kolay olur").
    - Aynı 1.000 + 10 tohum pilotunda (standart tier) Luna v1–v5, Sol v2/v3/v5 ölçüldü. Luna tek başına 4–6/11; Sol v2/v3 7/11 ama %9–13 işaret (kök/tanımda karşılık geçmesi). Prompt v2 (prosedür + kontrol listesi), v3 (kök yok, anahtar listesi), v4 (yalnız işaret), v5 (dar cevap sızıntısı: birincil karşılığın kelime olarak tekrarı) açıldı; v1 değişmedi.
    - Seçilen hat: Sol medium v5 ∪ Luna high v5 → pilotta rastgele 7/11, tohum 4/10, işaret %2,5. Kaçanlar çoğunlukla ince tanım kapsamı. Tahmini tam koşu flex ~$23–26, ~1.650 işaretli anlam.
    - Planlanan Sol doğrulama aşaması (`sense_packet_verify.v1`, araç ve test hazır) kullanıcı kararıyla kullanılmadı. Pilot maliyeti $4,22; kayıtlı toplam $127,09 / $200. Bulgu: `docs/findings/2026-11-08_api_sense_review_pilot.md`.

119. **Tam API anlam incelemesi uygulandı: 666 anlam, 1.017 alan** (2026-11-09, kullanıcı: "evet başla ama excelde yap değişimlerini. database'e işleme ve github işini benim onayımla yap"; sonra "Tamam düzeltmeleri uygulayarak veritabanını güncelleyebilirsin. Testlerini de yap. Github ile de ilgilen. en sonda publish_to_app de çalıştır").
    - 66.783 anlam karar 118 hattıyla (Sol medium v5 ∪ Luna high v5, flex) tarandı; maliyet $22,11, Azure kayıtlı ≈ $149,2 / $200. 3 Luna partisi content_filter'a takıldı, Sol kapsadı. Ücretsiz Almanca parça taraması 17 parça buldu (hepsi zaten işaretliydi).
    - 1.360 işaretli anlamı Claude okudu (kullanıcı kuralı: API bitince önce dil başına sayı tablosu, onayla başla). EN 140/343, DE 85/203, TR 136/240, ES 135/281, FR 159/293 düzeltildi; toplam 655 (%0,98 tüm DB, işaret isabeti ~%48). Yalnız Sol 211/490, yalnız Luna 230/525, ikisi 197/329: birleşim gerekli. Karar 116 kalanından 11 anlam katıldı.
    - Değişmeyen 705: yanlış alarm, zevk (açıklama karşılık), kapsam dışı (türetilmiş biçim/POS), yapısal kelimeler. Gerekçeler karar tablosunda. Kontroller gevşetilmedi; geçmeyen 3 küçük düzeltme bırakıldı.
    - Önce Excel (karar_tablosu_api_inceleme.xlsx) kullanıcıya verildi; onaydan sonra beş pipeline DB, content.db ve ID kaydı yedeklendi (`build/*_before_api_sense_review_2026-11-08.*`, backup_manifest.json). Ön kontrol 666 hazır / 0 red; apply-fixes 1.017 alan + 932 native_ok, ret 0. Sonra export, doğrulama, testler ve changes.xlsx.
    - Bulgu docs/findings/2026-11-09_api_sense_review_full.md; kanıt reports/api_sense_review_2026-11-08/. Prompt değişmedi; bulmacalar --force ile üretilmedi.

120. **Uygulama kopyasında uygunsuz içerik filtresi ve şema inceltmesi** (2026-11-12, istek: vocbee-app/docs/content_cleanup_request.md; kullanıcı: "kabaca tecavüz, sikiş, amcık, göt, yarrak, fuck gibi kelimeler ve diğer dillerdeki karşılıklarını çıkarsak yeterli. Fazla detaylı temizliğe gerek yok"; "Sınırdakiler kalsın").
    - Ücretsiz kelime listesi + metin taraması (tools/app_content_scan.py) beş dilde yapıldı. Veride argo cinsel kelime ve slur madde başı olarak yok. Kısa liste data/app_blocklist.csv'de: 54 anlam (tecavüz/istismar, açık cinsel, eroin/kokain/ecstasy, kaba sözler), "jerk" için 2 FR karşılık ve 1 FR örnek. Sınırdakiler (intihar, condom, virgin, sexy, sperm, breast, hafif küfür, şiddet geçen örnekler) bilerek bırakıldı.
    - tools/publish_to_app.py listeyi yalnız uygulama kopyasına uygular; dist/content.db ve pipeline DB'leri değişmez. Çıkan anlamın bulmacası bütünüyle çıkar; anlamı kalmayan kelime bonus satırlarıyla birlikte gider; kalan çevirilerin rank'ı sıkıştırılır. ID'ler değişmez. Veriyle uyuşmayan bir satır yayını durdurur. Boşalan çift ya da seviye de yayını durdurur.
    - Sonuç: 54 anlam, 35 kelime, 1 bulmaca (FR B2 5041157), boşalan seviye yok. Kopya sürümü 2.3.1-dev (kaynak 2.3.0-dev).
    - İnceltme v3: examples.highlight_start/end, puzzle_words.level_role, idx_examples_sense ve idx_puzzle_words_sense atıldı; EXPLAIN ile doğrulandı. Boyut 109,6 MB'tan 102,7 MB'a indi (gzip 45,7 MB'tan 43,3 MB'a).
    - Kural (CLAUDE.md): publish_to_app.py bir tablo/sütun/indeks atmadan önce vocbee-app'in onu okumadığı doğrulanır (test/data/content_schema_test.dart). Uygulama yeni bir veri okumaya başlarsa listeler güncellenir. Not: reports/app_content_filter/NOTE_FOR_APP.md.
