# FR pilotu: Azure GPT-6.1 Sol v4 ile Fransızca anlam ve karşılık incelemesi (2026-10-28)

Kullanıcı: "FR için de bu pilot testleri yapalım ve full run için ne gerektiğini tespit edelim." Gece planı A (karar 85).

## Kurulum

- Yeni kurallar: `tools/review/RULES_fr.md` (FR anlamları, ana diller EN/TR/DE/ES) ve `RULES_translation_fr.md` (Fransızca ana dil). Yapı `RULES_es.md` ile aynı.
- Kural örnekleri (journaliste, livre/poste, lapin, actuel, librairie…) pilot örnekleminin dışında tutuldu.
- **Örnek:** 100 rastgele FR kelimesi → 147 anlam (7 parti); EN/TR/DE/ES → FR 50'şer (200). Klasör `review_work_azure_fr_pilot/`.
- `tools/review/azure_night.py` ile flex'te çalıştı: 2 dk, $0,16, hata yok.

## Sonuç

| | Kayıt | Sol önerisi | Doğrulama kabul | Claude kararı |
|---|---|---|---|---|
| FR anlamları | 147 | 27 (%18) | 23 | 1 ret kararını bozdum (remontée teleferik örneği) |
| X → FR | 200 | 7 (%3,5) | 4 | hepsi uygun |

**Claude'un da bulduğu, Sol'un yakaladığı:**
- même (aynı) sözcük türü `adverb` → `adjective`;
- funèbre DE alternatifi `traurig` (üzgün) silindi;
- chanceux DE `glücklich` (önce "mutlu" diye okunur) → `vom Glück begünstigt` (v4'ün yanıltıcı karşılık ilkesi);
- remontée'nin neredeyse aynı iki anlamından biri çıkarıldı.

**Sol'un bulduğu, Claude'un kaçırdığı:**
- Tanımda aynı kökten kelime: raviver tanımında `vif`, découpage tanımında `couper`.
- Kural gereği çıkarılan anlamlar:
  - hôtesse (ev sahibesi) = `hôte`'un dişil biçimi;
  - stationnement (park yeri) = Kanada kullanımı;
  - vers l'ouest = sözlük maddesi değil.
- Karşılıklar ve yazım: numérique (alan) EN/DE/ES karşılıkları, éolienne ES `molino de viento` (yel değirmeni), TR `rüzgâr` yazımı, corrompre TR `ayartmak`, sopar FR `souper`.

**Kaçanlar (küçük):** découpage ES alternatifi `cortado` (kahve), express ES alternatifi `exprés`.

**Doğrulamanın yanlış reddi (1):** remontée (teleferik) örneği "aşağı inmek için teleferiğe bindik" diyordu; inceleyicinin önerdiği örnek doğruydu. Son kontrolde ret kaldırılır.

## Değerlendirme

- FR, Sol + v4 için hazır. Kural dosyaları işini görüyor; ES ve DE'deki kalıp sorunları burada çıkmadı.
- **Öneri oranı FR anlamlarında yüksek (%18):** tanımlarda aynı kökten kelime, cinsiyet ve anlam çıkarma kuralları ES'den daha çok iş buluyor.
  - Tam FR'de ~2.200 anlam önerisi ve ~1.800 karşılık önerisi bekleniyor. Claude son kontrolü ~1,5 pencere.
- **Tam FR tahmini (flex):** anlamlar 12.411 × $0,00071 ≈ $8,8; karşılıklar 50.723 × $0,00026 ≈ $13,4. Toplam ~$22, aralık $20–31.
- **Partiler hazır:** `review_work_azure_fr/` (fr 505, en 555, tr 498, de 469, es 542; toplam 2.569).
