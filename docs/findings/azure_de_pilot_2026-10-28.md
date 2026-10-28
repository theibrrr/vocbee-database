# Azure denemesi: GPT-6.1 Sol ve GPT-6 Astra ile DE karşılık incelemesi (2026-10-28)

Kullanıcı: "astra ve 6.1 sol arasındaki farkı görmek için DE'nin o kalan kısmından 200 tane seç … Eğer memnun kalırsak
DE ES FR review'lerini bu azure ile yapacağız."

## Kurulum

- Araç: `tools/review/azure_review.py` (Azure AI Foundry, Responses API, `/openai/v1/responses`).
  - Ayarlar `config.yaml → azure_review`; uç nokta ve anahtar `.env`'de (`gpt_6_1_sol_*`, `gpt_6_astra_*`).
  - Her çağrı (ham yanıt, token, maliyet) `build/azure_review.db`'de. Aynı istek iki kez ödenmez.
  - Çıktı Claude ajanlarıyla aynı biçimde: `WORK/results_<model>_<effort>/batch_NNN.review.json`.
- Örnek: Codex'in DE kapsamından (karar 77) rastgele 200 anlam, tohum 20261028.
  - EN-DE 100 ve TR-DE 100; 8 parti × 25; güncel `dist/content.db`'den.
  - Klasör `review_work_azure_de_pilot/`, git dışında.
- Kurallar `tools/review/RULES_translation_de.md`; tek geçiş, doğrulayıcı yok.
- **Flex çalışmadı:** 16 dakika boyunca her istek `429 no_capacity` döndü. Deneme standart katmanda yapıldı (kullanıcı onayı).

## Sonuç

| Model, düşünme | Öneri | Maliyet (200 anlam, standart) | Düşünme token'ı | Ort. süre / parti |
|---|---|---|---|---|
| Sol medium | 6 | $0,067 | 1.374 | 10 sn |
| Sol high | 5 | $0,101 | 4.764 | 24 sn |
| Astra medium | 5 | $0,327 | 1.271 | 8 sn |
| Astra high | 5 | $0,483 | 4.327 | 17 sn |

- Toplam harcama, ping'ler dahil: ~$0,98.
- Önbellek hiç çalışmadı (cached 0). Sistem mesajı ~1.100 token, sınıra yakın.

**Öneriler ve Claude'un kararı:**

