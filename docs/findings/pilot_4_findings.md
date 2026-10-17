# Pilot 4 (çeviri parmak izi, aynı 92 kelime) — 2026-10-11

Kurulum:
- Prompt'lar: `senses_propose.v4` (tr/de/es parmak izi, 2 anlamlı örnek) ve `senses_vote.v4` (sıkı keep).
- Parmak izi kuralı: 3 dilin 2'si aynıysa birleştir; birleştirme oylamadan ÖNCE yapıldı.
- Ek kontroller: örnek cümlede cevabı ele veren kelime (email/mail) ve `gives_away` eşiği 0,70.

## Sonuçlar

| Ölçüt | Pilot 3 | Pilot 4 |
|---|---|---|
| Genel uyuşma (eşik %85) | %93,3 | %92,6 — GEÇTİ |
| keep uyuşması | %93,5 | %89,3 (oylama sıkılaştı; hakem 18 → 23) |
| CEFR ±1 seviye | %97,4 | %97,4 |
| Çeviri karşılıklı kabul | %89,4 | %92,8 |
| Tanım/örnek ilk denetimde | %87,4 | %85,0 |
| Onaylı anlam | 198 | 167 |
| Kelime başına anlam | 2,28 | 1,92 (1: 38, 2: 30, 3: 7, 4: 12) |
| Aynı kelimede aynı TR karşılıklı grup | 18 | 6 |
| Parmak iziyle birleştirilen aday | — | 21 |
| İnceleme kuyruğu | 2 | 0 |
| Maliyet (bu çalıştırma) | $0,140 | $0,132 |

- Niş anlamlar elendi: pulse = baklagil, pill = doğum kontrol, plug = reklam, pipeline = proje havuzu, bank = rely on.
- needle tek anlam oldu (iğne) ve ibre ayrı kaldı. early, free, late, statistics, poorly de birleşti.

## Sorunlar → pilot 5 düzeltmeleri

1. **derby tamamen kayboldu (hata).**
   - Sebep: birleştirme oylamadan önce yapılıyordu. local_match, horse_race'e katıldı; horse_race oylamada atılınca kelimenin hiç anlamı kalmadı.
   - Düzeltme: birleştirme oylamadan SONRA ve sadece onaylı adaylar arasında yapılıyor; en yaygın olan tutuluyor.
2. **band (şerit) yanlışlıkla band (müzik) ile birleşti.**
   - Sebep: Almanca "Band" ve İspanyolca "banda" iki anlamı da karşılıyor.
   - Düzeltme: `senses_propose.v5` ile Fransızca eklendi; eşik 4 dilin 3'ü.
3. **sorry'nin iki anlamı neredeyse aynı örnek cümleyi aldı** ("I am sorry for breaking your cup." / "... yesterday.").
   - Düzeltme: kardeş anlamların tanım ve örnekleri arasında kelime örtüşmesi ≥ 0,6 ise yeniden yazdırılıyor.
   - Ölçüm: pilot 4'te gerçek kardeş çiftleri ≤ 0,40, bu çift 0,88.
4. **İngiliz yazımı (6 metin):** organisation ×3, colour, recognised, neighbours. Lemma kararı ABD yazımı olduğu için tutarsız.
   - Düzeltme: `languages/en.yaml → spelling` (kelime, kök ve -ise kökleri) ile deterministik kontrol ve geri bildirimle yeniden üretim. realism, criticism, specialist, analysis gibi kelimeler dokunulmaz.
5. **Tanım biçimi:** "Much better than others; ... impressive." (büyük harf + nokta).
   - Düzeltme: export sırasında son nokta atılıyor. İlk kelime sıradan bir kelimeyse (kelime listesinde varsa) küçük harfe çevriliyor.
6. **Kalan 6 aynı-karşılık grubu:** bureaucracy, compete, head, provincial, target, unfamiliar. Parmak izleri farklıydı (öneri aşamasında modeller farklı kelime verdi), çeviri aşamasında aynı Türkçeye düştü. Kabul edilebilir.
