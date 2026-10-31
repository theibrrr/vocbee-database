# Native V6 flex pilotu — 31 Ekim 2026

Kullanıcının “pilot çalıştır” talimatıyla tamamlandı. Luna medium, yalnız flex; 250 anlam × dört ana dil = 1000 tanım–örnek çifti. Codex bütün çiftleri kaynak anlam, karşılıklar ve gerçek boşluk görünümüyle doğrudan okudu. Yeni bir API inceleyicisi kullanılmadı.

## Koşu ve maliyet

- Her hedef dilden 50 anlam; beş hedef dil, 20 dil yönü, A1–C1 kapsamı. Girdi ve 25 ilk parti V5 ile bayt düzeyinde aynı.
- 25 ilk çağrı + altı tekrar çağrısı = 31 başarılı çağrı; tamamının dönen servis katmanı flex. Kayıtlı başarısız çağrı yok.
- İlk turda 85 çift otomatik kontrolden kaldı ve bir kez tekrarlandı. Son ham çıktıda 1000/1000 çift var; üç otomatik red, model işareti sıfır.
- Toplam kayıtlı maliyet **$0,03793705**. Tam koşu başlatılmadı; pilot sonuçları pipeline veritabanına aktarılmadı.
- Kaynak `dist/content.db` ve V6 prompt hash'i değişmedi. Önceki promptlar ve ham sonuçlar korundu.

## Aynı ölçütle değerlendirme

Ölçüt: seçili anlam doğru mu, dil doğal ve gramatik mi, örnek tutarlı mı, tanım cevabı doğrudan vermeden anlamı öğretiyor mu? Geçerli ortak sahne ve boşluğa başka makul cevapların da uyabilmesi tek başına hata değil.

V5'in daha önce okunmuş 1000 çifti, V6 çıktıları görülmeden bu ölçüte göre yeniden sınıflandırıldı. Tarihsel V5 raporu değiştirilmedi.

| Ham çıktı değerlendirmesi | V5, güncel ölçüt | V6 |
|---|---:|---:|
| Not gerektirmeyen | 987 | 983 |
| Küçük iyileştirme / biçim notu | 12 | 16 |
| Düzeltilmesi gereken | 1 | 1 |

Bu sonuç **V6'nın V5'ten kesin üstün olduğunu göstermiyor**. Önceki doğrudan cevap sızıntısı düzeldi; başka bir cümlede gramer hatası oluştu. İkisi de aynı geliştirme örnekleminde az sayıda açık sorun üretti. Aynı örneklemle prompt geliştirildiği için bu bağımsız bir sınama veya tüm veritabanının hata oranı değildir.

### Somut sonuçlar

1. **V5 cevap sızıntısı düzeldi:** `tr/men etmek:forbid#fr`. V5 tanımı birincil cevap `interdire` ile başlıyordu. V6: `décider officiellement qu’une activité ne peut pas avoir lieu`. Örnek: `La mairie a interdit les feux dans le parc cet été.` Anlam tutarlı, tanım cevabı doğrudan vermiyor.
2. **V6'da gerçek çekim hatası:** `fr/consonne:consonant_sound#de`. Ham örnek `Das Wort „Mond“ beginnt mit einem Konsonant.` Doğrusu `… mit einem Konsonanten.` Anlam anlaşılır; dative çekimi düzeltilmeli. Otomatik denetim bunu yakalamadı.
3. **Üç otomatik red anlam hatası değil:** ES `no admitir…` ve FR `ne pas accepter…` geçerli olumsuz mastarlar; mevcut ilk-kelime denetimi bunları kabul etmiyor. FR otobüs durağı örneği doğal fakat sayaca göre 13 kelime; sınır 12. Üretim denetimi değiştirilmedi.
4. V5'teki `yakından çalıştı` ifadesi yerine V6'da `yakından bağlantılı` kullanılmış; daha doğal.

16 küçük notun üçü yukarıdaki biçim/uzunluk redleridir. Kalan 13 not: daha doğal iki Türkçe ifade ve bir Fransızca tanım, daha somut olabilecek üç vitamin örneği, köpeği kediden ayırmak için havlama özelliği eklenebilecek dört tanım, otobüs durağı karşılığında trenleri de kapsayan bir tanım, Almanca Erlangung/Erlangen kök tekrarı ve İspanyolca oval şekil örneğinin doğallığı. Ayrıntılar her kayıt için karar dosyasında. Bunlar 13 yanlış anlam iddiası değildir.

V6 pek çok örnekte kaynakla ortak veya çevrilmiş sahne kullanıyor. Cümle doğru ve doğal olduğunda bu, kullanıcının güncel önceliği kapsamında kabul edildi; sahne yeniliği başarı oranını düşürmek için kullanılmadı.

## Ayrı kaydedilen dört düzeltme

Ham API çıktısı değiştirilmeden, ayrı bir incelenmiş kopyada şu dört düzenleme hazırlandı:

- ES abweisen tanımı: `negarse a aceptar una petición, una oferta o a una persona`
- FR abweisen tanımı: `écarter une demande, une offre ou une personne`
- FR paradero örneği: `Nous attendions le bus à l’arrêt au coin de la rue.`
- DE consonne örneği: `Das Wort „Mond“ beginnt mit einem Konsonanten.`; form_used `Konsonanten`

Bu dört düzenleme mevcut kontrollerden geçti. İncelenmiş kopyanın bütün 1000 çifti yeniden mevcut otomatik denetimlerden geçti; red sıfır. Bu, modelin ham çıktısının kusursuz olduğu anlamına gelmez. Diğer küçük iyileştirme notları korunmuştur. Veritabanına import yok.

## Sonraki adım

V6 kullanılabilir bir üretim adayıdır; aynı örnek üzerinde daha çok prompt turuna ihtiyaç gösteren bir sonuç yok. Planlanan ayrı örneklem, yeni kelimelerde doğruluğu görmek için aynı örnekte bir sürüm daha denemekten daha anlamlı olur. Tam üretimde otomatik denetim ve notların insan incelemesi korunmalı: doğru mastarları reddeden denetim ve otomatiğin kaçırdığı Konsonanten hatası iki farklı sınırı gösteriyor.

## Kanıt dosyaları

- `reports/native_v6_pilot_2026-10-31/progress.json`: tamamlanma ve kapsam.
- `validation.json`: maliyet, servis katmanı, hash/kapsam/boşluk kontrolleri ve sayımlar.
- `records.json`: değişmemiş ham API sonuçları.
- `codex_verdicts.jsonl`: 1000 doğrudan insan-model inceleme kararı.
- `v5_rescored_verdicts.jsonl`: V6 görülmeden hazırlanan V5 karşılaştırma tabanı.
- `manual_overrides.jsonl`: dört eski/yeni değer ve gerekçesi.
- `reviewed_records.json`: dört düzenlemeli ayrı kopya; import edilmedi.

Bu turda ürün kodu değişmedi. V6 hazırlığında geçen 201 test tekrarlanmadı; bu koşunun içerik ve değişmezlik kontrolleri `validation.json` içinde kaydedildi.
