# Pilot 3 (v2 tasarım, aynı 92 kelime) — 2026-10-11

Kurulum:
- Prompt'lar: `senses_propose.v3`, `senses_vote.v3`, `senses_merge.v2`, `content_generate.v2`, `content_audit.v2`, `content_arbiter.v2`; çeviri prompt'ları aynı.
- Modeller: `deepseek-flash`, `gpt-6-luna`; hakem `gpt-6-luna`, `reasoning_effort=high`.
- Birim artık kelime (yazılış). Kelime başına en fazla 4 anlam.

## Sonuçlar

| Ölçüt | Pilot 2 | Pilot 3 |
|---|---|---|
| Genel uyuşma (eşik %85) | %93,7 | %93,3 — GEÇTİ |
| CEFR ±1 seviye | %97,5 | %97,4 |
| keep | %90,6 | %93,5 |
| Çeviri karşılıklı kabul | %89,4 | %89,4 |
| Tanım/örnek ilk denetimde geçti | %93,7 | %87,4 |
| Onaylı anlam | 207 (88 kelime) | 198 (87 kelime) |
| 5+ anlamlı kelime | 4 (right 9, light 8) | 0 |
| Aynı kelimede aynı TR karşılıklı grup | 22 grup / 49 anlam | 18 grup / 37 anlam |
| Maliyet | $0,127 / 100 lexeme | $0,140 / 92 kelime |

- **Maliyet:** Kelime başına $0,0015. Tam İngilizce (7.003 kelime) için ~$10,6.
- **Tanım/örnek düşüşünün sebebi:** Yeni `example_gives_context` kontrolü (22 başarısız denetim). Yeniden üretimle çoğu düzeldi; hakem %5, inceleme kuyruğu 1.
- **content.db:** 196 anlam dışa aktarıldı (2'si incelemede). Bütünlük kontrolü OK. 196/196 anlamda boşluklu cümle üretildi.
- **Aynı kök kontrolü:** Sadece 4 kez tetiklendi; 1 yanlış alarm (closet → closed).
- **gives_away:** 6 karşılık işaretlendi (banka, derbi, maç, istatistik…).

## Sorunlar

1. **Yakın tekrarlar hâlâ var.** Prompt'taki "karşılık değişmiyorsa bölme" kuralı modellerce uygulanmıyor.
   - needle (iğne ×2; prompt'taki örneğin ta kendisi), early (zarf + sıfat "erken"), free (sıfat + zarf "ücretsiz"), dot, target, verbally, head (baş ×3), join, late…
   - Kelime başına anlam neredeyse aynı: 2,28 (pilot 2'de 2,35). 16 kelime 4 anlama ulaştı. Prompt'taki 4 anlamlı "light" örneği muhtemelen modelleri yukarı çekti.
2. **Niş ikincil anlamlar:** pulse = baklagil, needle = çam iğnesi, pill = doğum kontrol hapı, band = aralık, pipeline = proje havuzu, plug = reklamını yapmak.
3. **Phrasal sızıntısı:** bank = rely_on ("banking on").
4. **İnceleme kuyruğu (2):**
   - confirmation / religious_ceremony (pilot 2'deki ile aynı)
   - sorry / sympathetic çevirisi parantezli açıklama ("üzülen (birinin durumu için)")
5. **Küçük ipucu sorunları:**
   - mail örneğinde "email" kelimesi boşluklu cümlede cevabı ele veriyor.
   - türbülans, inisiyatif, istatistikler `gives_away` eşiğinin (0,75) hemen altında kaldı. 0,70 önerildi.

## Önerilen düzeltmeler (kullanıcı onayı bekliyor)

- **Çeviri parmak izi (deterministik):** Öneri aşamasında her anlam için tr/de/es tek kelime karşılık istenir. Aynı kelimenin iki anlamı 3 dilin en az 2'sinde aynı karşılığı alıyorsa kod birleştirir (oylamadan önce, ek çağrı yok).
  - needle, early, free, dot, target, verbally, expression, late… birleşir.
  - bank, light, right ayrı kalır.
  - chicken (tavuk / Huhn–Hähnchen / gallina–pollo) ayrı kalır.
- **Prompt örneği:** 4 anlamlı örnek yerine 2 anlamlı örnek. Oylamada ikincil anlamlar için daha sıkı "keep" ve phrasal örnekleri (bank on, figure out).
- **Export:** `gives_away` eşiği 0,70. Boşluklu cümlede cevabı içeren başka kelime (email) varsa `gives_away=1`.
