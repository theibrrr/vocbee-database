# Pilotlar: TR 2, DE 1, ES 1, FR 1 — 2026-10-17

Kullanıcı onayıyla çalıştırıldı. Prompt'lar karar 62–64 (`senses_vote.v6` dahil). Pilot listeleri: `data/pilot/pilot_words_<dil>.txt` (90 kelime, seviye başına 18). Hepsi cumartesi, DeepSeek indirimliyken çalıştı.

## TR öncesi düzeltmeler (TR pilot 1 bulguları)

- **Aday listesi (TR):**
  - Sadece sıklıktan gelen ve Tatoeba'da ≥ %90 "etmek/olmak" ile geçen 66 kelime bileşik fiile çevrildi (empoze → empoze etmek, terk etmek, iptal etmek…). Köprü kelimeleri (yardım, kabul) isim olarak kaldı.
  - Ayrı yazımı listede olan yanlış bitişik yazımlar düştü (birgün, birşey, herşey). Geçerli bitişik yazımlar korundu (birtakım, binyıl).
- **`senses_vote.v6`:** türemiş başka bir kelimeye ait anlam tutulmaz. Örnek her dilde satış ~ satıcı; pilot listelerinde yok.
- **Kod:**
  - Pilot seçimi artık her çalıştırmada pilot dosyasından yeniden okunuyor. Önceden kayıtlı seçim kullanıldığı için pilot 2 eski "birgün/empoze"yi yeniden işledi; ~$0,01'lik israf.
  - `smoke` değişkenleri düzeltildi.

## Sonuçlar

| | TR pilot 2 | DE | ES | FR |
|---|---|---|---|---|
| Maliyet | $0,067 + $0,004 (önbellek 1.501) | $0,208 | $0,235 | $0,241 |
| Hata | 0 | 0 | 0 | 0 |
| Anlam / kelime | 138 / 89 (1,55) | 135 / 89 (1,52) | 144 / 88 (1,64) | 150 / 88 (1,70) |
| **Genel uyuşma** (eşik %85) | **%92,2** | **%94,4** | **%93,5** | **%92,7** |
| İlk denetim | %82,6 | %86,7 | %89,6 | %84,7 |
| CEFR ±1 | %96,3 | %99,2 | %99,2 | %99,2 |
| keep | %75,1 (v6 daha katı; hakem %25) | %89,3 | %87,8 | %87,8 |
| Çeviri kabul: en / tr | %98,5 / — | %97,8 / %93,3 | %97,2 / %89,6 | %92,7 / %90,0 |
| İnceleme kuyruğu | 3 | 1 | 2 | 5 |
| **Elle kontrol (50)** | **47/48** (2 yetim satır sayılmadı) | **48/50** | **48/50** | **50/50** |

- Türkçeye çeviri en zayıf halka: karşılıklı kabul %90–93. Claude incelemesinde TR çevirilerine öncelik verilmeli.
- EN pilot 5'te elle kontrol 47/50 idi; yeni hedefler aynı düzeyde ya da daha iyi.

### Hatalar

| Dil | Kelime | Sorun | Kaynak |
|---|---|---|---|
| TR | hat | "çizgi" anlamında A1 ve örnek doğal değil | anlam oylaması |
| DE | heute abend, in den ruhestand gehen | çok kelimeli ifadede isim küçük harfle (Abend, Ruhestand) | aday listesi (düzeltilecek) |
| ES | duro | eski 5 pesetalık sikke anlamı: tarihsel ve niş | anlam oylaması |
| ES | árabe | tanım dolambaçlı ("idioma de Egipto") | içerik |

- TR pilot 1'in hataları giderildi:
  - görüş "buluşma" anlamı artık eleniyor;
  - "bir gün" ve "empoze etmek" doğru lemma ile geldi.
- "gelmek" ("uymak") örneği ve "yoz" gloss'u aynı kaldı: içerik önbellekte, anlam değişmedi. Claude incelemesinde düzeltilecek.

## Maliyet ölçümü (gerçek)

| | DE | ES | FR |
|---|---|---|---|
| Kelime başına (4 ana dil) | $0,00231 | $0,00261 | $0,00268 |
| Anlam aşaması / içerik / çeviri | %32 / %21 / %47 | %31 / %18 / %51 | %30 / %19 / %51 |
| Çeviri, anlam × ana dil başına | $0,00018 | $0,00021 | $0,00020 |

DeepSeek payı ~%33. Yoğun saatte DeepSeek tarifesi iki kat olduğu için toplam ~%33 artar.

## Seviye yapısı deneyi (API yok)

Gerçek bulmaca üreteci, aday listelerinde (kelime başına bir anlam) farklı seviye şemalarıyla çalıştırıldı.

| Şema | TR | DE | EN |
|---|---|---|---|
| 5 seviye (A1–C1, karar 59 kuralları) | **1.433** | **580** | **1.393** |
| 3 seviye (A1+A2 / B1+B2 / C1) | 880 | 311 | 713 |
| 2 seviye (A / B+C) | 1.046 | 374 | 832 |
| 5 seviye, kelime seviye başına 4 kez (3 yerine) | 1.734 (+%21) | 685 (+%18) | — |
| 5 seviye + 4 harfli çark | 1.429 (etkisiz) | 577 | — |

- **Seviye birleştirmek bulmaca sayısını düşürüyor.** "Kelime seviye başına en fazla 3 bulmacada" ve "komşu seviyeden %15 ödünç" kuralları seviye başına uygulanıyor: seviye çoksa bir kelime daha çok yerde görünebiliyor.
- Bulmacaya giremeyen kelime eşleştirmeye gidiyor; yani az seviye eşleştirme payını artırır.
- Bulmaca sayısını artıran asıl ayar `puzzle.max_uses_per_level` (3 → 4: +%20).
- Seviye verisi (A1–C1) anlam aşamasında aynı çağrıda üretiliyor ve ek maliyeti yok. Uygulamanın kaç seviye göstereceği sonradan, API'siz değiştirilebilir: export + puzzles. Yalnız bulmaca ID'leri yayından önce dondurulmalı.
