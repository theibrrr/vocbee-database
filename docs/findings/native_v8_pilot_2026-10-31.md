# V8 native tanım/örnek flex pilotu — 31 Ekim 2026

V8 pilotu tamamlandı. 500 anlamın dört anadil karşılığı için 2.000 tanım/örnek çifti üretildi. İçerik incelemesinde 1.973 sorunsuz, 22 küçük iyileştirme notu, 5 açık düzeltme gerektiren çıktı bulundu. Bu, incelenen örneklemde %0,25 açık içerik sorunudur; veritabanının tamamının hata oranı veya doğruluk garantisi değildir. Ayrıca bir doğru Fransızca örnekte boşluk üretilemedi.

## Koşu ve inceleme

- Azure Luna, medium, flex; 50 ilk parti ve 9 tekrar çağrısı, toplam 59 başarılı çağrı. 188 çift yeniden üretildi.
- Kayıtlı maliyet **$0,06532211**. Tam üretim ve veritabanına aktarım yapılmadı.
- V6 holdout ve V7 ile aynı dondurulmuş 500 anlam/2.000 çift kullanıldı. Bu artık geliştirmede kullanılan örneklemdir; bağımsız yeni test değildir. Önceki insan hata notları modele verilmedi.
- Değişen 1.972 çift doğrudan okundu. V7 ile tanım/örnek/form_used alanları birebir aynı 28 çiftte önceki insan değerlendirmesi kullanıldı.
- İçerik değerlendirmesi sırasında model işaretleri ve otomatik sonuçlar gizlendi. Kör kararlar hash ile saklandı; ardından işaretler açıldı.
- Kaynak DB, prompt, girdi ve parti bütünlüğü doğrulandı. Hazırlıktaki 203 test geçmişti. Son rapor aşamasında ürün davranışı değiştirilmedi.

## Beş açık içerik sorunu

| Kayıt / anadil | Ham çıktıdaki sorun | Gerekli düzeltme |
|---|---|---|
| outgrow / TR | `Çocuk büyüyerek eski montuna sığmadı.` Kaynak karşılık da doğal olmayan `büyüyerek sığmamak` kuruluşunu dayatıyor. | Karşılık ve örneği birlikte değerlendirmek: `Çocuk büyüdüğü için artık eski montuna sığmıyor.` |
| turtle / DE | `langsam bewegendes Tier ...` içinde hareket eden hayvan için gerekli dönüşlülük eksik. | `sich langsam bewegendes Tier ...` veya `langsames Tier ...` |
| reescribir / DE | Tanım `..., umschreiben` diye biterek cevabı doğrudan veriyor. | Sondaki cevabı kaldırmak. Otomatik kontrol yakaladı. |
| soy / ES | `familia y generaciones anteriores de las que alguien stammt` içinde Almanca `stammt` var. | `... de las que alguien procede` |
| tasarruf etmek / DE | `Geld oder Ressourcen durch weniger Verschwendung verbrauchen` daha az kaynak kullanma koşulunu söylemiyor. | `weniger Geld oder Ressourcen verbrauchen, indem man Verschwendung vermeidet` |

Bu öneriler ham API kayıtlarına veya veritabanına uygulanmadı. Özellikle outgrow yalnız örneği değiştirerek kaynak karşılık sorunu çözülmüş sayılmamalı.

## Boşluk ve otomatik denetim

2.000 örnekten 1.999'unda boşluk üretildi. `zurückgehen/date_back → FR` örneği `Cette tradition remonte au XVIIIe siècle.` doğru; ancak `form_used: remonte à` gerçek `remonte au` biçimiyle eşleşmediğinden boşluk oluşmadı. Bu ek işlevsel sorun otomatik kontrolde tutuldu. İçerikteki beş sorunla birlikte **altı ayrı esas içerik/boşluk sorunu** var.

15 otomatik red bulundu. Bunlar 15 anlam hatası değildir: çekim/bileşik sözcük eşleştiricisinin yanlış retleri, iki uzun tanım, tanım kökü sızıntısı ve gerçek boşluk sorunu da bu sayıdadır. Tüm otomatik redler `automatic_review.json` içinde ayrı değerlendirildi. Otomatik notlar eklendiğinde genel kayıt sınıfları 1.961 sorunsuz / 34 küçük veya aktarım biçimi notu / 5 içerik düzeltmesi olur; bu ikinci dağılım kör içerik skoruyla karıştırılmamalı.

## Model kendi hatasını yakaladı mı?

24 işaretin 19'u alternatif karşılık, 2'si gramer yapısı, 1'i pipeline unverifiable, 2'si quality_equivalent idi. İki kalite işareti avoué/FR ve duquel/TR karşılıklarının kullanımına ilişkin inceleme notlarıdır; bağımsız bulunan beş içerik hatasını işaretlemedi.

**Beş içerik hatasının model tarafından işaretlenen sayısı 0.** Otomatik kontrol cevap sızıntısını yakaladı; birleşik 39 kayıtlık inceleme kuyruğu beş içerik hatasının yalnız birini yakalıyor. Boşluk sorunu da dahil edilince altı esas sorunun ikisi bu kuyrukta, dördü dışında kalıyor. Dolayısıyla yalnız modelin işaretlediklerini incelemek bu pilotta yeterli olmadı.

## V7 ile kıyas

V7'deki altı açık hatanın dördü artık açık hata taşımıyor: verschmelzen/TR, artifact/ES, riesgo/TR ve sersemlemek/DE. outgrow/TR ve turtle/DE sürdü; üç yeni hata ortaya çıktı. V7 altı, V8 beş içerik hatası verdi. Tekrarlanmış aynı örneklemde bir kayıt farkı, güçlü veya istatistiksel olarak kanıtlanmış üstünlük sayılmaz. Özellikle kendi hatalarını işaretleme V8'de iyileşmedi.

Sonuç: Tanım/örneklerin büyük çoğunluğu kullanılabilir, fakat **yalnız işaretlileri okuyarak denetimsiz tam üretime geçme yaklaşımı doğrulanmadı**. Yeni prompt sürümü veya başka API işi başlatılmadı.

Kanıtlar: `reports/native_v8_pilot_2026-10-31/validation.json`, `flag_metrics.json`, `flag_review.json`, `automatic_review.json`, `content_verdicts_blind.jsonl`, `codex_verdicts.jsonl`, `paired_error_comparison.json`, `records.json`.
