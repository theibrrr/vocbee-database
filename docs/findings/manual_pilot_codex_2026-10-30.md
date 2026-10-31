# Codex ile doğrudan inceleme pilotu — 2026-10-30

**Sonradan düzeltme (aynı gün, v3 API koşusu sırasında):** Aşağıdaki 7 açık hata sınıflaması tarihsel ilk değerlendirmedir. `capullo / example_en` için “butterfly–cocoon kesin hatadır” yargısı geri çekildi: [Naturalis, Parnassius apollo](https://butterflies-europe.linnaeus.naturalis.nl/linnaeus_ng/app/views/species/taxon.php?id=114553) koza örüldüğünü belgeliyor; cümle bütün kelebeklere dair evrensel bir iddia içermiyor. `stark / example_tr` için “Figürler” sayısal kaynak sahnesinin zayıf çevirisidir; ancak bağımsız ana dil sahnelerine izin veren kuralla mutlak bir anlam hatası sayılması tartışmalıdır. Özgün kayıtlar değiştirilmedi. İki maddeyi zorunlu hata yakalama kriteri saymak yerine 5 daha açık madde ve bu iki ayrı değerlendirme yan yana raporlanmalıdır. Ayrıntı: `reports/final_verification_pilot_2026-10-30/benchmark_corrections_2026-10-30.json`.

## Kapsam ve yöntem

Mevcut sohbet modeli: GPT-6.1 Sol medium. Kullanıcı pilotu açıkça istedi. Harici üretim/inceleme API'si ve alt ajan kullanılmadı. Üretim DB'leri salt okunur açıldı; düzeltme uygulanmadı.

Başlangıç kullanım göstergesi kullanıcı tarafından bildirildi: 5 saatlik %76 kalan, yenilenmeye 4 saat 43 dakika; haftalık %97 kalan. Bitiş göstergesi henüz alınmadı. Hazırlık ve model araştırması başlangıç ölçümünden önceydi.

Örneklem: seed 20261030; EN/TR/DE/ES/FR hedeflerinin her birinden 100 anlam; her dilde A1/A2/B1/B2/C1 seviyelerinden 20'şer. Kaynak: 2026-10-30T18:48:54Z tarihli 2.3.0-dev export. Seçilen 500 anlamın tamamının hedef tanımı, örneği, tüm çeviri alternatifleri ve export'ta bulunan ana dil tanım/örnekleri doğrudan okundu. Sibling anlamların hepsi ayrıca okunmadı; Öffentlichkeit için pipeline'daki iki anlamın gloss'u kontrol edildi.

Öncelikler: anlam doğruluğu, bulmaca tutarlılığı, doğal ve mantıklı tanım/örnek. Anlamı etkilemeyen Türkçe şapka veya yazım tercihi bulgu sayılmadı. Sözcük türleri arasında bağlama uygun karşılıklar sırf türleri farklı diye reddedilmedi.

## Sonuçlar

| Ölçüt | Sayı |
|---|---:|
| Doğrudan okunan anlam | 500 |
| Okunan çeviri satırı, alternatifler dahil | 3.315 |
| Ana dil tanım/örneği bulunan ve okunan çift | 1.594 |
| Ana dil tanım/örneği export'ta bulunmayan çift | 406 |
| En az bir açık anlam/gerçeklik/öğretim sorunu bulunan anlam | 7 |
| Yalnız küçük dil/doğallık iyileştirmesi bulunan anlam | 5 |
| Doğrulama gereken anlam | 2 |
| Sorun saptanmayan anlam | 486 |

Toplam 15 bulgu: 7 hata, 6 küçük iyileştirme, 2 doğrulama ihtiyacı. Bir hata bulunan anlamda ayrıca bir küçük iyileştirme olduğundan satır sayıları anlam sayılarından farklıdır. Bunlar tek inceleyicinin bulgularıdır; kaçırılmış hata olmadığı veya diğer 486 anlamın kusursuz olduğu sonucu çıkarılamaz. Eşit dil/seviye örneklemi nüfusa göre ağırlıklandırılmadı; 7/500 doğrudan tüm veritabanının hata oranı olarak kullanılmamalı. Eksik 406 ana dil çifti doğru kabul edilmedi, bu metinlerin kalitesi ölçülemedi.

### Açık sorunlar

| Hedef / kelime | Alan | Sorun |
|---|---|---|
| EN champion, 2550 | TR örnek | Karşılık savunucu; cümlede savundu fiili var. Boşluk karşılığın ad biçimini öğretmiyor. |
| EN stark, 13680 | TR örnek | Sayısal veriler bağlamındaki figures, figürler diye çevrilmiş; DE metni de Zahlen kullanıyor. |
| TR tütsülemek, 24380 | ES tanım | Duman yerine odun ateşine maruz bırakmayı anlatıyor. DE tanımı da dumanı belirtmediği için yetersiz; bu ayrı küçük iyileştirme. |
| DE hin, 35081 | EN örnek | There sözcüğü bekleme yerini bildiriyor; hin için gereken yönelme anlamını örneklemiyor. |
| ES comunista, 66623 | Hedef tanım | Yalnız devletin ekonomiyi kontrol ettiği radikal sol görüş diye açıklanmış; kolektif mülkiyet gibi ayırt edici içerik eksik. |
| ES veterinario, 51415 | DE tanım | Veterineri yalnız dört ayaklı hayvanları tedavi eden kişi diye sınırlandırıyor. |
| ES capullo, 40582 | EN örnek | Butterfly ile silk cocoon eşleşmesi hatalı; moth ile doğal ve doğru bir örnek yazılabilir. Diğer dillerde genel kelebek/güve adlandırmaları aynı şekilde hatalı sayılmadı. |

İkincil iyileştirmeler: grow→FR örneğinin doğallığı; tütsülemek→DE tanımındaki belirsizlik; anagrama→FR örneğinde un yerine une; FR nettoyant örneğinde la essuyer; grimper→TR tanımında değerlerin ... artmak; délicat→DE tanımındaki eksik cümle kuruluşu. Bu küçük sorunlar ana anlam hatalarıyla aynı ağırlıkta sayılmadı.

Doğrulama gerekenler: DE Öffentlichkeit / public_visibility anlamının hedef örneği ve dört dildeki karşılıklarının birbiriyle uyumu; TR araştırmak kelimesinin kayıp çanta için odayı arama örneğindeki kullanımının öğrenici sözlüğüne uygunluğu. Bunlar otomatik silme/düzeltme önerisi değildir.

Kaynaklar: [El Colegio de México, comunismo](https://dem.colmex.mx/ver/comunismo), [Académie française, anagramme](https://www.dictionnaire-academie.fr/article/A9A1629), [Florida Museum, cocoon ve chrysalis](https://www.floridamuseum.ufl.edu/exhibits/blog/butterfly-moment-cocoon-vs-chrysalis/), [Duden, Öffentlichkeit](https://www.duden.de/rechtschreibung/Oeffentlichkeit). Öneri metinleri inceleyici tarafından yazıldı; henüz apply-fixes kontrollerinden geçirilmedi.

## Bulmacalar

Örneklemdeki anlamlarla bağlantılı 774 yayımlanmış bulmaca, mevcut check_puzzle sözleşmesiyle kontrol edildi. Çark harflerinden cevap üretme, ızgara sınırları, kesişmeler, istenmeyen harf dizileri, bağlantılılık, boyutlar ve kayıtlı seviye rolleri için sözleşme hatası bulunmadı. Bonus kelimelerin çarktan üretilebilirliği ve ızgara cevabıyla çakışmaması da kontrol edildi. Her dilden iki bulmacanın metin ızgarası ayrıca gözle incelendi; uygulamada etkileşimli oynanış testi yapılmadı.

Mevcut anlam bilgisiyle karşılaştırıldığında **19 bulmacada** sorun bulundu: oyun dışı olmuş anlamların hâlâ ızgarada olması veya CEFR değişiminden sonra kayıtlı seviye rolünün eskimesi. İki bulmacada birden çok sorun var. Liste: reports/manual_pilot_2026-10-30/puzzle_checks.json.

Önemli kod bulgusu: wabeely/puzzle/generate.py içindeki apply_puzzles, aktif anlamın varlığını ve play_form eşleşmesini kontrol ediyor; güncel game_eligible veya CEFR rolünü kontrol etmiyor. Bu nedenle bu 19 kayıt, devir belgesindeki 317 atlanan bulmacadan farklıdır. Onarım kapsamına yalnız atlananları değil, bu tür mevcut tutarsızlıkları da almak gerekir. Kalıcı kimlikler korunmalı.

Örneklemde mevcut tüm örneklerin highlights aralıkları vardı ve metin sınırları içindeydi. Bu kontrol, aralıkların semantik olarak her zaman doğru olduğunu kanıtlamaz; champion bulgusu bunun örneğidir. Tüm bulmacaların anlam/ipuçları, bonus havuzunun eksiksizliği ve bütün seviyenin tekrar dengesi bu pilotta tek tek incelenmedi.

## Kalıcı kayıt ve kullanım tahmini

reports/manual_pilot_2026-10-30/: sample.jsonl (sabit kaynak), manifest.json (seed, kaynak ve SHA-256), verdicts.jsonl (500 kayıt), findings.jsonl (eski metin, gerekçe, öneri), puzzle_checks.json, summary.json, progress.json.

Bitiş göstergesi alındıktan sonra yaklaşık tüketim = 76 − bitişte kalan yüzde. Aynı kapsamdaki tam export için basit ölçek katsayısı 66.563 / 500 = 133,126. Örneğin pilot %p tüketirse toplam yaklaşık 1,33126 × p adet tam 5 saatlik hak eder. Bu bir saat/süre hesabı değildir. Sonradan yazılacak ana dil metinleri, düzeltmeleri uygulama ve yeniden doğrulama, daha çok kardeş anlam okuma ve bağımsız tüm bulmaca incelemesi dahil değildir. Tam sayılı yüzde göstergesinin yuvarlaması, reset veya aynı hesapta eşzamanlı başka işler tahmini bozabilir. Tek pilot modelin duyarlılığını ölçmez; yalnız bu çalışma biçiminin tüketimini yaklaşık ölçer.


### Bitiş ölçümü

Kullanıcı bitişte 5 saatlik %66 ve haftalık %95 kaldığını bildirdi. Başlangıca göre tüketim sırasıyla 10 ve 2 yüzde puanı. 66.563 anlama doğrusal ölçekleme yaklaşık **13,31 tam 5 saatlik hak** ve **2,66 tam haftalık hak** verir. Bu tahmin çalışma süresi değildir; bitişe kadar gerekli ek hak miktarıyla toplamı karıştırmamak gerekir. Eksik ana dil metinleri tamamlandıktan sonraki daha geniş inceleme, düzeltme uygulama/yeniden kontrol ve tüm bulmacaların tek tek incelenmesi bu sayıya dahil değildir. Gösterge yuvarlaması ve eşzamanlı hesap kullanımı nedeniyle kesin kota taahhüdü değildir.
