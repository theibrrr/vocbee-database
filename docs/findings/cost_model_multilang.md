# API maliyet modeli — çok dilli (TR, EN, DE, ES, FR [+IT]) — 2026-10-11

Ölçüm:
- 500 kelimelik ölçek testinin gerçek token sayıları; içerik v3 ve `translate.v3` ile.
- Fiyatlar config'deki gibi:
  - deepseek-flash: $0,30 giriş / $0,006 önbellekli giriş / $1,20 çıkış (1M token başına). İndirimli saatlerde yarı fiyat (hafta sonu ve hafta içi 01–04 ile 06–10 UTC dışı).
  - gpt-6-luna: $0,10 / $0,01 / $0,50 (1M token başına).

## Birim maliyetler

| Aşama | Birim | İndirimli saat | Yoğun saat |
|---|---|---|---|
| Anlam aşaması (hedef dile bağlı) | kelime başına | $0,00075 | $0,00102 |
| Tanım + örnek (hedef dile bağlı) | anlam başına | $0,00019 | $0,00026 |
| Çeviri (her ana dil için ayrı) | anlam × ana dil başına | $0,000145 | $0,00019 |

Varsayımlar:
- Hedef dil başına yaklaşık 7.000 kelime ve 11.700 anlam (EN'deki gibi kelime başına 1,77 anlam).
- İngilizce dışındaki hedef dillerde token çarpanı 1,2.

Gerçekleşen: EN→TR tam çalıştırma (pilotlar dahil) $10,99.

## 5 dil, her biri hem ana hem hedef (20 dil çifti)

| İş | İndirimli | Yoğun |
|---|---|---|
| EN hedef × 4 ana dil (TR, DE, ES, FR) | $14 | $19 |
| TR / DE / ES / FR hedef × 4 ana dil (her biri) | $17 | $23 |
| **Toplam 20 çift** | **≈ $83** | **≈ $111** |
| (İsteğe bağlı) örnek cümlelerin ana dile çevirisi | ≈ $27 | ≈ $36 |
| Önerilen bütçe (pilot ve doğrulama, olası bir tekrar dahil) | ≈ $150 | |

6 dil (+IT), 30 çift: ≈ $112 (indirimli) / ≈ $150 (yoğun).

## Kelime listesi yaklaşımı (öneri)

İngilizce CEFR listesini olduğu gibi çevirmek yerine kavram köprüsü + hedef dilin kendi sıklık listesi:

1. **Kavram köprüsü:** EN anlamları (kavramlar) ve seviyeleri zaten var. EN hedef × X ana dil çevirisi her anlamın X dilindeki karşılığını veriyor. Bu, X dili için seviyesi miras alınmış aday kelime listesi olur; ek maliyet yok.
2. **Dile özgü kelimeler:** X dilinin açık lisanslı sıklık listesinden, aday listede olmayan sık kelimeler eklenir. Örnek: dilbilgisi kelimeleri (FR y / en / chez / ça), dönüşlü fiiller, dile özgü günlük kelimeler.
3. **Seviye:** miras alınan seviye ile X dilindeki sıklık sırası birlikte ilk tahmini (anchor) verir. Anlam aşamasındaki iki modelin oyu son kararı verir.
4. **Tekilleştirme:** bir EN kelimesi X dilinde birkaç kelimeye ayrılabilir (know → savoir / connaître; bank → banque / rive), birkaç EN kelimesi de tek kelimede birleşebilir. Bu yüzden liste kavramdan değil, X dilindeki lemmadan kurulur ve aynı lemma birleştirilir.

Diller için ayrıca mühendislik işi gerekiyor (API maliyeti değil):
- `languages/<x>.yaml`: alfabe, büyük/küçük harf, yazım kuralları.
- Morfoloji: boşluklu cümle ve kelime ailesi kontrolleri için çekim biçimleri (DE / FR / ES / TR).
- DE / FR / ES isimleri için artikel ve cinsiyet (`senses.grammar`).
- Oyun uzunluğu: Almanca birleşik isimler 7 harfi aşar.

## Lisans notu

- CEFR-J sadece İngilizce.
- FLELex (Fransızca) ve ELELex (İspanyolca) ticari olmayan kullanım lisanslı; Profile Deutsch ticari. Bunlar kullanılmayacak.
- Sıklık listesinin lisansı seçilmeden önce doğrulanacak.
