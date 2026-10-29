# FR tam inceleme: Sol v4 + Claude son kontrolü (2026-10-29)

Gece planı A, 4. ve 5. adım (karar 85, 86). Kullanıcı: "Sonra sen FR sonuçlarını review etsen (karar verdiğimiz gibi SOL işaretledikleri + 5% random)".

## Çalıştırma

- `tools/review/azure_night.py review_work_azure_fr`, Sol medium, flex, v4. Partiler ES düzeltmelerinden sonra güncel content.db'den üretildi.
- 2.560 parti; ilk turda 5 incelemesiz ve 3 doğrulamasız parti kaldı, ikinci turda tamamlandı. Süre ~3 saat. Maliyet **$21,91**.

| Set | Kayıt | Sol önerisi | Doğrulama kabul/düzeltme | Claude veto/düzeltme | Uygulanan |
|---|---|---|---|---|---|
| FR anlamları | 12.411 | 1.992 | 1.714 | 66 veto, 2 düzeltme | 1.644 (+1 ikinci geçiş) |
| EN → FR | 13.567 | 502 | 355 | 6 veto, 3 düzeltme | 348 |
| TR → FR | 12.264 | 462 | 328 | 4 veto, 1 düzeltme | 322 |
| DE → FR | 11.592 | 332 | 227 | 16 veto, 2 düzeltme | 210 |
| ES → FR | 13.119 | 314 | 213 | 4 veto, 1 düzeltme | 209 |

- **FR anlamlarında kabul edilen alanlar:**
  - `translation_tr` 415, `definition` 366, `drop_sense` 256, `translation_de` 209, `translation_es` 159, `translation` (EN) 146, `example` 94, `game_eligible` 40, `gender` 17, `cefr` 7, `pos` 5.
- Deterministik kontrolden geçemeyenler uygulanmadı:
  - FR'de 4 kayıt: `désespérer` tanımı, `pourpre` örneği ("pour" kök sayıldı), `venir de` DE karşılığı (üç nokta), `mobilier` cinsiyeti. `mobilier` cinsiyeti `pos` düzeldikten sonra ikinci geçişte uygulandı.
  - TR'de 2 kayıt: `değil` → `ne… pas`, `tepmek` (dört kelime).
  - DE'de 1 kayıt: `Korn` (dört kelime).

## Claude son kontrolü: bulunan sorun kalıpları

1. **Tiresi düşmüş FR kelimeleri (en önemli bulgu, bizim pipeline hatası).**
   - Veritabanında hiç tireli FR kelimesi yok. Şu kelimeler boşlukla yazılmış: `après midi`, `grand mère`, `grand père`, `beau père`, `belle mère`, `petit fils`, `peut être`, `dix huit`, `dix sept`, `dix neuf`, `soixante dix`, `quatre vingts`, `quatre vingt dix`, `week end`, `rendez vous`, `arc en ciel`, `au dessus`, `au delà`, `moi même`, `toi même`, `lui même`, `sous marin`, `pare brise`, `rond point`, `haut parleur` ve diğerleri (40 anlam).
   - Sol bunları "yanlış yazılmış madde" diyerek silmek istedi. Silinselerdi öğrenci "öğleden sonra", "büyükanne", "belki", "on sekiz" gibi temel kelimeleri hiç göremeyecekti. Hepsini veto ettim.
   - **Kök neden:**
     - Boşluklu biçimler A1 kaynak listesinden gelmiş (`source_cefr=A1`, sıklık bilgisi yok).
     - Tireli ikizleri `pipeline_fr.db`'de duruyor (21 kelime: après-midi, grand-mère, peut-être, week-end, là-bas, celui-ci…) ama koşuya seçilmemiş.
     - `tools/build_candidates.py` tireyi yalnızca köprü adaylarında geri getiriyor (`e mail` → `E-Mail`); A1 listesinde bu adım yok.
   - **Düzeltme ayrı bir adım (karar 87):** lemma yeniden adlandırma. Ayrıntılar aşağıda "Açık iş" bölümünde.
