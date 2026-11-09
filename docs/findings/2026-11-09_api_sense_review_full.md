# API anlam paketi incelemesi — tam koşu (2026-11-08/09, karar 119)

Bütün content.db (5 hedef dil, 66.783 anlam, her anlam 4 native karşılık/tanım/örnek ile) karar 118'deki
hatla tarandı: **Sol medium v5 ∪ Luna high v5**, flex. API yalnız işaretledi; işaretli her anlamı Claude okudu,
düzeltmeyi yazdı ve son kararı verdi. Aranan yalnız bariz hata: yanlış anlamlı karşılık, yanlış anlam veren
hedef/native metin, yanlış dil, cevabın tanımda geçmesi, paket içi tutarsızlık. Noktalama, artikel, POS, CEFR,
yazım, şapka, TDK, üslup ve drop_sense/headword/pos/cefr/gender/game_eligible kapsam dışı.

## Maliyet

- Tam koşu: **$22,11** (Sol + Luna, flex). Kayıtlı Azure toplamı ≈ $149,2 / $200.
- 3 Luna partisi content_filter ile engellendi (tr 175, es 101, fr 565); Sol bu partileri kapsadı.
- Ayrıca ES/TR metinlerinde Almanca parça taraması (ücretsiz, yerel): 17 parça, hepsi API'nin de işaretlediği anlamlarda.

## Sonuç

| Dil | Taranan | İşaretli | Düzeltilen | Değişmeyen | İşaret oranı |
|---|---:|---:|---:|---:|---:|
| EN | 14.649 | 343 | 140 | 203 | %2,3 |
| DE | 12.202 | 203 | 85 | 118 | %1,7 |
| TR | 12.745 | 240 | 136 | 104 | %1,9 |
| ES | 13.979 | 281 | 135 | 146 | %2,0 |
| FR | 13.208 | 293 | 159 | 134 | %2,2 |
| **Toplam** | **66.783** | **1.360** | **655** (%0,98) | **705** | **%2,0** |

İşaretleyen modele göre (anlam sayısı, düzeltilen):

| Kaynak | İşaretli | Düzeltilen | İsabet |
|---|---:|---:|---:|
| Yalnız Sol | 490 | 211 | %43 |
| Yalnız Luna | 525 | 230 | %44 |
| İkisi birden | 329 | 197 | %60 |
| İkisi + Almanca tarama | 17 | 17 | %100 |

İki model birbirini tamamlıyor: düzeltilen 655 anlamın 441'ini yalnız bir model yakaladı.

Ek olarak karar 116 %1 incelemesinden kalan 30 önerinin kabul edilen 12 anlamından 11'i (11 alan) bu tura katıldı
(`je:ever_at_any_time` bu turun kendi düzeltmesiyle örtüştüğü için ayrıca eklenmedi).

**Uygulanan:** 666 anlamda 1.017 içerik alanı + 932 native_ok onayı. Kopya DB'de gerçek apply-fixes ön kontrolü
666 hazır / 0 red; gerçek uygulamada da 1.017/1.017 "uygulandı", ret 0. Kontroller gevşetilmedi; takılan metinler
yeniden yazıldı, yazılamayan 3 küçük düzeltmeden vazgeçildi (TR "o" hedef kelime sızıntısı, ES "d’agrumes" apostrof,
DE "kennzeichnen").

## Bulunan hata türleri (örnekler)

- **Yanlış anlamlı karşılık/alternatif:** bedside → Bett; Spritze, Flüchtling, porro, pimentón; retraite → emekli maaşı
  (emeklilik olmalı); recruter → işe almak (askere/bünyeye almak); poitrine → chest (breast).
- **Başka dilden parça:** ES/TR tanım ve örneklerinde 17 Almanca parça (oder, schnell, alte…); "cabeza", "respuesta",
  "person", "heurtar".
- **Ters/yanlış anlam:** rahip → "rahibe"; alacaklı → "borç verilen"; nonante tanımı 99'u anlatıyordu.
- **Yanlış bilgi içeren örnek:** Mars "en yakın gezegen"; tavuğun bir sabahta üç yumurtlaması; Yengeç Dönencesi;
  su buharı; Mädchen dişil; Rekord vurgusu.
- **Cevap sızıntısı:** und, für, por, de, or, on, to gibi işlev kelimelerinin tanımlarında karşılığın geçmesi.
- **Fazladan ikinci anlam ekleyen tanım:** selle (bisiklet selesi), sombre (koyu renk), tango (müzik), prince (hükümdar).

## Değişmeyenler

705 işaretli anlam değişmedi: çoğu yanlış alarm; kalanı zevk meselesi (açıklama türü karşılık), kapsam dışı
(örnekte türetilmiş biçim/POS) ya da yapısal (do/it/to/il karşılıkları, maître, mariage gibi tek anlama sığmayan
kelimeler). Gerekçe her satırda `karar_tablosu_api_inceleme.xlsx` dil sayfalarında.

## Öğrenilenler

- %2 işaret oranı hedefi tuttu (pilot %2,5); Claude'un okuma yükü 1.360 anlam.
- İsabet ~%48; işaretlerin yarısı yanlış alarm. Yalnız iki modelin ortak işareti daha isabetli ama tek başına
  yakalananların çoğunu kaçırır; birleşim korunmalı.
- Validator: düzeltme yazarken tanım ≤15, örnek 5–12 kelime; fiil tanımları mastarla; tanımda birincil karşılık ve
  kökü geçemez; örnekte karşılık tanınan bir çekimle bulunmalı; çeviri veya hedef tanım/örnek değişince native çift
  eskir (ya native_ok ya tanım+örnek birlikte).

## Dosyalar

- Kararlar: `reports/api_sense_review_2026-11-08/decisions/*.txt`, düzeltmeler `claude_api_review_*.jsonl`
- Karar tablosu: `reports/api_sense_review_2026-11-08/karar_tablosu_api_inceleme.xlsx`
- Uygulama kaydı: `reports/api_sense_review_2026-11-08/changes.xlsx`, `application_audit.json`, `preflight.json`
- Doğrulama: `reports/api_sense_review_2026-11-08/export_verification.json`
- Yedekler: `build/*_before_api_sense_review_2026-11-08.*` (`backup_manifest.json`)
