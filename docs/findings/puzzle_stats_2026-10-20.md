# Bulmaca istatistikleri: DE, EN, TR × kurallar (2026-10-20)

Rakamlar `dist/content.db` 2.1.0-dev üzerinden, API kullanmadan ve deterministik üretimle çıkarıldı (tohum 42). Repoya bulmaca yazılmadı.

## Senaryolar

- **Şimdi:** dondurulmuş `data/puzzles/en.json` ve `tr.json` (content.db'deki hâli). Eski kurallarla üretildi:
  - çark 5–7 harf;
  - bir kelime seviye başına en fazla 3 bulmacada;
  - komşu seviyeden ödünç %15;
  - 6–7 harflik çarkta en az 5 kelime.
- **Yeni-7:** karar 70 kuralları, ama çark en fazla 7 harf. Yeni kurallar:
  - bir kelime seviye başına en fazla 5 bulmacada;
  - ödünç %25 (C1'de alttan %50);
  - bulmaca başına en az 4 kelime;
  - C1'de en az 1 C1 kelimesi.
- **Yeni-9:** karar 70'in son hâli (`config.yaml`): yeni kurallar ve her seviyede çark 9 harfe kadar.
- **EN/TR uzun kelimeler:** 8–9 harfli kelimelerin oyuna uygunluğu yalnızca bir kopya üzerinde, modellerin oyuyla açıldı (EN 2.750, TR 1.516 anlam). Bu, `tools/refresh_game_length.py` çalıştırılınca olacağın aynısı. DE'de bu adım zaten uygulandı.

Bulmacalar **hedef dile** göre üretilir ve öğrencinin ana dilinden bağımsızdır:
- Almanca öğrenen Türk de İngiliz de aynı DE bulmacalarını çözer; değişen yalnızca ipuçları ve özetin dili.
- TR bulmacaları (Türkçe öğrenen için) EN ve DE ana dilliler için aynıdır.
- EN bulmacaları da TR ve DE ana dilliler için aynıdır.

## Seviye başına bulmaca sayısı

| Hedef dil | Senaryo | A1 | A2 | B1 | B2 | C1 | Toplam |
|---|---|---|---|---|---|---|---|
| **DE** | Yeni-7 | 158 | 442 | 526 | 328 | 98 | 1.552 |
| **DE** | **Yeni-9 (seçilen)** | **216** | **691** | **1.096** | **706** | **180** | **2.889** |
| **EN** | Şimdi | 137 | 315 | 446 | 277 | 52 | 1.227 |
| **EN** | Yeni-7 | 251 | 617 | 1.001 | 878 | 266 | 3.013 |
| **EN** | Yeni-9 | 285 | 774 | 1.414 | 1.277 | 412 | 4.162 |
| **TR** | Şimdi | 134 | 426 | 606 | 399 | 49 | 1.614 |
| **TR** | Yeni-7 | 247 | 778 | 1.192 | 860 | 261 | 3.338 |
| **TR** | Yeni-9 | 276 | 940 | 1.335 | 1.115 | 333 | 3.999 |

DE'nin "şimdi"si yok: `de.json` eski kurallarla üretilmiş geçici bir dosya (676 bulmaca), son üretim henüz yapılmadı.

## Bulmaca başına ortalama kelime

| Hedef dil | Senaryo | A1 | A2 | B1 | B2 | C1 |
|---|---|---|---|---|---|---|
| DE | Yeni-9 | 5,9 | 6,3 | 6,1 | 6,0 | 5,3 |
| EN | Şimdi | 6,0 | 6,4 | 6,4 | 6,6 | 6,0 |
| EN | Yeni-9 | 6,0 | 6,4 | 6,3 | 6,4 | 5,6 |
| TR | Şimdi | 5,8 | 6,2 | 6,3 | 6,6 | 6,1 |
| TR | Yeni-9 | 5,8 | 6,2 | 6,4 | 6,3 | 5,6 |

Yeni-7'de ortalama 4,9–6,0 kelimeye iniyor, çünkü 4 kelimelik küçük bulmacalar çoğalıyor. 9 harfe çıkınca ortalama eski seviyesine dönüyor.

## Çark boyu dağılımı (Yeni-9; 5 / 6 / 7 / 8 / 9 harf)

| Seviye | DE | EN | TR |
|---|---|---|---|
| A1 | 5 / 13 / 51 / 60 / 87 | 20 / 62 / 74 / 64 / 65 | 32 / 52 / 75 / 67 / 50 |
| A2 | 3 / 41 / 136 / 209 / 302 | 32 / 144 / 225 / 194 / 179 | 88 / 199 / 271 / 249 / 133 |
| B1 | 2 / 22 / 150 / 365 / 557 | 28 / 160 / 350 / 455 / 421 | 109 / 311 / 402 / 329 / 184 |
| B2 | 0 / 12 / 83 / 228 / 383 | 12 / 118 / 287 / 417 / 443 | 38 / 224 / 343 / 322 / 188 |
| C1 | 0 / 6 / 18 / 53 / 103 | 6 / 45 / 98 / 119 / 144 | 16 / 69 / 86 / 101 / 61 |

DE'de 8–9 harflik çark çoğunlukta (bileşik kelimeler). TR'de çark boyları daha dengeli; fiiller kök hâliyle yazıldığı için kelimeler kısa (gelmek → GEL).

## Kelime sayısı dağılımı (Yeni-9; 4 / 5 / 6 / 7 / 8 kelimelik bulmaca)

| Seviye | DE | EN | TR |
|---|---|---|---|
| A1 | 70 / 35 / 24 / 16 / 71 | 86 / 48 / 29 / 16 / 106 | 84 / 63 / 32 / 22 / 75 |
| A2 | 129 / 137 / 96 / 72 / 257 | 121 / 125 / 126 / 111 / 291 | 188 / 177 / 132 / 125 / 318 |
| B1 | 237 / 215 / 177 / 129 / 338 | 250 / 258 / 206 / 177 / 523 | 246 / 209 / 179 / 179 / 522 |
| B2 | 161 / 161 / 117 / 70 / 197 | 187 / 241 / 195 / 164 / 490 | 197 / 199 / 178 / 142 / 399 |
| C1 | 73 / 50 / 22 / 6 / 29 | 132 / 106 / 50 / 32 / 92 | 139 / 59 / 31 / 19 / 85 |

## Hedef kelime kapsamı (oyuna uygun anlamların yüzde kaçı ızgarada)

| Hedef dil | Senaryo | A1 | A2 | B1 | B2 | C1 |
|---|---|---|---|---|---|---|
| DE | Yeni-7 | %47 | %45 | %37 | %27 | %17 |
| DE | Yeni-9 | %74 | %83 | %80 | %66 | %56 |
| EN | Şimdi (payda: ≤ 7 harfli anlamlar) | %44 | %49 | %42 | %32 | %19 |
| EN | Yeni-9 | %84 | %92 | %93 | %87 | %77 |
| TR | Şimdi (payda: ≤ 7 harfli anlamlar) | %40 | %52 | %55 | %45 | %19 |
| TR | Yeni-9 | %77 | %88 | %90 | %83 | %64 |

Yeni-7 ve Yeni-9'da payda 9 harfe kadar bütün oyuna uygun anlamlardır. Izgaraya girmeyen anlamlar eşleştirme turlarında öğretilir.

## Oyuna uygun anlam havuzu (≤ 7 harf / 8–9 harf)

| Seviye | DE | EN | TR |
|---|---|---|---|
| A1 | 711 / 120 | 949 / 96 | 1.015 / 75 |
| A2 | 1.220 / 549 | 1.682 / 296 | 2.073 / 332 |
| B1 | 1.599 / 1.150 | 2.656 / 833 | 2.833 / 428 |
| B2 | 1.208 / 1.122 | 2.627 / 1.123 | 2.523 / 470 |
| C1 | 250 / 279 | 676 / 402 | 654 / 211 |

## Sonuç

- **Kural değişikliği tek başına bulmaca sayısını yaklaşık 2,5 katına çıkarıyor** (EN 1.227 → 3.013, TR 1.614 → 3.338; çark hâlâ 7 harf).
  - En büyük etkiler: kelimenin seviye başına 5 bulmacada kullanılabilmesi, %25 ödünç ve bulmaca başına en az 4 kelime.
- **9 harf ayrıca ekliyor:** EN'de %38, TR'de %20, DE'de %86. Almanca'nın en çok kazanmasının sebebi uzun bileşik kelimeler.
- **EN ve TR'yi yeni kurallarla üretmek** mevcut dondurulmuş bulmacaların ID'lerini değiştirir: `puzzles --force --lang en,tr`. Uygulamada kayıtlı ilerleme varsa eşleşmez.
  - Gerekli adımlar: `refresh_game_length.py --target en|tr` → Claude düzeltmelerini yeniden uygulamak → export → puzzles.
