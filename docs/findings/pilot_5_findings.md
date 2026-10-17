# Pilot 5 (aynı 92 kelime) — 2026-10-11

Kurulum:
- Prompt'lar: `senses_propose.v5` (tr/de/es/fr parmak izi), `senses_vote.v4`.
- Parmak izi kuralı: 4 dilin 3'ü aynıysa birleştir; birleştirme oylamadan SONRA yapılıyor.
- Ek kontroller: ABD yazımı, kardeş anlamlarda benzer metin, tanımda son nokta.

## Sonuçlar

| Ölçüt | Pilot 4 | Pilot 5 |
|---|---|---|
| Genel uyuşma (eşik %85) | %92,6 | %91,9 — GEÇTİ |
| keep uyuşması | %89,3 | %83,7 |
| CEFR ±1 seviye | %97,4 | %96,8 |
| Çeviri karşılıklı kabul | %92,8 | %94,8 |
| Tanım/örnek ilk denetimde | %85,0 | %87,2 |
| Onaylı anlam / kelime | 167 / 87 | 172 / 87 |
| Kelime başına anlam | 1,92 | 1,98 |
| Aynı kelimede aynı TR karşılıklı grup | 6 | 7 |
| İnceleme kuyruğu | 0 | 0 |
| Maliyet (bu çalıştırma) | $0,132 | $0,130 |
| Ele veren ipucu | — | 5 (banka, banner, derbi, maç, türbülans; işaretli) |

Pilot 4 sorunları:
- **Düzeldi:**
  - derby'nin local_match anlamı geri geldi.
  - band'ın üç anlamı ayrı.
  - sorry'nin örnekleri farklı.
  - İngiliz yazımı sıfır.
- **Kısmen:** tanımlarda son nokta yok, ama 3 fiil tanımı "to" olmadan başlıyor (head, plant, steal).

## 50 anlamlık elle kontrol

47/50 doğru (%94). 3 hatanın üçü de çeviride:

- figure "person_shape": "vücut şekli", ama örnek cümle "A tall figure stood at the door" (siluet). Özet popup'ında uyuşmuyor.
- grocery "food_items": "bakkaliye" eskimiş; "market alışverişi / gıda ürünleri" olmalı.
- shadowy "mysterious_vague": "gizemli", ama örnek "shadowy deals" (karanlık / şaibeli).

Küçük notlar: bank (fiil) "yatırmak" yalın, band "aralık" (dilim daha doğal), rival (fiil) "yarışmak" (boy ölçüşmek daha iyi).

## Tüm veritabanı taraması (172 anlam)

- **match "go_well_with": "uyum sağlamak" yanlış.** Örnek "These blue shoes match your new jacket"; doğrusu "uymak / yakışmak".
- **Yanlış birleşmeler.** Almanca, İspanyolca ve Fransızca iki anlam için aynı kelimeyi kullanıyor, Türkçe ayırıyor:
  - free "müsait" ile "özgür" birleşti; A1 seviyesindeki "Are you free tonight?" anlamı kayboldu.
  - initiative "girişim" ile "inisiyatif" birleşti.
- **Anlam sınırında eşitlik:** right "exactly" (A2, "right now") düştü, "suitable" (B1) kaldı. İkisinin commonness değeri aynıydı.
- **Kardeş anlamlarda aynı birincil karşılık:** head (baş ×2), face (yüz ×2), compete (yarışmak ×2), join, late, target, bureaucracy.
- **CEFR kaynağı izliyor** (widely A2, turbulence B1). Bu bilinçli bir karar; CEFR-J esas alınıyor.

## Pilot 6 düzeltmeleri (karar 36–41)

1. Parmak izi birleştirmesinde ana dil (tr) her zaman ortak olmalı.
   - Önbellekten (API'siz) tekrar oynatıldı: free 4 anlam, initiative 2 anlam, right "exactly" geri geldi.
   - derby, chicken ve needle yine birleşiyor.
   - Toplam 176 anlam.
2. `max_senses` sınırında eşitlik olursa düşük CEFR kalır.
3. Fiil tanımı "to" ile başlamalı (deterministik kontrol, `en.yaml → definition.verb_prefix`).
4. Çeviri artık örnek cümleden sonra yapılıyor ve o cümleyi görüyor.
   - `translate.v2` / `translate_check.v3` / `translate_arbiter.v2` diğer anlamları da görür.
   - Alternatif karşılık sadece iki model de önerdiyse tutulur.
5. Export, kardeş anlamlara mümkünse farklı birincil karşılık veriyor (doğrulanmış alternatiften).
   - Pilot 5 verisiyle 3 değişiklik: head yönetici, face ön yüz, compete rekabet etmek.
   - (Sonradan kapatıldı: karar 47.)
