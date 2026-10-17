# Bulmaca ve eşleştirme tahmini — son content.db ile (2026-10-14)

Bu bir simülasyon. Bulmaca ve müfredat aşaması henüz yazılmadı; content.db'de `puzzles` ve `curricula` tabloları boş.

Yeniden üretmek için (API yok, birkaç dakika):

```bash
python puzzle_investigate/estimate_from_content_db.py            # varsayılan: --share 0.15 --views 3 --pairs 6
```

## Veri ve kurallar

- content.db 1.0.0-en-tr (2026-10-12): 6.682 kelime, 11.132 anlam.
- Havuz: oyuna uygun anlamı olan, çarka sığan (3–7 harf) kelimeler; kelimenin seviyesi = oyuna uygun anlamlarının en düşük CEFR'i; sadece işlev kelimesi olanlar hariç.
- Kurallar: komşu seviyeden en fazla %15 × N ödünç; bulmaca başına en fazla 1 üst seviye ve en az 2 hedef kelime; kelime seviye başına en fazla 3 bulmacada.
- C1 export'ta olmadığı için B2 üstten ödünç alamıyor.
- Eşleştirme: her anlam kendi seviyesinde en az 3 kez görülür (grid + eşleştirme), tur başına 6 çift.

## Sonuç

| | A1 | A2 | B1 | B2 | Toplam |
|---|---|---|---|---|---|
| Kelime | 970 | 1.720 | 2.860 | 3.209 | 6.682* |
| Anlam | 1.094 | 2.077 | 3.664 | 4.297 | 11.132 |
| Oyuna uygun anlam | 942 | 1.606 | 2.377 | 2.283 | 7.208 |
| **Bulmaca** | 142 | 207 | 235 | 117 | **~700** |
| Hedef kelime kapsamı | %57 | %54 | %48 | %34 | |
| Bulmacada görülen anlam | 422 | 534 | 556 | 320 | |
| Sadece eşleştirmeyle öğrenilecek anlam | 672 | 1.543 | 3.108 | 3.977 | |
| **Eşleştirme turu** | 427 | 897 | 1.685 | 2.071 | **~5.080** |

\* Bir kelimenin farklı seviyelerde anlamı olabildiği için seviye satırlarının toplamı 6.682'den büyük.

Rastgele tohuma göre seviye başına ±5 bulmaca oynar (ilk deneme 146 / 211 / 227 / 116).

## Açık konu (kullanıcıyla konuşulacak)

Eşleştirme sayısı bulmacanın 3–18 katı. Kullanıcı uygulamanın **kompakt ve bulmaca ağırlıklı** olmasını istiyor; karar 12 ("bir bulmacadan sonra en fazla 1 eşleştirme") bu hacimle tutmuyor.

Seçenekler:
1. Görülme hedefini 3'ten 2'ye indirmek.
2. Bir eşleştirme turunu 8 çifte çıkarmak.
3. Seviyenin kelime havuzunu en yaygın anlamlarla sınırlamak (çekirdek müfredat + isteğe bağlı genişleme).
4. Bulmaca başına 2–3 eşleştirmeye izin vermek.
5. Bulmacaya girmeyen anlamları müfredattan çıkarıp sadece "kelime kartı / sözlük" olarak sunmak.
