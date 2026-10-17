# Pilot 2 (aynı 100 lexeme, v2 prompt'lar) — 2026-09-26

Kurulum:
- Prompt'lar: `senses_propose.v2`, `senses_vote.v2`, `translate_check.v2`.
- Modeller: deepseek-flash, gpt-6-luna; hakem gpt-6-luna, `reasoning_effort=high`.

## Sonuçlar
- **Genel uyuşma %93.7, %85 eşiğini GEÇTİ.** Pilot 1 aynı ölçüyle yaklaşık %88'di.

| Ölçüt | Pilot 1 | Pilot 2 |
|---|---|---|
| CEFR tam eşleşme | %61 | %75 |
| CEFR ±1 seviye | — | %97.5 |
| Çeviri birebir aynı | %65 | %68 |
| Çeviri karşılıklı kabul | — | %89.4 |
| keep | — | %90.6 |
| game_eligible | — | %98 |
| İlk denetimde geçen tanım/örnek | — | %93.7 |
| 3 sense'li lexeme | 48 | 38 |
| Onaylı sense | 217 | 207 |
| cefr_disputed | 79 | 44 |

- **Maliyet:** Pilot 2 tek başına $0.127 tuttu (DeepSeek $0.047, OpenAI $0.069, hakem $0.011). 10.000 lexeme için ~$13; pilot 1'de bu ~$32 idi.
- Raporda görünen $0.44, iki pilotun toplamıdır. Rapor artık son çalıştırmanın maliyetini ayrıca gösteriyor (`runs` tablosu).
- **Hakem yanlılığı:** Çeviri hakemi 30 kararın 21'inde OpenAI'nin, 4'ünde DeepSeek'in karşılığını seçti, 5'inde yeni bir karşılık yazdı. `gpt-6-sol` da pilot 1'de benzer davranmıştı (16 / 5 / 7), yani eğilim büyük ölçüde gerçek kalite farkından geliyor. Sense hakemi dengeli: keep kararlarında 12 OpenAI'ye, 10 DeepSeek'e uydu.

## Kalan sorunlar
- `uyușmak` (Rumence ș harfi) alternatif olarak girmişti. Çözüm: çeviriler için dil alfabesi kontrolü eklendi (tr: artı âîû harfleri).
- Hâlâ sızan bileşik ve niş sense'ler var: bank → stored_supply ("food bank"), light → flame_for_cigarette.
- İnceleme kuyruğunda 1 kayıt var: confirmation, "religious_ceremony" sense'i. Denetim dini içerik gerekçesiyle geçirmedi. Karar kullanıcıda.
- Sıradaki adım: kullanıcının 50 sense'lik CSV'yi elle kontrol etmesi (brief'e göre kabul şartı).
