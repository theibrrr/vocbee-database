# ES tam inceleme: Sol v4 + Claude son kontrolü (2026-10-29)

Gece planı A, 2. ve 3. adım (karar 85). Kullanıcı: "Sonra sen ES sonuçlarını review etsen (karar verdiğimiz gibi SOL işaretledikleri + 5% random)".

## Çalıştırma

- `tools/review/azure_night.py review_work_azure_es`, Sol medium, flex, v4. 2.064 parti; ilk turda 9 eksik parti, ikinci turda tamamlandı.
- Süre ~2 saat 20 dk. Maliyet **$17,28**: ES anlamları $7,45; EN→ES, TR→ES ve DE→ES karşılıkları $9,83.

| Set | Kayıt | Sol önerisi | Doğrulama kabul/düzeltme | Claude veto/düzeltme | Uygulanan |
|---|---|---|---|---|---|
| ES anlamları | 13.300 | 1.691 | 1.453 | 30 veto, 4 düzeltme | 1.419 (+1 denetim) |
| EN → ES | 13.567 | 515 | 403 | 3 veto, 5 düzeltme | 398 |
| TR → ES | 12.264 | 431 | 326 | 1 veto, 8 düzeltme | 325 |
| DE → ES | 11.592 | 310 | 234 | 2 veto, 11 düzeltme | 231 (+1 denetim) |

- **ES anlamlarında kabul edilen alanlar:**
  - `translation_tr` 469, `definition` 345, `drop_sense` 203, `translation_de` 185, `translation` (EN) 124, `example` 60, `gender` 32, `game_eligible` 22, `cefr` 11, `pos` 2.
  - Deterministik kontrolden 3 öneri geçemedi ve uygulanmadı: tanımda kök, fiil tanımının mastarla başlamaması, `pos` değişmeden cinsiyet. Cinsiyet önerisi ikinci geçişte uygulandı.

## Claude son kontrolü: bulunan sorun kalıpları

1. **"Kadın biçimi ayrı madde olamaz" kuralı fazla uygulandı (en önemli bulgu).**
   - Sol, RULES_es'teki kuralı izleyip şu anlamları silmeye çalıştı: `ella` (o), `ellos` (onlar), `hija`, `niña`, `nieta`, `abuela`, `tía`, `novia` (iki anlam), `señora` (iki anlam), `viuda`, `actriz`, `duquesa`, `heroína` (iki anlam).
   - Bu anlamlar düşseydi öğrenci "daughter / kız evlat / Tochter" gibi temel kelimeleri İspanyolcada hiç göremeyecekti.
   - Genelleştirilmiş karar: **kadın biçimi, en az bir ana dilde ayrı bir sözcük karşılığı varsa kalır** (daughter/son, aunt/uncle, actress/actor, bride/groom, widow).
   - Ana dillerin hepsinde aynı sözcük kullanılıyorsa silinir: candidata, capitana, ejecutiva, enfermera, empresaria, prima, judía, americana, cerda, pesada, pilla, morena, rubia.
2. **Temel tabanı olmayan biçimlerin silinmesi.**
   - `vacaciones`, `varios`, `turnarse`, `embarazada` ve `acabar de` (yakın geçmiş) kaldı. Bunlar düşseydi o anlam hiç kalmayacaktı ("vacación", "vario" ve "turnar" ayrı madde olarak yok).
   - Serbest birleşimler (`dos veces`, `esta noche`, `de madera`, `yo mismo`…) silindi. `dejar caer` sözlükte deyim olarak geçtiği için kaldı.
3. **Örneğe uyan karşılığın silinmesi (v4 ilkesine aykırı).**
   - Sol, "sözcük türü farklı" gerekçesiyle şu karşılıkları sildi: `bien` (fine), `cerca` (close/nah/nahe), `lejos` (uzak/weit), `tarde` (late), `lo siento` (leid), `acabar de` (gerade/soeben), `gustar` (gern), `deber` (schuldig), `dar igual` (egal), `seguir` (weiterhin), `haber/hay` (var), `tener razón` (haklı), `no estar mal` (fena değil), `tener que` (zorunda).
   - Hepsi örneğe uyuyor; ikincil karşılık olarak geri kondu.
4. **"Üç kelime sınırı" yanlış sayıldı.** `contrato de alquiler`, `dar una paliza` ve `de mala suerte` üç kelime. Silinen karşılıklar geri kondu.
5. **Tekil vakalar:**
   - `antelación`/`anterioridad` için "zamansal öncelik" ve "Vorzeitigkeit" önerildi; örneğe uyan `önceden`/`im Voraus` geri kondu.
   - `evvelsi` → `antepasado` ("ata" diye okunur); `anterior al último / anteayer` yapıldı.
   - `media` (külotlu çorap): örneğe uyan `tights`/`Strumpfhose` geri kondu.
   - `chef` TR: `şef` geri kondu.

## %5 rastgele denetim

- Sol'un işaretlemediği **2.536 kayıt** okundu: ES 665, EN 678, TR 613, DE 580.
- **Kaba anlam hatası 0.** İki küçük hata çıktı ve düzeltildi:
  - `dicho` örneğinde "El dicho problema" → "Dicho problema";
  - `liegen` ES karşılığı `estar tumbado` → `estar` (nesneler için).

## Değerlendirme

- **Anlam hatası açısından** (kullanıcının asıl ölçütü) ES temiz. Sol'un işaretlemediği kayıtlarda kaba hata görülmedi.
- **Sol'un zayıf yanı:**
  - Kuralları harfiyen uygulayıp öğrenci açısından önemli maddeleri silmeye ya da örneğe uyan karşılığı kaldırmaya yatkın.
  - Doğrulama adımı bunları çoğunlukla geçirdi.
  - Claude son kontrolü bu yüzden gerekli: 77 veto/düzeltme, yani kabul edilenlerin %3,2'si.
- **FR için ders:** `RULES_fr.md` aynı "kadın biçimi" kuralını içeriyor. FR son kontrolünde aynı kalıplara özellikle bakılacak (fille, femme, tante, mère, actrice…).

## Uygulama

- Yedekler (`build/*before_es_azure_2026-10-29*`) alındı.
- `apply-fixes` uygulanan düzeltmeler: ES 1.419, EN 398, TR 325, DE 232.
- `export`: integrity ve foreign_key temiz.
- Fark:
  - 181 ES anlamı ve kavramı çıktı.
  - Değişen karşılıklar: EN→ES 182, TR→ES 175, DE→ES 145, ES→EN 60, ES→TR 283, ES→DE 106.
- `puzzles --force --lang es`: 3.842 bulmaca (önce 3.880).
- Testler 167/167.
- FR partileri ES düzeltmelerinden sonra güncel content.db'den yeniden üretildi (ES seti 533 parti).
