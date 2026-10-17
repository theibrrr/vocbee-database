# Pilot 7 (aynı 92 kelime) — 2026-10-11

Kurulum:
- `translate.v3` / `translate_check.v4` / `translate_arbiter.v3`: önce anlamın genel karşılığı, sonra örnek cümle.
- Yazım varyantları alternatif sayılmıyor.
- Anlam ve içerik önbellekten geldi; sadece çeviriler yeniden üretildi.

## Sonuçlar

| Ölçüt | Pilot 6 | Pilot 7 |
|---|---|---|
| Genel uyuşma (eşik %85) | %91,1 | %91,3 — GEÇTİ |
| Çeviri karşılıklı kabul | %90,9 | %92,0 |
| Aynı karşılıklı grup (content.db) | 2 | 2 (target "hedef" ×2, sorry "üzgün" ×2; Türkçede gerçekten tek kelime) |
| Ele veren ipucu | 5 | 6 (+ banner "banner reklam"; işaretli) |
| Maliyet (bu çalıştırma) | $0,037 | $0,037 |
| Toplam pilot maliyeti (1–7) | — | $0,48 |

## Pilot 6'daki 5 dar karşılık

| Kelime / anlam | Pilot 6 | Pilot 7 | Sonuç |
|---|---|---|---|
| cease | dinmek | sona ermek | ✓ |
| band "şerit" | yüzük | halka / şerit / bant | ✓ |
| collapse "katlamak" | katlayıp düzleştirmek | katlamak | ✓ |
| gamble "risk" | riske atmak | riske girmek | ✓ |
| deeply "çok" | çok | çok (alt: son derece, derinden) | kabul edilebilir |

- Diğer iyileşmeler:
  - isle → ada
  - band "aralık" → aralık / dilim
  - join "üye olmak" → üye olmak (artık "katılmak"tan ayrı)
  - head "lider" → lider
  - mahkûm etmek (yazım varyantı temizlendi)
- Pilot 6'daki düzeltmeler bozulmadı: figure siluet, shadowy karanlık, grocery market ürünleri, rival boy ölçüşmek.
- Kalan küçük pürüzler (hata değil):
  - match "go_well_with": "uyum sağlamak". İki model de bunu seçti; alternatiflerde uymak / yakışmak var.
  - dazzle: "kamaştırıcı ışık" ("göz" eksik).
  - unfamiliar: "tanıdık olmayan" ("yabancı" alternatifte).
- Alternatiflerde 1 yazım hatası vardı: "afedersin". Sadece hakem önermişti.

## Düzeltme (karar 44)

Hakemin alternatifleri de en az bir çevirmen tarafından önerilmiş olmalı (3 modelin 2'si). Önbellekten (API'siz) denendi:
- Birincil karşılıkların hiçbiri değişmedi.
- "afedersin" ve "bakkaliye" düştü, deeply'ye "derinden" eklendi.

## Karar: pilot aşaması kapandı → ölçek testi (karar 45)

Birincil karşılıklarda açık hata kalmadı.

Sonraki adımlar:
1. `run --pilot --redo`: önbellekten, $0; yeni alternatif kuralını pilot kelimelerine uygular.
2. `run --limit 500`: tabakalı 500 kelime, tahminen $0,7–1. Pilot listesinde olmayan sorunları görmek için (get/take/make gibi çok anlamlı A1 fiilleri, fonksiyon kelimeleri, rate limit).
3. Temizse tam çalıştırma.
