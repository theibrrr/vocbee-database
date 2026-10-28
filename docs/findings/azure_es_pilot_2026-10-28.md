# ES pilotu: Azure GPT-6.1 Sol ile İspanyolca anlam ve karşılık incelemesi (2026-10-28)

Kullanıcı: "Şimdi ES pilotunu başlat." Yöntem karar 82: Sol medium, v3 + v3 doğrulama, flex.

## Örnek

- Klasör `review_work_azure_es_pilot/` (git dışında), güncel `dist/content.db`.
- **ES anlamları:** 100 rastgele ES kelimesinin bütün aktif anlamları, 148 anlam, 6 parti.
  - Kural dosyası `tools/review/RULES_es.md`.
  - İncelenenler: tanım, örnek, cinsiyet, CEFR, EN/TR/DE karşılıkları, anlamın çıkarılması, oyuna uygunluk.
  - ES kelimelerinin FR karşılıkları FR kurallarıyla ayrıca incelenecek.
- **ES karşılıkları:** EN-ES 100, TR-ES 50, DE-ES 50 rastgele anlam. Kural dosyası `RULES_translation_es.md`.
- **Maliyet:** $0,155 (flex, inceleme ve doğrulama); hata yok.

## Sonuç

| | Kayıt | Sol önerisi | Doğrulama kabul | Claude veto |
|---|---|---|---|---|
| ES anlamları | 148 | 15 (%10) | 14 (+1 düzeltme) | 2 |
| EN/TR/DE → ES | 200 | 9 (%4,5) | 9 | 1 |

**Sol'un bulduğu gerçek sorunlar** (Claude'un kendi okuması bunların çoğunu kaçırmıştı):
- sur tanımı "hacia donde está el ecuador": yalnızca kuzey yarımkürede doğru.
- marisco tanımı yalnızca kabukluları anlatıyordu (karidesi dışarıda bırakıyordu); EN `seafood` ve TR `deniz mahsulleri` balığı da kapsıyor.
- oxidar (oksitlenme) tanımı paslanmayla karışmıştı; TR alternatifi `paslanmak` silindi.
- amargar tanımı acılığı anlatmıyordu.
- colaborar TR `işbirliği` → `iş birliği` (TDK).
- secretario (bakan) DE `Staatssekretär` silindi.
- Karşılıklarda: catch (hastalık kapmak) `enfermar` → `contraer / contagiarse`, Fichte'nin alternatifi `abeto` (köknar) silindi, harabe'nin alternatifi `restos` silindi.

**Claude'un vetoları (3):**
- intoxicación EN `food poisoning` silinmiş, oysa örnek bir restoran (DE'deki kalıp: örneğe uyan karşılık silinmesin).
- artillería TR `topçu` → `topçu silahları`: zevk.
- banner ES `banner` → `báner`: RAE uyarlaması, ama yaygın olan `banner`.

**Sol'un kaçırdıkları** (Claude'un okuması):
- **creyente DE `Gläubiger`:** Almancada asıl anlamı "alacaklı"; inanan kişi `Gläubige`. Kaba anlam hatası, Sol iki geçişte de görmedi.
- **artista cinsiyet `f` (iki anlamda):** Karar 81'in kuralı (iki cinsli isimler `m`) `RULES_es.md`'de yazılı değil; model bunu bilemez.
- barón DE alternatifi `Machtgröße` gerçek bir kelime değil.
- piscina DE `Schwimmbad` (örnek otel havuzu: `Pool` / `Schwimmbecken`).

## Değerlendirme

- **ES anlam incelemesinde Sol işe yarıyor:** tanım ve örnekte Claude'un kaçırdığı ince sorunları buluyor. Karşılıklarda DE'deki kadar temiz.
- **İsabet ~%88** (24 kabulün 3'ü veto). Örneğe uyan karşılığı silme kalıbı burada da var.
- **Yakalama:** Bir kaba anlam hatası kaçtı (creyente). DE'deki %5 denetim ES'de de şart.
- **Öneri oranı:** ES anlamlarında %10, karşılıklarda %4,5. Tam ES için ~1.350 + ~1.700 öneri, yani DE'nin ~7 katı. Claude'un son kontrolü buna göre büyür.
- **Tam ES tahmini (flex, gerçek pilot maliyetinden):**
  - anlamlar 13.384 × $0,00057 ≈ $7,6;
  - karşılıklar 37.423 × $0,00033 ≈ $12,3;
  - toplam ~$20, aralık $18–28.
- **Başlamadan önce:**
  1. `RULES_es.md`'ye karar 81'in cinsiyet kuralı (iki cinsli isimler `m`).
  2. v3'e genel ilke: "örnek cümle gerçek bir kullanımdır; ona uyan doğru bir karşılığı silme".

## v4 ile yeniden ölçüm (karar 84)

Değişen iki şey var: `RULES_es.md`'ye iki cinsli isimler kuralı ve talimat v4. v4'ün iki ilkesi: örneğe uyan karşılık silinmez; ilk anlamı başka olan karşılık hatadır.

- **DE 103 etiketli kayıt** (v4 + v4 doğrulama): anlam hatası 14/25 (v3 ile aynı), gerçek yanlış alarm 1 → 0.
- **ES pilotu, yeni yakalananlar:**
  - creyente DE `Gläubiger` → `gläubige Person` (son kontrolde `Gläubige` yapılmalı);
  - artista'nın iki anlamında cinsiyet `m`;
  - sufrir TR `çekmek` → `acı çekmek`, `uğramak` → `maruz kalmak`;
  - cobro EN alternatifi `payment` silindi;
  - macizo EN alternatifi `mountain range` silindi.
- **Artık yapılmayan yanlış öneri:** intoxicación `food poisoning`.
- **Hâlâ kaçanlar:** barón `Machtgröße`, piscina `Schwimmbad`.
- **Zevk düzeyinde kalanlar:** báner, topçu silahları.
- **Maliyet:** $0,24 (iki set birlikte).