2. **Lemması yanlış olan ama anlamı başka maddede bulunmayan kayıtlar.**
   - `vacance` (tatil, doğrusu vacances), `abat` (abats), `obsèque` (obsèques), `représaille` (représailles), `lors` (lors de), `tandis` (tandis que), `clin` (clin d'œil).
   - Silinselerdi anlam tamamen kaybolacaktı. Hepsi kaldı; lemmaları tire düzeltmesiyle birlikte düzeltilecek.
3. **Kadın biçimi kuralı (karar 86 ilkesi uygulandı).**
   - Kalanlar: `actrice` (actress), `serveuse` (waitress), `sorcière` (witch), `veuve` (widow), `petite amie` (girlfriend). Zamir `ils` de kaldı.
   - Silinenler: `amie`, `candidate`, `chanteuse`, `infirmière`, `directrice`, `joueuse`, `ouvrière`, `patronne`, `policière`, `écolière`, `travailleuse`, `compagne`, `cuisinière` (aşçı anlamı; ocak anlamı duruyor), `chatte`, `chienne`, `jumelle`, `blonde` (kişi anlamı).
   - Kontrol: `fille`, `femme`, `mère`, `tante` hiç silinmek istenmedi.
4. **Örneğe uyan karşılığın silinmesi (v4 ilkesi).**
   - DE→FR'de en sık görüldü. Sol, Almanca yön zarflarına "fiil karşılık olamaz" dedi:
     - `herein`/`rein` → entrer ("Komm herein" = "entre");
     - `zurück` → revenir; `herauf` → monter; `hervor` → sortir; `heran` → s'approcher;
     - `vorbei`/`vorüber` → passer devant / passer; `auseinander` → se séparer.
   - DE→FR'de başka örnekler: `gern` → aimer bien, `satt` → en avoir assez, `weit`/`nah` → loin/près, `zufällig` → par hasard, `rasch` → vite, `speisen` → dîner, `fordern` → exiger.
   - Diğer yönler:
     - EN: `afraid` → avoir peur, `back` → retourner, `in` → entrer, `off` → partir, `along` → avancer.
     - TR: `geri`, `uzak`, `zorunda` (devoir), `çabuk` (vite).
     - ES: `debajo` (sous), `pena` (dommage), `alerta` (vigilant), `antelación` (à l'avance; ES'de de aynı düzeltme yapılmıştı).
   - Hepsi geri kondu.
5. **Yalnızca kalıp ifadede yaşayan anlamlar.** `raison` (avoir raison), `valoir` (valoir la peine), `aise` (à l'aise), `principe` (en principe), `maternel` (langue maternelle) kaldı, çünkü bu ifadelerin kendi maddesi yok.
6. **Tekil düzeltmeler:**
   - `queue` (kuyruk, sıra): oyuna uygun kalır. Argo kullanımı, temel bir A1–A2 kelimesini çarktan çıkarmaya yetmez.
   - `gymnastique` TR karşılığı: `cimnastik` yanlış, doğrusu `jimnastik`.
   - `britannique` TR: `İngiliz` geri kondu.
   - `concierge` TR: `konsiyerj` yapıldı.
   - `major` TR: `kıdemli başçavuş` yapıldı.
   - `coke` → `coca`; `seafood` → `fruits de mer` (ikincil: produits de la mer); `lift` → `trajet en voiture`.
   - `technically` → `techniquement` geri kondu.
   - `Mist` → `zut`; `felicitar` → `souhaiter`.
7. **Sol'un doğru yakaladıkları (FR'de değerli).** İngilizceden geçmiş yanlış anlamlar:
   - axe → balta (doğrusu hache); date → hurma (datte); temple → şakak (tempe); race → yarış (course); course → ders (cours);
   - colon → kalın bağırsak (côlon); mandarin → mandalina (mandarine); match → kibrit (allumette); cape → burun (cap);
   - office, location, conviction, bride, plant, polar, plane, glacial, gland, pic, capital, web, yard, square, résumé…
   - Ayrıca ortaçağdan kalma ya da bölgesel anlamlar ve sıfat-fiil kopyaları. 198 FR anlamı çıktı.

## %5 rastgele denetim

- Sol'un işaretlemediği **3.148 kayıt** okundu: FR 621, EN 678, TR 613, DE 580, ES 656.
- **Kaba anlam hatası 0.** Düzeltme gerektiren küçük hata da çıkmadı.

## Değerlendirme

- **Anlam hatası açısından** (kullanıcının asıl ölçütü) FR temiz. Sol, İngilizceden geçmiş yanlış anlamları iyi yakaladı.
- Sol'un ES'deki iki zayıf yanı FR'de de tekrarladı: kuralı harfiyen uygulama ve örneğe uyan karşılığı silme. Bunlara yenisi eklendi: tiresi düşmüş kelimeleri "yanlış yazım" diye silmek.
- Claude son kontrolü kabul edilenlerin %3,7'sini değiştirdi (105 / 2.837).

## Uygulama

- Yedekler: `build/*before_fr_azure_2026-10-29*`.
- `apply-fixes`: FR 1.644 (+1), EN 348, TR 322, DE 210, ES 209.
- `export`: integrity ve foreign_key temiz.
- Fark:
  - 198 FR anlamı ve kavramı çıktı; 57 FR kelimesi tamamen çıktı.
  - Değişen karşılıklar: EN→FR 140, TR→FR 156, DE→FR 105, ES→FR 101, FR→EN 70, FR→TR 227, FR→DE 88, FR→ES 75.
- `puzzles --force --lang fr`: 3.808 bulmaca (önce 3.857).
- Testler 167/167.
- Azure toplamı: $48,60 / $200.

## FR lemma düzeltmesi (yapıldı, karar 88)

- `tools/rename_lemmas.py --target fr` + `data/lemma_renames/fr.tsv`:
  - 39 kelime tire aldı (42 anlam).
  - Çoğula geçenler: abats, obsèques, représailles. Bölünen: vacances. Kalıp ifade olanlar: lors de, tandis que, clin d'œil.
- ID'ler korundu; 192 kayıt anahtarı yeniden adlandırıldı. Pilotun 15 tireli ikizi emekliye ayrıldı (`fr~retired`).
- FR bulmacaları 3.780 oldu: lors, tandis ve clin artık çarkta değil. Export temiz, testler 167/167.
- Yedekler: `build/pipeline_fr.backup_before_lemma_fix_2026-10-29.db`, `build/content_before_fr_lemma_fix_2026-10-29.db`.

## (Eski not) Açık iş: FR lemma düzeltmesi (ücretsiz, ayrı adım)

- **Tire geri gelir:**
  - Örnekler: `après midi` → `après-midi`, `peut être` → `peut-être`, `grand mère` → `grand-mère`.
  - Ölçüt: sözlükte (Wikidata FR lexemes) ya da sıklık listesinde tireli biçim varsa.
- **Lemma düzelir:**
  - Çoğul kalıp isimler: vacances, abats, obsèques, représailles.
  - Kalıp ifadeler: lors de, tandis que, clin d'œil.
- **Etki:**
  - ID kayıtlarındaki kelime ve anlam anahtarları değişir. FR henüz yayımlanmadığı için sorun değil.
  - Bulmaca kelimeleri etkilenmez, çünkü tireli kelimeler zaten çarka girmiyor.
  - Pipeline'daki tireli ikizlerle (21 kelime) birleştirme gerekir.
