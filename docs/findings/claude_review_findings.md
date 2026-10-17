# Claude incelemesi — tam EN→TR veritabanı — 2026-10-12

Kapsam:
- content.db'deki 11.310 anlamın (A1–B2) tamamı tek tek okundu.
- Yöntem: 76 parti × (inceleyici ajan + şüpheci ikinci kontrol ajanı) ve deterministik kontroller. Ayrıntı: `docs/pipeline_guide.md` bölüm 8.

## Sonuçlar

- Önerilen düzeltme 1.258 → ikinci kontrolde 1.177 kabul, 42 düzeltilerek kabul, 38 red.
- **Uygulanan düzeltme: 1.220** (anlamların yaklaşık %11'i). 403 "hata", 817 "iyileştirme".
  - Çeviri: 523
  - Örnek cümle: 322
  - Anlam silme: 181 (yalnızca deyim / phrasal verb içinde geçen, niş ya da kardeş anlamın kopyası)
  - Tanım: 118
  - CEFR: 76 (C1'e çıkan anlamlar export'ta gizlenir)
- Deterministik kontrolden kalan düzeltme yok.

Tipik hatalar:
- Yanlış arkadaş: market "marketplace" → "market" (doğrusu "pazar").
- Yanlış Türkçe: address "konuşma" anlamı → "hitap" (doğrusu "konuşma / söylev / hitabe"); accidental → "istem dışı".
- Yazım: "nikahlamak".
- Sadece deyimde var olan anlamlar: account for, decision-maker.
- Tanımda kelime kökü: lowland → "lower", mailbox → "emails".
- Kardeş anlamın örneğini kullanan cümleler: accordingly.

## İnceleme kuyruğu (37 kayıt)

Claude karara bağladı (`reports/review_queue_decisions_20261012.csv`):
- 26 kabul.
- 6 düzeltme: adverb ve verb örnekleri, median tanımı, sauce "flavor", snowboard alternatifi, whose → "ki onun".
- 5 anlam silme (`reports/claude_fixes_queue.jsonl`): do (yardımcı fiil), notice (hukuki), specially, hiphop, wornout.

Son düzeltme: who çevirisindeki tekrarlar (`reports/claude_fixes_final.jsonl`).

Ayrıca senses_vote'ta fazladan anahtar onarımı eklendi; "broken" kelimesi tamamlandı.

## Son durum (2026-10-12, 2026-10-14'te doğrulandı)

- content.db: 6.682 kelime, 11.132 anlam (A1–B2), 20.417 çeviri, 33.396 ipucu.
- İnceleme kuyruğu 0, eksik içerik 0, bütünlük ok.
- Toplam API maliyeti: $10,99.
- İncelemeden sonra eklenen 32 anlam (kuyruktaki kayıtlar ve broken) ayrıca elle okundu.

## Dosyalar

- `reports/claude_fixes.jsonl`, `claude_fixes_queue.jsonl`, `claude_fixes_final.jsonl`: makineye uygun format.
- `reports/claude_fixes_summary.csv`: eski ve yeni değer ile gerekçe.
- `--redo` yapılırsa bu üç dosya sırayla tekrar uygulanmalı (karar 55).
- C1 anlamlar incelenmedi; export'ta kapalı.
