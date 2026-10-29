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
