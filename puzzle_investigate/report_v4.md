# Ünite planı: bulmaca + eşleştirme, 2026-09-27

## Kurallar

- Seviyenin her kelimesi o seviyede **en az 3, en fazla 4 kez** görünür.
- Görünme sayılan yerler: bulmaca grid'i ve eşleştirme. Bonus kelimeler sayılmaz.
- Bulmacalar bir önceki turun ana sonucundan (`vocab_level3`) geliyor: 897 bulmaca.

Varsayımlar:
- Ödünç komşu seviye kelimeleri sayıma katılmadı; onlar ek pratik sayıldı.
- Eşleştirme 4–6 çiftten oluşuyor, 6 tercih ediliyor.
- Bir kelime aynı eşleştirmede iki kez yer almıyor. Mümkünse art arda iki ünitede de görünmüyor.
- Bir eşleştirmenin içeriği:
  - Az önce oynanan bulmacadan en fazla 3 kelime (tekrar)
  - Yeni kelimeler (ilk kez görülen)
  - Daha önce görülmüş ama hâlâ tekrar gereken kelimeler

## A) Sadece 3–7 harfli kelimeler (bugünkü müfredat)

| | A1 | A2 | B1 | B2 | Toplam |
|---|---|---|---|---|---|
| Öğretilen kelime | 777 | 826 | 1.135 | 1.107 | 3.845 |
| ↳ bulmacada görülen | 519 | 431 | 584 | 538 | 2.072 |
| ↳ sadece eşleştirmede görülen | 258 | 395 | 551 | 569 | 1.773 |
| **Bulmaca** | **199** | **185** | **267** | **246** | **897** |
| **Eşleştirme** | **251** | **308** | **421** | **418** | **1.398** |
| ↳ 6 kelimelik | 246 | 304 | 418 | 412 | 1.380 |
| ↳ 5 kelimelik | – | 1 | – | 1 | 2 |
| ↳ 4 kelimelik | 5 | 3 | 3 | 5 | 16 |
| Toplam ünite | 450 | 493 | 688 | 664 | 2.295 |
| Bulmaca başına eşleştirme | 1–2 | 1–2 | 1–2 | 1–2 | |
| Kelime 3 kez / 4 kez görünüyor | 771 / 6 | 820 / 6 | 1.129 / 6 | 1.102 / 5 | |

Kural ihlali yok: her kelime 3 ya da 4 kez görünüyor. Her seviyenin sonunda 2 tekrar eşleştirmesi var.

## B) 8+ ve 1–2 harfli kelimeler de eşleştirmeyle öğretilirse

| | A1 | A2 | B1 | B2 | Toplam |
|---|---|---|---|---|---|
| Öğretilen kelime | 890 | 1.165 | 2.048 | 2.348 | 6.451 |
| ↳ bulmacaya giremeyen uzun/kısa kelime | 113 | 339 | 913 | 1.241 | 2.606 |
| Bulmaca | 199 | 185 | 267 | 246 | 897 |
| Eşleştirme | 307 | 478 | 878 | 1.038 | 2.701 |
| ↳ 6 / 5 / 4 kelimelik | 303 / – / 4 | 473 / – / 5 | 874 / – / 4 | 1.034 / 1 / 3 | |
| Toplam ünite | 506 | 663 | 1.145 | 1.284 | 3.598 |
| Bulmaca başına eşleştirme | 1–2 | 2–3 | 3–4 | 4–5 | |

Burada da kural ihlali yok.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `plan_units.py` | Planlayıcı. `--long` seçeneği B tablosunu üretir. |
| `out_v3/units_<puzzle_pool\|with_long>.csv` | Her ünitenin sırası, türü ve kelimeleri |
| `out_v3/units_*.json` | Sayılar |
