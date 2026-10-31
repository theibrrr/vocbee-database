# V7 kalite şüphesi pilotu — 31 Ekim 2026

Kullanıcının “pilot testi yap” talimatıyla son500 anlam yeniden üretildi. Aynı girdi ve50 ilk parti, aynı Luna medium/flex; yeni bağımsız örneklem değildir. Önceki insan bulguları modele gösterilmedi. Tam üretim ve import yapılmadı.

## Sonuç

Kendi çıktısının kalitesinden şüphe duyduğunda işaretleme **kısmen işe yaradı; yalnız işaretlileri incelemek yeterli olmadı**.

- 2000 çift değerlendirildi. Değişen1961 çift doğrudan okundu; definition/example/form_used üçlüsü birebir aynı39 çift için önceki manuel karar kullanıldı.
- Metinler incelenirken model işaretleri ve otomatik uyarılar gösterilmedi. İlk içerik kararları hash'li `blind_review_snapshot.json` ve `content_verdicts_blind.jsonl` içinde korundu.
- İlk sıkı değerlendirmede7 düzeltme gereken kayıt vardı. Son anlam/dil denetiminde funcionar/TR tanımının iyelikli nesne olarak dilbilgisel okunabildiği görüldü; kesin gramer hatası yerine küçük açıklık notuna alındı. Gerekçe `adjudications.json` içinde, eski karar silinmedi.
- Nihai içerik değerlendirmesi:1974 sorunsuz,20 küçük not, **6 açık hata**.11 otomatik red ayrıca eklendiğinde1964 sorunsuz,30 küçük/biçim notu,6 açık hata. Bu sayılar tüm veritabanına ait hata oranı değildir.
- Model17 kayıt işaretledi: **2 kendi-çıktısı kalite şüphesi**,5 alternatif/karşılık,6 dilbilgisel ek/yardımcı,4 kaynak anlam ayrımı. İki kalite şüphesi de gerçek sorundu.
- **6 açık hatanın2'si işaretlendi;4'ü kaçtı (%33,3 yakalama, bu küçük örneklemde).** İlk sıkı7'li sınıflandırmada da yalnız2 yakalanıyordu (%28,6); sonuç değişmiyor.
-11 otomatik red bu altı açık hatadan hiçbirini yakalamadı. İşaretler ve otomatik redlerin birleşimi28 kayıt (%1,4); yalnız onları okumak da dört açık hatayı kaçırırdı.

## Doğru işaretlenenler

1. **artifact → ES:** tanımda İspanyolca bağlamın içinde Almanca `von` var. `quality_language` bunu doğru açıkladı; ancak model bildiği bu sorunu düzeltmek yerine işaretleyip bıraktı. V8 hazırlığında özellikle bu davranış kaldırıldı.
2. **outgrow → TR:** `Çocuk eski montuna büyüyerek sığmadı.` doğal değil. `quality_equivalent` saklanan `büyüyerek sığmamak` karşılığının doğal cümleyi zorladığını doğru belirtti. Kaynak karşılık da inceleme gerektiriyor.

İki kalite işaretinin ikisinin de yerinde olması yararlı; yalnız iki olumlu örnekten genel kesinlik çıkarılamaz. Diğer15 işaretin hepsi içerik hatası diye sayılmadı. Özellikle entity'nin dört dildeki kaynak işareti, kullanıcının yeterli öğrenici anlamı ölçütüne göre aşırı sıkı alt-anlam ayrımıdır.

## İşaretsiz kaçan dört açık sorun

| Kayıt | Sorun | Düzenleme |
|---|---|---|
| verschmelzen → TR | `iki ya da daha fazla şeyin ... bir araya gelmek` uyumsuz özne/mastar kuruluşu | `tek bir bütün oluşturacak biçimde bir araya gelmek` |
| turtle → DE | `langsam bewegendes Reptil` kendi hareketi için gerekli `sich` olmadan kurulmuş | `sich langsam bewegendes Reptil` |
| riesgo → TR | Emniyet kemerinin `kaza riskini` azalttığı söylenmiş | `ciddi yaralanma riskini` azaltır |
| sersemlemek → DE | `wurde mir ganz benommen`, schwindelig yapısının yanlış aktarımı | `wurde ich ganz benommen` veya `fühlte ich mich ganz benommen` |

Emniyet kemerinin rolü kaza olasılığını azaltmakla yaralanma şiddetini azaltmak arasında ayrılmalı; [Avrupa Komisyonu yol güvenliği açıklaması](https://road-safety-charter.ec.europa.eu/content/seat-belts-safer-journeys-everyone) bu ayrımı açıkça yapıyor. Benommen için [Duden](https://www.duden.de/rechtschreibung/benommen) ve [PONS](https://de.pons.com/%C3%BCbersetzung/deutsche-rechtschreibung/benommen) kullanım örnekleri kontrol edildi. `Das Embryo` ise hata sayılmadı: [Duden](https://www.duden.de/rechtschreibung/Embryo) Avusturya varyantını kabul ediyor. Kabul edilen varyantlar düzeltilmeye zorlanmadı.

Önceki8 açık hata anahtarının7'sinde sorun düzelmiş, outgrow/TR sürmüş ve bu kez işaretlenmiş. Bunun yanında yeni açık hatalar oluştu. Dolayısıyla aynı örneklemde yeniden üretmek tek başına kalite garantisi değil.

## Koşu ve doğrulama

-50 ilk+9 tekrar=59 başarılı çağrı; hepsi flex, kayıtlı başarısız çağrı0.
-170 çift bir kez tekrarlandı. Maliyet **$0,07540626**; tahmin tekrar dahil yaklaşık $0,10 idi.
-2000/2000 kapsam, bütün boşluk aralıkları sınır içinde ve2000 örnek render ediliyor. Bazı form_used yazım/kapsam notları ayrıca kaydedildi; örneğin `sob ered up` metadatasına rağmen gerçek cloze doğru `sobered up` kısmını saklıyor.
-203 ücretsiz test geçti. Eski sürümlerin API şeması/cache kimliği korunuyor; kalite bayrakları yalnız yeni sürümde. İnceleme bayrağı ikinci görüşle sessiz düşmüyor.
-Kaynak DB, girdi ve prompt hash'leri değişmedi. Ham çıktılara düzeltme uygulanmadı; full/import yok.

Kanıtlar `reports/native_v7_pilot_2026-10-31/`: `validation.json`, `flag_metrics.json`, `flag_review.json`, `codex_verdicts.jsonl`, özgün kör kararlar, adjudications ve raw `records.json`.

Kullanıcının sonraki talimatıyla V8 hazırlığına geçildi; V7 için başka ücretli koşu başlatılmadı.
