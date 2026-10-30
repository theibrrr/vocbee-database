# Sözlük incelemesi pilotu (karar 98 taslağı), 2026-10-29

`prompts/dictionary_review.v1.md`, 5 dil × ~40 anlam (202 anlam, kelimeler tüm anlamlarıyla), 8 bilinen hatalı kelime içinde. Luna medium ve Sol medium, standart tier (flex 429 verdiği için kullanıcı onayıyla). Maliyet: Luna $0,022, Sol $0,228.

## Claude değerlendirmesi (93 önerinin hepsi)

| | Öneri | Doğru | Zevk / tartışmalı | Yanlış düzeltme |
|---|---|---|---|---|
| Luna | 37 | 27 (%73) | 3 | 7 (%19) |
| Sol | 56 | 44 (%79) | 9 | 3 (%5) |

- İki model büyük ölçüde farklı şeyler buluyor: ikisinin de bulduğu ~12 sorun. Doğru bulguların birleşimi ~59; Luna bunun ~%46'sını, Sol ~%75'ini buluyor.
- Bilinen hatalar (7 geçerli; kazazede'nin türü content.db'de zaten noun): Luna 6/7 (uno, escritorio, meta, muhacir, radyum, protestation), Sol 4/7 (uno, muhacir, protestation, porte).
- Sol daha çok eksik anlam (9: stack fiil, Linie hat, animasyon tekniği, uno adıl, charger saldırmak, explosif sıfat, tendre fiil, escritorio masaüstü, einnehmen ele geçirmek) ve boşluk testi sorunu buluyor; tanım hataları da yakalıyor (caballito "küçük çiftlik hayvanı" diyordu, dämpfen, fuga, augenscheinlich çelişkili örnek). Başlık yazımı: mübah → mubah, zaptetmek → zapt etmek (TDK).
- Yanlış düzeltme kalıbı (iki modelde de): örneğe uyan doğru çeviriyi silmek. industrial → TR "sanayi" (sanayi bölgesi), olímpico → TR "olimpiyat" (olimpiyat madalyası), anoche → DE "gestern Abend" / FR "hier soir" (örnek akşam yemeği). Ayrıca Luna: apanage → EN "preserve" (doğru), instantané → TR "enstantane" (doğru), schießen / umbringen için game_eligible "true" (alan yalnız "false" alır); Sol: gewinnen tanımı ("sein" zaten mastar).
- Kabaca her 3–4 anlamdan birinde bir iyileştirme var; gerçek hata (yanlış anlam, çeviri, tanım, tür) ~%10.

## Tam inceleme tahmini (63 bin anlam)

Pilot ölçeğiyle: Luna flex ~$3,5, Sol flex ~$35 (standart iki katı). Öneri sayısı ~29 bin; Claude'un hepsini okuması mümkün değil.

## İki adım: Luna notları + Sol v2 (`prompts/dictionary_review.v2.md`, `--notes-from`)

Luna v1 sonuçları "yardımcı editörün notları" olarak Sol'a verildi; Sol her şeyi sıfırdan inceledi ve her nota karar yazdı. Standart tier, $0,277.
- Luna'nın 37 notu: 19 kabul, 18 ret. Benim yanlış dediğim 7 notun **7'si de reddedildi** (industrial/sanayi, anoche ×2, apanage/preserve, instantané/enstantane, game_eligible ×2). Reddedilen doğru notların çoğu tartışmalı (Rate, hebdomadairement, caballito "denizatı" bölgesel, escritorio "ofis" bölgesel).
- Bilinen hatalar: 5/7 (uno, muhacir, protestation, artı notlardan radyum ve meta). escritorio'yu "ofis anlamı bölgesel olarak var" diye reddetti (savunulabilir); porte bu kez önerilmedi.
- Sol v2'nin kendi 61 önerisi: kabaca ~%80 doğru, ~%13 zevk, ~%5 yanlış (v1'le aynı düzey). Yeni doğru bulgular: mask seviyesi B2 → A2, tür "canlı türü" eksik, mubah / zapt etmek başlık düzeltmesi (headword alanı), holländisch ve ungünstig boşluk testi.
- Tam inceleme tahmini (63 bin anlam): Luna flex ~$3,5 + Sol v2 flex ~$43 (standart ~$86). Öneri sayısı ~19 bin, eksik anlam önerisi ~3 bin.

## Tam koşu (2026-10-29/30)

- Luna v1 flex $2,44 + Sol v2 flex $43,21 = $45,65 (2.559 parti, hata yok). Azure toplam ~$108 / $200.
- Sol: Luna notlarının 6.076'sını kabul, 5.528'ini ret.
- `apply-fixes` (`reports/dictionary_review_2026-10-29/<t>_apply.jsonl`, source `sol_dictionary_review`): **14.944 uygulandı** — örnek 6.135, çeviri 5.356, tanım 3.000, tür 290, seviye 119, oyun dışı 29, cinsiyet 15. Kontrolden geçemeyen 296 (çoğu örnek), uygulanmadı.
- Bekleyen (`<t>_hold.jsonl`, Claude kararı): anlam silme 560 (TR 282, aralarında bilinçli dilbilgisi girdileri: -den beri, -e kadar), başlık 128 (TR 120).
- Eksik anlam önerisi 4.006 (A1 200, A2 645, B1 1.611, B2 1.550).
- Export: bulmaca atlanan 0, ama 243 bulmacada (%1,3) bir kelime artık oyun dışı (102) ya da seviyesi değişti (144). Ana dil v3 metinlerinin ~39 bini eskimiş sayıldı (kaynak değişti); v4 hepsini yeniden yazacak.
- Yedekler: `build/pipeline_*.backup_before_dict_review_2026-10-29.db`, `build/content_before_dict_review_2026-10-29.db`.
