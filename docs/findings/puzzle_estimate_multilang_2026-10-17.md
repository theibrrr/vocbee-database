# Bulmaca tahmini: 5 hedef dil, A1–C1 (aday listelerinden) — 2026-10-17

Araç: `puzzle_investigate/estimate_from_candidates.py`. API yok. Gerçek bulmaca üreteci (`wabeely/puzzle/generate.py`, karar 59 kuralları) aday listeleri üzerinde çalıştırıldı.

Varsayım: her çekirdek aday kelime çapa seviyesinde **tek anlam**; çarka sığıyorsa (`play_form` 3–7 harf) oyuna uygun. EN için gerçek content.db (A1–B2) ve C1 adayları kullanıldı.

| Hedef | A1 | A2 | B1 | B2 | C1 | Toplam |
|---|---|---|---|---|---|---|
| EN | 137 | 315 | 448 | 380* | 113 | 1.393 |
| TR | 159 | 364 | 413 | 383 | 128 | 1.447 |
| DE | 87 | 166 | 168 | 119 | 40 | 580 |
| ES | 92 | 188 | 206 | 175 | 61 | 722 |
| FR | 96 | 214 | 234 | 181 | 63 | 788 |

- **EN:**
  - A1/A2/B1 dondurulmuş sayılarla birebir aynı (137/315/448). Bu, yöntemin üreteci doğru çalıştırdığını gösteriyor.
  - \*B2 burada 380, dondurulmuş sette 282. Fark C1 kelimelerinin üstten ödünç alınabilmesinden geliyor. Dondurulmuş EN bulmacaları değişmez (karar 59); EN'e sadece C1 eklenir (~110–150).
- **Gerçek sayılar anlam aşamasından sonra belli olur.** Kelime başına ~1,67 anlam bulmaca sayısını artırır; oyuna uygun olmayan anlamlar ve kara listeler azaltır. Kaba belirsizlik ±%25.
- **DE düşük**, çünkü kelimelerin sadece %43'ü 3–7 harfe sığıyor (birleşik isimler). Karar 58'de beklenen durum: kalanlar eşleştirmeye gider.
- **TR yüksek**, çünkü çarkta fiil kökü kullanılıyor (gelmek → GEL) ve %79'u çarka sığıyor.
