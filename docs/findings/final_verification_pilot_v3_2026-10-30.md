# Son doğrulama pilotu v3 — 2026-10-30

Kullanıcı v3 prompt hazırlanmasını ve aynı pilotun yeniden çalıştırılmasını istedi. `final_verification.v3` yeni dosya olarak oluşturuldu; önceki sürümler değiştirilmedi. Config v3'e geçirildi. Anlam ve olgu tespiti, güvenli bir düzeltme yazabilmekten ayrıldı; editoryal istisnalar anlam denetiminin sonrasına alındı. Belirsiz sorunun boş yeni değerle insan incelemesine bırakılması açıkça istendi. Pilot örnekleri ve önceki bulgular modele verilmedi.

Aynı özgün 500 kayıt, aynı 25 × 20 parti, Sol medium, flex, dört çalışan ve aynı çıktı şeması kullanıldı. Girdi dosyalarının hash'leri koşu öncesi ve sonrası eşleşti. Bu turda gizlenmiş cümle gösterimi veya parti boyutu değiştirilmedi. 192 test geçti; 25 yanıtın şema, anahtar sırası/tekillik ve dört ana dil kapsamı ayrıca doğrulandı.

| Ölçüt | Sonuç |
|---|---:|
| İncelenen anlam | 500 |
| Ana dil durum kaydı | 2.000 |
| Eksik ana dil çifti (`unavailable`) | 406 |
| Not bulunan anlam | 63 |
| Alan bazında not | 85 |
| Yerel kullanım kaydına göre maliyet | $0,7267 |
| Eski 7 maddelik listeyle eşleşme | 6/7 |
| Yeniden değerlendirilen 5 daha açık maddeyle eşleşme | 5/5 |
| Önceki 6 küçük iyileştirmeyle eşleşme | 6/6 |

## İnsan kıyasındaki düzeltme

Eski 7 maddenin ikisi koşu sırasında yeniden değerlendirildi; eski kıyas ve ham kayıtlar korunuyor. Bu düzeltmeler modele gönderilmedi.

- `capullo / example_en`: “butterfly came out of its cocoon” mutlaka yanlış değildir. [Naturalis, Parnassius apollo](https://butterflies-europe.linnaeus.naturalis.nl/linnaeus_ng/app/views/species/taxon.php?id=114553) ve [Montana Natural Heritage Program, Parnassius clodius](https://fieldguide.mt.gov/speciesDetail.aspx?elcode=IILEP90020) koza ören kelebekleri belgeliyor. Kesin hata iddiası geri çekildi. V3 de değişiklik önermedi; bu bir zorunlu hatayı kaçırma sayılmamalı.
- `stark / example_tr`: V3 “Figürler” yerine “Rakamlar” önerdi. Kaynak ve diğer dillerdeki sayısal sahneye sadakat açısından yararlı. Ancak ana dil örnekleri bağımsız sahneler olabildiği için bunu koşulsuz bir hedef-anlam hatası diye puanlamak doğru değil.

Dolayısıyla v2'nin eski 5/7 sayısına bakarak anlam yakalama gücünün kesin düştüğünü söylemek de fazla güçlüydü. V2 ve v3, kalan 5 daha açık maddenin tamamını buldu. Beş madde güvenilirlik sertifikası değildir; bağımsız yeni örneklem hâlâ gerekli.

## Notların değerlendirilmesi

85 alan notu özgün metinlerle karşılaştırıldı: 46 esaslı sorun adayı, 22 küçük iyileştirme veya önem derecesi daha düşük not, 16 ret, 1 insan doğrulaması gerektiren kaynak-anlam notu. Bu tek inceleyicinin sınıflamasıdır; yüzde doğruluk iddiası değildir. Önerilen yeni değerler uygulama kontrollerinden geçirilip otomatik uygulanmadı. Özellikle kök/cevap sızıntısı notları doğrudan anlam hatası sayılmamalı.

16 ret, üç ayrı gerekçe grubundan geliyor:

- **Geviş: 13 alan, tek yanlış varsayım.** Model sözcüğün yalnızca geri getirilen yiyeceği anlattığını ileri sürerek tanımı, dört çeviriyi ve ana dil metinlerini değiştirdi. [TDK kaydı](https://sozluk.gov.tr/gts?ara=gevi%C5%9F), doğrudan ücretsiz sözlük sorgusuyla kontrol edildi: tanım yeniden çiğneme eylemidir. Bu toplu değişiklik reddedildi.
- **İki yanlış aralık iddiası:** `thrive / example_tr` için gerçek dilim tam `serpilir`; `strukturieren / example_tr` için tam `yapılandırmalıyım`. Modelin bir karakter kayma iddiaları yanlış.
- **Bir geçerli varyant:** `echo / example_de` içindeki `widerhallte` için zorunlu değişiklik önerildi. [Duden](https://www.duden.de/rechtschreibung/widerhallen) bu daha az kullanılan ana cümle biçimini açıkça kabul ediyor.

`Öffentlichkeit` için zorunlu çeviri değişikliği yerine boş yeni değerli bir `meaning_review` notu bırakılması olumlu: hedef anlamla kardeş anlamın ayrımı insan tarafından çözülmeli.

## Kullanıcının koşu sırasındaki açıklaması

Kullanıcı “kelimeyi direkt vermesin ama geviş'e yeniden çiğneme desin demesin çok sorun değil” diye açıklık getirdi. Kabul edilebilir bir öğrenici açıklaması, teknik sözlük ayrımı için yeniden yazılmamalı; anlamı gerçekten bozan sorunlar ve cevabı açık eden ipuçları öncelikli. Bu açıklama insan değerlendirmesine kaydedildi; çalışan API'nin prompt'u ortasında değiştirilmedi. Gelecek bağımsız pilotta bu tolerans açık biçimde korunmalı.

Bu 500 kayıt prompt geliştirmede kullanıldığı için bağımsız test değildir. Yeni 500'lü koşu ve full inceleme başlatılmadı. V4 ana dil üretimi kapsam dışında. Aynı kapsamın 66.563 anlama basit doğrusal maliyet tahmini yaklaşık $96,74; gerçek tutar içerik/önbellek/çıktı dağılımına bağlıdır ve canlı bakiye değildir.

Makine kayıtları `reports/final_verification_pilot_2026-10-30/v3_manifest.json`, `v3_summary.json`, `v3_assessments.jsonl`, `v3_known_findings_comparison.json`, `benchmark_corrections_2026-10-30.json` dosyalarında. Prompt tasarımında [OpenAI Docs prompt engineering rehberi](https://developers.openai.com/api/docs/guides/prompt-engineering) de kontrol edildi.
