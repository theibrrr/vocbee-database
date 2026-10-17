# Pilot 6 (aynı 92 kelime) — 2026-10-11

Kurulum:
- Pilot 5 düzeltmeleri (karar 36–41):
  - Parmak izi birleştirmesinde Türkçe şart.
  - Anlam sınırında eşitlik olursa düşük CEFR kalır.
  - Fiil tanımı "to" ile başlar.
  - Çeviri örnek cümleden sonra yapılır (`translate.v2`).
  - Alternatif karşılık iki modelin kesişimi.
  - Export kardeş anlamlara farklı birincil karşılık verir.

## Sonuçlar

| Ölçüt | Pilot 5 | Pilot 6 |
|---|---|---|
| Genel uyuşma (eşik %85) | %91,9 | %91,1 — GEÇTİ |
| Çeviri karşılıklı kabul | %94,8 | %90,9 (kontrol artık örneğe uyumu da soruyor) |
| Onaylı anlam / kelime | 172 / 87 | 176 / 87 |
| Aynı kelimede aynı TR karşılıklı grup (pipeline) | 7 | 3 |
| Aynı karşılıklı grup (content.db, export sonrası) | 7 | 2 (join ×2 "katılmak", target ×2 "hedef"; Türkçede gerçekten tek kelime) |
| Çeviri satırı (birincil + alternatif) | 231 | 329 |
| Maliyet (bu çalıştırma) | $0,130 | $0,037 (anlam ve içerik büyük ölçüde önbellekten) |

## Düzelenler

- **Geri gelen anlamlar:**
  - free "müsait" (Are you free this afternoon?)
  - initiative "inisiyatif"
  - right "tam" (The book is right there)
  - deeply "derine"
  - confirmation "rezervasyon onayı"
- **Pilot 5'teki çeviri hataları düzeldi:**
  - figure → siluet
  - shadowy → karanlık / gizli saklı
  - grocery → market ürünleri
  - match → yakışmak
  - rival → boy ölçüşmek
  - late (dönem sonu) → sonlarına doğru
  - bureaucracy (yetkililer) → bürokratlar
- **Fiil tanımlarının hepsi "to" ile başlıyor** (head, plant, steal yeniden yazıldı).
- **Export'ta birincil karşılığı değişenler:** head "leader" → yönetici, join "meet" → buluşmak.

## Yeni sorun: bazı karşılıklar sadece örnek cümleye uyuyor (176'da yaklaşık 5)

| Kelime / anlam | Örnek cümle | Pilot 6 karşılığı | Doğrusu |
|---|---|---|---|
| cease "stop_happening" | "The rain ceased" | dinmek (iki model de) | sona ermek / durmak |
| band "strip_ring" | "a silver band around her finger" | yüzük (hakem) | şerit / halka |
| collapse "fold_together" | — | katlayıp düzleştirmek (hakem; açıklama) | katlamak |
| deeply "very_much" | — | çok (hakem) | derinden / son derece |
| gamble "risky_action" | — | riske atmak | risk almak |

Ayrıca dar ama kabul edilebilir olanlar: band "range" → ücret kademesi, isle → küçük ada.

Hakem 4 vakanın 4'ünde dar ya da uzun seçeneği seçti; DeepSeek'in genel önerisi daha iyiydi.

Alternatiflerde yazım varyantları vardı: siluet/silüet, mahkum etmek/mahkûm etmek.

## Pilot 7 düzeltmeleri (karar 42–43)

1. **`translate.v3`, `translate_check.v4`, `translate_arbiter.v3`:**
   - Önce anlamın genel karşılığı, sonra örnek cümleye uyum.
   - Karşılık sözlük tipi olmalı (1–3 kelime, açıklama değil). İkisi de doğruysa kısa ve genel olan kazanır.
   - Prompt'taki hata örnekleri pilot listesi dışından seçildi (wash, flatten, strap); pilot ölçümü şişmesin diye.
2. **Yazım varyantı alternatif sayılmaz:** şapka atılınca eşitse ya da 5+ harfli ve tek harf farklıysa düşer.
