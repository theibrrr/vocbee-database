# 500 kelimelik ölçek testi — 2026-10-11

Kurulum:
- `run --limit 500`: seviyelere göre tabakalı 487 yeni kelime ve 48 pilot kelimesi.
- Prompt'lar pilot 7 ile aynı. Paralel istek 10.
- Süre yaklaşık 27 dakika, maliyet $0,72 (kelime başına $0,0015). 429 (rate limit) hatası hiç gelmedi.

## Sonuçlar

| Ölçüt | Değer |
|---|---|
| Genel uyuşma (eşik %85) | %90,3 — GEÇTİ |
| CEFR ±1 seviye | %97,3 |
| Çeviri karşılıklı kabul | %91,9 |
| Tanım/örnek ilk denetimde | %81,6 (pilotlarda %87) |
| Onaylı anlam / kelime | 953 / 538 (ortalama 1,77) |
| content.db | 535 kelime, 939 anlam, 1722 çeviri, 2817 ipucu |
| Uygunsuz bulunan kelime | 33 (özel isimler ve kısaltmalar: chile, hitler, fm, hr… doğru) |
| Başarısız | 2 kelime (inspector, master): DeepSeek "better" alanına çeviri yazdı |
| İnceleme kuyruğu | 11 (içerik 7, çeviri 4) |

## Bulgular

1. **Altyapı hatası:** `translate_check`'te "better" = "müfettiş" / "sahip". 6 deneme de başarısız oldu. → karar 46, doğrulamadan önce onarım.
2. **Kardeş anlam farklılaştırması (export) yarı yarıya zararlı.**
   - 32 değişiklikten yaklaşık 15'i daha kötü bir kelime seçti: family → grup, devil → canavar, place → koltuk, wrong → kötü / hatalı, tension → gerilim, treasure → değerli şey, meantime → arada geçen zaman.
   - → karar 47, özellik kapatıldı.
3. **İnceleme kuyruğu:**
   - Dini kelimeler: "sensitive" yasağı yüzünden monk, Christianity ve revelation düştü. Hakem conversion "din değiştirme" örneğini vejetaryenliğe kaydırdı (yanlış anlam).
   - Hakem otomatik kontrol hatasını düzeltmeden aynı metni döndürdü: bookshop "books", certify "certificate", Victorian "Victoria".
   - undo → "undid" tanınmadı (morfoloji hatası).
   - Tanımlıklar ve dilbilgisi kelimeleri: the → "belirli tanımlık", would → "…-(A/I)rDI", at → "-de".
4. **Tanımı tekrar eden örnekler** (yaklaşık %2–3, özellikle hakemin yazdıkları):
   - "She wore a dress with a top and skirt joined together."
   - "My mother's father is my grandfather."
   - "At the intersection, two roads meet."
   - "The corn is a hard patch of skin on my toe."
   - Sebep: v2 "boşlukla tahmin edilebilir bağlam" istiyordu, oysa boşluklu cümle üçüncü ipucu.
5. **Kelimenin iki kez geçtiği örnek:** "Workers bottle … in sealed bottles", "We danced … at the school dance" → iki boşluk.
6. **Parmak izi birleştirmeleri** (50 tane) büyük ölçüde makul: mouse bilgisayar faresi → fare, chain market zinciri → zincir, model.
   - Türkçe karşılık aynı olduğu için tasarım gereği (karar 36).
   - Kayıp olarak değerlendirilebilecek tek örnek: sign "belirti" ile "işaret" birleşti, çünkü TR parmak izi iki kelimeyi de içeriyordu.
7. **A1 kelimelerinin tamamı okundu** (110 kelime, yaklaşık 300 anlam).
   - Anlam seçimi, CEFR ve çeviriler iyi.
   - Küçük pürüzler: never → "hiç", guy alternatifinde "herif" (kaba), smell → "koklamak".
8. **Ele veren ipucu:** 37; hepsi çeviri (otel, salata, sandviç, poster…), işaretli.

## Düzeltmeler (karar 46–51)

1. Model kaymaları doğrulamadan önce onarılıyor (`translate_check` "better" alanı).
2. Export'ta kardeş anlam farklılaştırması kapandı.
3. Tanımlıklar (a, an, the) içerik almıyor (`en.yaml → content_skip`).
4. İçerik prompt'ları v3:
   - Örnek tanımı tekrar etmez.
   - Din, siyaset gibi alanlarda nötr ve olgusal cümle serbest.
   - Hakem otomatik kontrol hatalarını mutlaka düzeltir ve anlamı değiştirmez.
   - `content_audit.v3`'te `example_not_definition` kontrolü var.
5. Deterministik: örnekte kelime tam bir kez geçer; ön ekli düzensiz fiiller tanınır (undid, misled, overcame).
6. Çalıştırma ayarları: concurrency 16, max_cost_usd 15.
