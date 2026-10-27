# Bulmaca sayısı: 9 harfli çark ve seviye kuralları (karar 70, 2026-10-19)

API yok. Tüm sayılar `dist/content.db` 2.1.0-dev üzerinde, incelenmiş DE verisiyle, deterministik üretimden.

## Neden az bulmaca vardı

- DE anlamlarının %56'sının kelimesi 8 harf ve üstü (bileşik isimler). Bu kelimeler 7 harflik çarka sığmıyordu.
  - Uzunluk dağılımı: 8 harf 1.627, 9 harf 1.611, 10+ harf 3.211 anlam.
- Aşama 2c bu kelimelerin anlamlarına yalnızca uzunluk yüzünden `game_eligible = 0` yazmıştı. Modellerin oyu saklıydı.
- Önceki kurallar: kelime seviye başına en fazla 3 bulmacada, ödünç %15, 6–7 harflik çarkta en az 5 kelime.

## Denemeler (DE; bulmaca sayısı; parantezde hedef kelime kapsamı)

Kurallar tek tek ve birlikte denendi. "Gevşek" = kelime en fazla 5 bulmacada + %25 ödünç + en az 4 kelime.

| Kurallar | A1 | A2 | B1 | B2 | C1 | Toplam |
|---|---|---|---|---|---|---|
| Eski kurallar (7 harf) | 69 | 213 | 254 | 128 | 12 | 676 |
| Kelime en fazla 5 bulmacada | 96 | 272 | 358 | 168 | 12 | 906 |
| Ödünç %25 | 69 | 233 | 291 | 164 | 19 | 776 |
| En az 4 kelime | 106 | 263 | 330 | 171 | 17 | 887 |
| Gevşek, 7 harf | 151 | 414 | 515 | 276 | 27 | 1.383 |
| 8 harf (eski kurallar) | 106 | 289 | 391 | 220 | 24 | 1.030 |
| 9 harf (eski kurallar) | 125 | 382 | 554 | 325 | 42 | 1.428 |
| Gevşek, 9 harf, her seviye | 219 | 691 | 1.082 | 700 | 92 | 2.784 |
| **Seçilen:** A1–A2 7 harf, B1–C1 9 harf; C1'de %50 ödünç ve en az 1 C1 kelimesi; ızgara 9 × 9 | **151** | **437** | **1.096** | **703** | **179** | **2.566** |

Notlar:
- Seçilen satırla aynı kurallar ızgara 10 × 10 olunca 2.530 bulmaca veriyor (9 × 9'dan az). Bu yüzden ızgara 9 × 9 kaldı.
- Seçilen kurallarla çark boyu dağılımı: 5 harf 20, 6 harf 203, 7 harf 632, 8 harf 640, 9 harf 1.035.
- Bulmaca başına kelime sayısı: 4 kelime 696, 5 kelime 521, 6 kelime 367, 7 kelime 227, 8 kelime 719.
- Ortalama kalite: A1 0,685, A2 0,71, B1 0,725, B2 0,713, C1 0,669.
- A1–A2 kapsam yüzdesi düştü (%46 / %44). Kapsam düşmedi aslında: artık 8–9 harfli A1–A2 kelimeleri de paydada sayılıyor, ama 7 harflik çarka sığmadıkları için grid'e giremiyorlar. Bu kelimeler eşleştirmede öğretilir.
- Örnek 9 harflik çarklar (B1): NAATLNDHE → ANHALTEND, ANHALTEN, HANDELN, LANDEN; ECINERTRH → ERRICHTEN, RICHTER, RICHTEN, RECHNER.

## EN ve TR (simülasyon; dondurulmuş dosyalar değişmedi)

| | A1 | A2 | B1 | B2 | C1 | Toplam |
|---|---|---|---|---|---|---|
| EN şimdi (dondurulmuş) | 137 | 315 | 446 | 277 | 52 | 1.227 |
| EN, seçilen kurallar | 235 | 582 | 1.405 | 1.263 | 405 | 3.890 |
| TR şimdi (dondurulmuş) | 134 | 426 | 606 | 399 | 49 | 1.614 |
| TR, seçilen kurallar | 237 | 738 | 1.341 | 1.108 | 349 | 3.773 |

- EN ve TR'nin yeniden üretimi bulmaca ID'lerini değiştirir (`puzzles --force --lang en`). Uygulamada kayıtlı ilerleme varsa eşleşmez.
- Önce `tools/refresh_game_length.py --target en|tr` çalıştırılır, Claude düzeltmeleri yeniden uygulanır, sonra export alınır. Ayrı karar gerekir.

## Uygulama (vocbee-app) için gerekenler

Bu repodan uygulamaya yazılmaz; uygulama oturumunda yapılır.

1. **Çark:** `lib/features/puzzle/letter_wheel.dart` harf boyutunu 6 harften sonra 48'e indiriyor. 8–9 harf için daha küçük harf boyutu (ör. 8 harf için 42, 9 harf için 38) ya da daha geniş çember gerekir. Dokunma alanları çakışmamalı.
2. **Sözleşme:** `docs/puzzle_data_contract.md` güncellenmeli:
   - `wheel` uzunluğu 3–7'den 3–9'a;
   - `answer` uzunluğu çark uzunluğuna kadar;
   - ızgara hâlâ en fazla 9 × 9.
3. **Bonus kelimeler:** `isWord` artık 8–9 harfli `play_form`'ları da tanır; değişiklik gerekmez.
4. **Test:** dar ekranda (360 pt) 9 harflik çark ve 9 × 9 ızgara.

## Sıra

1. DE kuyruğu ve çeviri incelemesi.
2. `apply-fixes` ve `export`.
3. `python -m wabeely puzzles --force --lang de`.
4. Kullanıcı `python tools/publish_to_app.py` çalıştırır.
