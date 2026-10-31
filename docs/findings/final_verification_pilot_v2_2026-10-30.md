# Son doğrulama pilotu v2 — 2026-10-30

**Sonradan düzeltme (v3 koşusu sırasında):** Aşağıdaki 5/7 tarihsel ilk insan kıyasına göredir. Kaçırılmış sayılan iki maddenin ikisi de eşit derecede kesin değildir: `capullo` örneğinde koza ören kelebek türleri bulunduğu için kesin olgu hatası iddiası geri çekildi ([Naturalis](https://butterflies-europe.linnaeus.naturalis.nl/linnaeus_ng/app/views/species/taxon.php?id=114553)); `stark` için kaynak sahnenin çeviri sadakatiyle bağımsız ana dil örneğinin geçerliliği ayrılmalıdır. Bu nedenle yalnız 5/7 sayısına dayanarak v2'nin anlam hatalarını daha az yakaladığı sonucu kurulamaz. Geri kalan 5 daha açık madde v2'de bulundu. Bu küçücük set yine de başarı garantisi değildir. İlk rapor ve ham kıyas değiştirilmeden korunmuştur.

Kullanıcının “netleştir ve yeni pilotu çalıştır” onayıyla Sol medium, Azure flex, aynı özgün 500 kayıt üzerinde ikinci kör API pilotu tamamlandı. Önceki insan bulguları API girdisine eklenmedi. Bununla birlikte prompt v1 sonuçları incelendikten sonra geliştirildiğinden bu örneklem bağımsız bir doğrulama seti değildir.

| Ölçüt | V1 | V2 |
|---|---:|---:|
| Kapsanan anlam | 500 | 500 |
| Ana dil durum kaydı | 2.000 | 2.000 |
| Alan bazında öneri | 200 | 73 |
| Önceden bilinen açık hata | 7/7 | 5/7 |
| Önceden bilinen küçük iyileştirme | 6/6 | 6/6 |
| Yerel kullanım kaydına göre maliyet | $0,7740 | $0,6701 |

25 partinin tamamında anahtar sırası, tekillik, atanmış kayıt kapsamı ve dört ana dil kapsamı yeniden doğrulandı. Ana dil metinlerinin 406 çifti eksik: `unavailable`; bunlar doğru içerik sayılmıyor. Model kalan çiftlerin 1.534'üne `ok`, 60'ına `issue` verdi; bu işaretler insan doğruluğu garantisi değildir.

V1'de insan tarafından reddedilen 51 alan uyarısının hiçbiri v2'de tekrarlanmadı. Ancak v1'de yararlı/esaslı sınıflanan 65 alan uyarısının da yalnızca 43'ü tekrarlandı. Dolayısıyla öneri sayısındaki azalma yalnızca yanlış alarmların temizlenmesi değildir.

V2'nin 73 notu özgün içerikle tek tek karşılaştırıldı: 50 esaslı sorun adayı, 17 küçük iyileştirme veya önem derecesi tartışmalı not, 4 ret, 2 kaynak anlamı çözülmeden uygulanmaması gereken not. Bu sınıflama tek insan incelemesidir; önerilen yeni metinler ayrıca uygulama kontrollerinden geçirilmedi ve otomatik uygulanmadı. `deepen` için v1 sınıflaması yeniden değerlendirildi: `tiefer` gizlenirken sıradan `wird` yardımcı öğesinin görünmesi tek başına kusur değildir.

Kaçan bilinen iki açık hata:

- `en:stark:severe_clear / example_tr`: sayısal veriler anlamındaki “figures”, Türkçede “Figürler” olmuş.
- `es:capullo:cocoon / example_en`: ipek kozadan çıkan hayvan için butterfly kullanımı; önceki incelemede moth olarak düzeltilmesi gerekmişti.

Kalan yanlış alarmlardan ikisi doğrudan metin dilimlenerek doğrulandı: `Rezept / example_fr` içindeki 18–25 aralığı tam `recette`, `Datei / example_fr` içindeki 19–26 aralığı tam `fichier`. Modelin bir karakter kayma iddiaları yanlış. Diğer iki ret, `calm` yanında `down` ve `tiefer` yanında `wird` görünmesinin zorunlu bir onarım gerektirdiği iddialarıdır.

Sonuç: v2, inceleme notlarını azaltmak için yararlı; tek başına son doğruluk kapısı olarak yeterli değil. Full koşu başlatılmadı. Aynı kapsamın 66.563 anlama basit doğrusal maliyet tahmini yaklaşık $89,21; içerik dağılımı, önbellek ve çıktı uzunluğu nedeniyle gerçek tutar değişebilir. Bu canlı Azure bakiyesi değildir. V4 ana dil üretimi kapsam dışında kalıyor.

Makine raporları: `reports/final_verification_pilot_2026-10-30/v2_summary.json`, `v2_assessments.jsonl`, `v2_known_findings_comparison.json`. Hazırlık turunun bağımsız kalan işleri `reports/readiness_round_2026-10-30/progress.json` içinde kayıtlıdır.