| Anlam | Öneri | Kim | Karar |
|---|---|---|---|
| nomad:wandering_person | alternatif "Wanderer" silinsin | dördü de | doğru (Claude'un kendi okuması kaçırmıştı) |
| korozyon:metal_corrosion | alternatif "Rost" silinsin | dördü de | doğru |
| o:oh_interjection | Oh → oh | dördü de | doğru ama sistemik: DE ünlemleri 46 küçük, 50 büyük harfli; tek kural gerekli |
| a:expression_of_surprise | Ah/Ach → ah/ach | Astra medium, ikisi de high | aynı sistemik konu |
| aşı:vaccine | alternatif "Impfung" silinsin | Sol medium, ikisi de high | savunulabilir (tanım maddeyi söylüyor), ama örnek cümle aşılamayı anlatıyor; sınırda |
| yourself:reflexive_you | dich + [dir] ("sich" silinsin) | yalnız Sol medium | "dir" eksikti, doğru; "sich" resmî *Sie* için geçerli, silinmesi tartışmalı |

**İki modelin de kaçırdıkları** (Claude'un okuması):
- misconception: alternatif "Missverständnis" yanlış anlamda; doğal birincil "Irrglaube".
- shutter: alternatif "Fensterklappe" bir panjur değil.

## Değerlendirme

- **Kalite:** İki model bu örnekte hemen hemen aynı şeyi buldu. Astra, Sol'dan belirgin biçimde iyi değil. High, medium'a göre yeni bir bulgu getirmedi.
  - İsabet yüksek: yanlış öneri yok, birkaç tane sınırda.
  - Yakalama orta: bilinen 2 sorun kaçtı. Kesin konuşmak için örnek küçük: 200 anlamda yaklaşık 7 sorun var.
- **Maliyet:** Astra, Sol'un ~4,8 katı.
- **Kabaca ölçek tahmini:** kalan incelemeler ≈ 106 bin karşılık kontrolü ve 25,7 bin tam anlam incelemesi (ES + FR).
  - Sol high: standart ~$90, flex ~$45.
  - Astra high: standart ~$430, flex ~$215; $200 bütçeyi aşar.
## 2. test: 103 etiketli kayıt (karar 79)

- Kayıtlar: Codex'in düzelttiği 103 anlam, Codex öncesi Almanca değerleriyle (`review_work_azure_de_codex103/`, etiketler
  `labels.json`, karşılaştırma `score_table.tsv`).
  - **Pozitif 64:** eski değer gerçekten sorunluydu (kaldı 49 + düzeltildi 15).
  - **Negatif 39:** eski değer doğruydu (geri alındı).
- Bütün kayıtlar şüpheli. Gerçek partilerde çoğu kayıt temiz olduğundan yanlış alarm oranı orada daha düşük olur.

| Model, düşünme | Yakalanan pozitif /64 | Önerisi Claude'un son değeriyle aynı | Negatifte öneri /39 | Gerçek yanlış alarm* | Maliyet |
|---|---|---|---|---|---|
| Sol medium | 34 | 28 | 10 | 7 | $0,118 |
| Sol high | 32 | 25 | 10 | 5 | $0,251 |
| Astra medium | 32 | 26 | 8 | 5 | $0,526 |
| Astra high | 30 | 24 | 8 | 4 | $1,458 |

\* Birincil karşılığı Claude'un son değerinden farklı olan öneriler. Örneğin mass → `Massen-` önerisi Claude'un değeriyle aynı; sayılmadı.

- **Dördünün de kaçırdıkları (28):**
  - Çoğu sıra değişikliği ya da alternatif temizliği (blonde, blush, drill, pil, nefret…); "kaldı" ama zevk düzeyinde.
  - Gerçek hatalar: kirli:dishonest `unfair`, mark `Fleck`, insane `geisteskrank`, celestial `himmlisch`.
- **Dördünün de yaptığı yanlış alarmlar:** Codex'in hatalarının aynısı.
  - tire `Gedankenstrich` → `Bindestrich`;
  - sürgülü `Schiebe-` → `verschiebbar`;
  - polimer `Polymer-` → `polymer`;
  - service.
  - Sebep: karar 79'daki **birleşik kelime ön eki kuralı `RULES_translation_de.md`'de yok.**
- **Toplam harcama** (iki test, ping'ler dahil): $3,33.

## Kural eklemeleri ve yeniden ölçüm (Sol medium, aynı 103 kayıt)

`RULES_translation_de.md`'ye üç kural eklendi:
- birleşik kelime ön eki (karar 79);
- yalnızca sıfat önünde kullanılan sıfatlar `-e` ile (letzte, innere, hintere);
- ünlemler küçük harfle (isim olanlar hariç).

| Kurallar | Yakalanan /64 | Claude'un değeriyle aynı | Negatifte öneri /39 | Gerçek yanlış alarm | Maliyet |
|---|---|---|---|---|---|
| eski | 34 | 28 | 10 | 7 | $0,118 |
| + ön ek | 34 | 26 | 11 | 7 (ön ek hataları gitti, letzt/inner/hinter geldi) | $0,088 |
| + `-e` sıfatlar | **35** | **28** | **6** | **3** | $0,089 |

- **Kalan 3 yanlış alarm:**
  - tire → `Bindestrich` (gloss uzun çizgi diyor);
  - service → `Dienst`;
  - umursamak → `beachten`.
- **Yanlış alarm sayılmayanlar:**
  - mass → `Massen-`: Claude'un değeriyle aynı.
  - principal ve transitional: yalnızca bir alternatif silinmiş.
- Her yapılandırma tek kez çalıştı; çalıştırmalar arasında birkaç kayıtlık oynama olabilir.
- Toplam harcama: $3,51.

## Genel talimat (v2) ve önbellek

Kullanıcı: "taşıma suyla değirmen dönmez. Generalize olmalı!"

**Talimat v2** (`azure_review.py → INSTRUCTIONS_V2`, dilden bağımsız) modele şunları anlatıyor:
- Wabeely ne, karşılık nerede gösteriliyor.
- Kayıtlar iki modelin uyuşmasıyla üretildi; çoğu doğru.
- Yanlış bir düzeltme, kaçan bir hata kadar zararlı.
- Ölçüt standart iki dilli sözlük ve onun madde başı gelenekleri.
- Anlam gloss, tanım ve örnekle sabit.
- Değişiklik ancak ikinci bir uzmanın açıkça katılacağı türdense yapılır.

| Sol medium | Yakalanan /64 | Claude'un değeriyle aynı | Negatifte öneri /39 | Gerçek yanlış alarm | Maliyet |
|---|---|---|---|---|---|
| v1 + 3 yama kuralı | 35 | 28 | 6 | 3 | $0,089 |
| **v2 + eski kurallar (yamasız)** | 27 | 21 | 3 | **2** (service, tire) | $0,073 |
| v2 + yama kuralları | 25 | 18 | 4 | 3 | $0,077 |

- **v2 yamasız çalışıyor:** ön ek ve `-e` hataları kendiliğinden yok oldu.
- **Bedeli daha az yakalama (35 → 27).** Kaybedilenlerin çoğu sıra ya da alternatif temizliği (civic, kafes, disk). Bazıları gerçek: bleed `ausbluten`, edat `Präposition` (Türkçede son ek, `Postposition`), böcek alternatifi `Käfer`.
- **Önbellek:** `prompt_cache_key` (sistem mesajının özeti) eklendi, ilk parti tek başına gönderiliyor. Sonraki çağrılarda sistem mesajının tamamı (1.178–1.455 token) önbellekten okundu; önceden 0'dı.
- Toplam harcama: ~$3,66.

## İki geçiş: yakalayıcı (v1) + şüpheci doğrulama (v2)

`azure_review.py --verify <results klasörü>`: yalnızca önerileri v2 bakışıyla değerlendirir. Çıktı
`batch_NNN.verify.json` (`merge_agent_results.py` biçimi). Hepsi Sol medium.

| Yapılandırma | Yakalanan /64 | Claude'un değeriyle aynı | Negatifte öneri /39 | Gerçek yanlış alarm |
|---|---|---|---|---|
| v1, eski kurallar | 34 | 28 | 10 | 7 |
| **v1, eski kurallar + doğrulama** | **29** | **23** | 4 | **2** (service, tire) |
| v1, yama kuralları + doğrulama | 29 | 23 | 4 | 2 |
| v2 tek geçiş, eski kurallar | 27 | 21 | 3 | 2 |

- Doğrulamadan sonra yama kurallarının etkisi kalmıyor: iki zincir aynı sonucu veriyor. Genelleme sağlandı.
- Doğrulamanın reddettiği gerçek sorunlar: civic, only, primary (sıra ya da biçim, zevk düzeyi), dul ve edat `Postposition` (gerçek hata).
- İki geçiş, v2 tek geçişten yalnızca biraz iyi: +2 yakalama, aynı yanlış alarm.
  - Bu testte bütün kayıtlar şüpheli olduğundan doğrulama pahalı göründü: inceleme $0,118, doğrulama $0,077.
  - Gerçek partilerde öneri %2–5 olacağı için doğrulama inceleme maliyetinin ~%10–20'si olur.
- Kalan iki yanlış alarm (tire, service) anlam okuma hatası; hiçbir yapılandırma çözmedi. Uygulamadan önce bir son kontrol (Claude, yalnızca önerilere) yine faydalı.
- Toplam harcama: $3,82.

## Anlam odaklı talimat (v3) ve anlam ölçütü

Kullanıcı: "book kelimesine araba demek büyük sorun! Benim asıl metriğim o."

**v3** (`INSTRUCTIONS_V3`): v2'nin bağlamını korur, sıralamayı değiştirir.
1. Önce anlamı kendin sabitle.
2. **Anlam:** yanlış anlam, yakın ama farklı kavram, fazla geniş ya da dar, yanlış sözcük türü, kaba ya da eski kelime; anlamı başka olan alternatif silinir.
3. **Biçim** ikincil.
4. Sıra, büyük harf ve zevk hiç raporlanmaz.

Örnekler test setlerinde olmayan kelimelerden (lawyer/judge, ladder/staircase, pencil/pen…). İlk taslakta test setinden alınmıştı; ölçümden önce değiştirildi.

**Anlam etiketleri:** 64 gerçek sorundan 25'i anlam hatası, sonuçlara bakmadan belirlendi.
- Birincil karşılık yanlış anlamda (13): bleed, yargılamak, pratisyen, traffic, clerical, yabancı, kirli, mark, celestial, edat, doorkeeper, drill, escalate.
- Anlamı yanlış alternatif (12): böcek Käfer, enfeksiyon Entzündung, köle Leibeigener, uğur Glücksbringer, ırk Zucht, wonder sich wundern, theology Religionswissenschaft, kimlik Persönlichkeit, paragöz geizig, tepsi Backform, servis yapmak servieren, disk Diskus.

Bütün satırlarda eski kurallar kullanıldı, yama kuralları yok.

| Yapılandırma | Birincil /13 | Alternatif /12 | Anlam /25 | Gerçek yanlış alarm /39 | Maliyet |
|---|---|---|---|---|---|
| Sol medium v1, tek geçiş | 7 | 7 | 14 | 8 | $0,118 |
| Sol medium v1 + v2 doğrulama | 6 | 7 | 13 | 2 | +$0,077 |
| Sol medium v2, tek geçiş | 5 | 6 | 11 | 2 | $0,073 |
| Sol medium v3, tek geçiş | 5 | **10** | **15** | 4 | $0,101 |
| **Sol medium v3 + v3 doğrulama** | 5 | 9 | 14 | **1** | +$0,066 |
| Sol medium v1 + v3 doğrulama | 5 | 7 | 12 | 2 | +$0,082 |
| Sol high v3, tek geçiş | 6 | 9 | 15 | 2 | $0,262 |
| Astra medium v3, tek geçiş | 5 | 7 | 12 | 3 | $0,510 |

- **v3 alternatiflerde açıkça daha iyi** (6–7 → 9–10 / 12).
- **Birincil anlam hatalarında tavan ~5–7 / 13**, model ve düşünme düzeyinden bağımsız. Hiçbir yapılandırmanın yakalayamadıkları: bleed `ausbluten`, kirli `unfair`, mark `Fleck`, celestial `himmlisch`, edat `Präposition`, doorkeeper `Türsteher`, drill `Bohrer`, escalate `weiterleiten`.
  - Bunlar ince kaymalar; üretici modeller de aynı hatayı yapmıştı.
  - Bu tür hatalar için Claude denetimi gerekli.
- **Temiz veride (pilot 200) v3** yalnızca 4 öneri yaptı, hepsi anlam: nomad, korozyon, yourself, aşı. Büyük harf önerileri (oh/ah) artık yok.
- Astra yine üstün değil.
- **Toplam harcama** (bütün testler): $4,91, hatalı çağrı 0.

## Değerlendirme (iki test birlikte)

- Sol ile Astra arasında anlamlı kalite farkı yok. Astra biraz daha az yanlış alarm veriyor (4–5'e karşı 5–7), ama 4,5–6 kat pahalı.
- High, medium'dan iyi değil; Sol medium en çok yakalayan ve en ucuz.
- İsabet ~%80. Önerilerin hepsi uygulanmadan önce doğrulanmalı (Claude ya da ikinci bir Sol geçişi; yalnızca öneriler, parti değil).
- **Öneri:** Sol medium, flex açıksa flex. Önce:
  1. `RULES_translation_de.md`'ye birleşik ön ek kuralını (karar 79) ve ünlem yazımı kuralını ekle; aynı 103 kayıtla tekrar ölç (~$0,12).
  2. Önbelleğin neden çalışmadığına bak.

## DE tam çalıştırması (karar 83)

| | EN-DE | TR-DE | Toplam |
|---|---|---|---|
| Kayıt / parti | 8.945 / 364 | 8.932 / 361 | 17.877 / 725 |
| Sol önerisi | 259 | 214 | 473 (%2,6) |
| Sol doğrulaması kabul | 214 | 181 | 395 |
| Claude veto / düzeltme | 30 / 5 | 36 / 0 | 66 / 5 |
| Uygulanan | 184 | 144 (+1 zaten aynı) | 328 |

- Maliyet $3,94 (flex). Tahmin $2,8'di: flex'teki tekrarlar ücretsiz, fark doğrulama çağrılarından.
- Flex: ~450 kez 429 (`no_capacity` ve dakikalık token sınırı). Bekleyip tekrar denemek yetti; birkaç parti 15 dk zaman aşımına kadar bekledi.
- Sol'un doğrulayıcısı, örnek cümleye uyan bir karşılığı "genel anlam" adına silen önerileri sık kabul etti (decken, Hustensaft, Akku, Facharzt, Fahrplan). ES/FR'de Claude'un son kontrolü bu yüzden şart.
- %5 rastgele denetim (894 kayıt, Sol'un işaretlemedikleri): kaba anlam hatası 0, küçük kayma 3.
