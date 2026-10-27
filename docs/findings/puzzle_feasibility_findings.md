# Bulmaca fizibilite testi (A1–B2), 2026-09-27

Kod ve raporlar `puzzle_investigate/` klasöründe: `report.md` (v1), `report_v2.md`, `report_v3.md` (bulmacalar), `report_v4.md` (ünite planı). Bu çalışma ESKİ veriyle (pilot öncesi, lemma bazlı) yapıldı; son veriyle tahmin `puzzle_estimate_2026-10-14.md`.

Ortak ayarlar:
- AI kullanılmadı.
- Her lemma tek sense sayıldı; seviyesi en düşük `source_cefr`.
- Tüm bulmacalar doğrulayıcıdan geçti.

## Kullanıcı kararları (2026-09-27)

1. **Tekrar sınırı seviye başına:** Bir kelime aynı seviyenin en fazla 3 bulmacasında grid kelimesi olabilir.
2. **%75/%25 kuralı kelime dağarcığı içindir, bulmaca başına değil.** (2026-10-11: karar 14 ile %15 + %15 ödünç oldu.)
3. **Eşleştirme oyunu:** Bulmacaya girmeyen kelimeler eşleştirme oyunuyla öğretilir. Sıra: bulmaca → eşleştirme(ler) → bulmaca…
4. **Görünme sayısı:** Her kelime kendi seviyesinde en az 3, en fazla 4 kez görünür. Bulmaca grid'i ve eşleştirme sayılır, bonus kelimeler sayılmaz.

## O tarihteki ünite planı (eski veri)

Sadece 3–7 harfli kelimelerle. Eşleştirmeler çoğunlukla 6 çift.

| Seviye | Kelime | Bulmaca | Eşleştirme (6 / 5 / 4 çiftlik) | Ünite |
|---|---|---|---|---|
| A1 | 777 | 199 | 251 (246 / 0 / 5) | 450 |
| A2 | 826 | 185 | 308 (304 / 1 / 3) | 493 |
| B1 | 1.135 | 267 | 421 (418 / 0 / 3) | 688 |
| B2 | 1.107 | 246 | 418 (412 / 1 / 5) | 664 |
| **Toplam** | **3.845** | **897** | **1.398** | **2.295** |

8+ ve 1–2 harfli kelimeler de eşleştirmeyle öğretilirse:
- Kelime sayısı 6.451'e, eşleştirme sayısı 2.701'e çıkıyor.
- B1–B2'de her bulmacadan sonra 3–5 eşleştirme geliyor. Bu, oyunun ritmini bozabilir; karar kullanıcıda.

## İnceleme notları (2026-09-27)

- Doğrulayıcı (`wabeely/puzzle/validator.py`) hâlâ eski bulmaca başına %75 kuralını uyguluyor; bulmaca aşamasıyla güncellenecek. Bulmaca başına en az 2 hedef kelime kuralı eklenecek.
- Bonus havuzu önerisi: blocklist'ten geçmiş, `game_eligible=1`, A1..(hedef+1) seviyesindeki lemmalar (C1/kısaltma gürültüsü olmasın).
- Sıra: önce tam üretim (bitti), sonra müfredat/üniteler, sonra bulmacalar.
- Yeni şema ihtiyacı: `units` / `unit_words` tabloları (report_v3 önerisi).

## Açık konular

- 8+ harfli kelimeler müfredata girecek mi?
- `game_blocklist`
- Aynı eşleştirmede Türkçe karşılıkların çakışmaması.
- Tekrar ve görünme sayıları sense bazında mı lemma bazında mı sayılacak?
