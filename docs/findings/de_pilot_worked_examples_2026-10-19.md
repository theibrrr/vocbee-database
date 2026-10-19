# DE pilotu: çalışılmış örnekli prompt'lar + OpenAI önbelleği — 2026-10-19

Bu not karar 67 ve 68'i kapsıyor. Komut: `--target de run --pilot --redo --natives en,tr --yes` (kullanıcı onayıyla). Pilotta 87 kelime vardı; çok kelimeli 3 pilot kelimesi DB'de bulunmadığı için atlandı.

## Maliyet ve önbellek

| | Çağrı | Giriş token | Önbellekten | Maliyet |
|---|---|---|---|---|
| DeepSeek (A) | 593 | 862 bin | %78 | $0,0528 |
| OpenAI (B) | 621 | 793 bin | **%88** | $0,0503 |
| Hakem | 33 | 20 bin | %0 | $0,0081 |
| **Toplam** | 1.247 | | | **$0,1112** |

- **Önbellek oranları:**
  - OpenAI'de yeni prompt'ların önbellek oranı %87–96. senses_merge ve translate_check eski kısa prompt'lar olduğu için %0'da kaldı.
  - Önceki çalıştırmalarda OpenAI önbellek oranı %0'dı: TR'de 39,4M girişin yalnızca 1.068 token'ı önbellekten geldi.
  - Bir prompt'un ilk çağrısı önbelleğe yazıyor; aynı saniye içindeki birkaç çağrı daha kaçırıyor, sonrakiler okuyor.
  - translate'in önbelleğe giren öneki 1.125 token; 1.024 minimumunun hemen üstünde.
- **Kelime başı maliyet:** $0,00128 (2 ana dil). Eski DE pilotunda $0,00233'tü (4 ana dil); bugünkü yöntemle 2 ana dil için tahmin $0,00154 olurdu, yani ~%17 daha ucuz.
  - OpenAI tarafı ucuzladı: B'nin girişi artık çoğunlukla 0,1× fiyatından ödeniyor.
  - DeepSeek tarafı çağrı başına ~%25 pahalandı (prompt'lar uzadı), ama DeepSeek de %78 önbellekten okuyor.
  - Hakem prompt'ları kısa; payları küçük olduğu için değiştirilmedi.
  - Maliyetin büyük kısmı hâlâ OpenAI reasoning çıktısı.
- **Tam DE için tahmin** (9.047 kelime, 2 ana dil): ~$11–13; önceki tahmin ~$14'tü. EN ve TR'ye DE çevirisi eklemek (~$5) eski prompt'larla yapılıyor, bu kısımda kazanç yok.

## Uyuşma (eski DE pilotu → yeni)

| Ölçüt | Eski | Yeni |
|---|---|---|
| GENEL (eşik %85) | %94,4 | **%95,1** |
| Anlam listesi birebir eşleşme | %38,9 | **%50,0** |
| İçerik ilk denetimde geçti | %86,7 | %89,7 |
| keep | %89,3 | %90,6 |
| CEFR ±1 | %99,2 | %96,6 |
| Çeviri karşılıklı kabul (en / tr) | %97,8 / %93,3 | %99,2 / %95,2 |
| Kelime başına anlam | 1,52 | 1,42 |

- **İki model daha sık aynı şeyi söylüyor.** En büyük artış anlam listesinde: modeller kaç anlam olduğu konusunda artık daha sık hemfikir.
- **Kelime başına anlam azaldı** (1,52 → 1,42). Örnekler daha katı ayrım gösteriyor (Flasche, schnell, Hand: tek anlam).
- **CEFR ±1 uyuşması biraz düştü** (122 karşılaştırmada 4 fark).
- **Kalite henüz Claude ile incelenmedi.** Uyuşmanın artması doğruluğun arttığını tek başına göstermez.

`es` ve `fr` satırlarındaki 3/3 değerleri eski pilottan kalan çevirilerden geliyor.
