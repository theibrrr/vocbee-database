# Bulmaca fizibilite raporu v2: yeni kurallar, 2026-09-27

v1 raporu (`report.md`) aynen duruyor. Bu rapor senin iki yeni kuralınla yapılan çalışmayı anlatıyor:

1. **Kelime tekrarı sınırı:** Bir kelime en fazla 3 farklı bulmacada grid kelimesi olabilir.
2. **Seviye karışımı bulmaca başına değil, seviye genelinde:** Bulmaca başına %75 kuralı ve bulmaca başına "en fazla 1 üst seviye kelime" kuralı kaldırıldı. Komşu seviyeden alınan kelimeler seviye genelinde %25'le sınırlı.

## Özet

- **Tekrar sınırı artık asıl darboğaz.**
  - v1'de 2.493 bulmaca vardı.
  - "En fazla 3 bulmaca" kuralıyla bu sayı **650**'ye iniyor.
  - Kapsam, yani hedef kelimelerin bulmacaya girme oranı, %34–60'a düşüyor.
  - Sebep: 3–4 harfli bağlantı kelimeleri (EAR, TEA, NET…) hızla 3 kullanıma ulaşıyor. Onlar tükenince büyük çarklar kurulamıyor.
- **%25 kuralını senin dediğin gibi "genişleme" olarak okuyunca işe yarıyor.** "Komşu seviyenin kelimelerinin %25'i ödünç alınabilir" okumasında A2 kapsamı %33'ten %49'a çıkıyor. Ama bir yan etkisi var; aşağıda anlatıyorum.
- **Önerim:** 3 kullanım sınırını toplam için değil, seviye başına uygulamak. Bu durumda **992 bulmaca** çıkıyor, kapsam %48–64. Diğer öneriler en sonda.

## %25 kuralını iki şekilde okudum

"Bir üst veya alt seviyeden alınan kelimeler o seviyenin %25'ine kadar olabilir" cümlesi iki şekilde anlaşılabiliyor. İkisini de çalıştırdım.

| Okuma | Anlamı | A2 örneği |
|---|---|---|
| **pool** (genişleme) | Seviye, her komşu seviyenin lemmalarının en fazla %25'ini ödünç alabilir. Farklı kelime sayılır, grid'deki oranına bakılmaz. | A2 bulmacaları en fazla 194 A1 kelimesi + 283 B1 kelimesi kullanabilir. |
| **slots** (oran) | Seviyenin tüm grid kelimelerinin en fazla %25'i komşu seviyeden olabilir. | A2 bulmacalarındaki her 4 kelimeden en fazla 1'i A1 ya da B1. |

"Darboğaz değil genişleme" sözüne uyan okuma **pool**, o yüzden ana sonuç onunla. **slots** okuması, sayıyı hiç artırmıyor; kapsamı ancak eski kuralın seviyesinde tutuyor ya da düşürüyor (aşağıdaki tabloya bak).

## Sonuçlar

Her hücrede: bulmaca sayısı / hedef kelime kapsamı.

| Varyant | A1 | A2 | B1 | B2 | Toplam |
|---|---|---|---|---|---|
| **pool, en fazla 3 kullanım (toplamda), ana sonuç** | **147 / %60** | **183 / %49** | **187 / %41** | **133 / %34** | **650** |
| pool, en fazla 3 kullanım (seviye başına), **önerim** | 174 / %64 | 278 / %64 | 304 / %55 | 236 / %48 | 992 |
| pool, en fazla 3 kullanım, çark başına 1 kelime daha az | 185 / %66 | 239 / %57 | 256 / %50 | 179 / %40 | 859 |
| pool, en fazla 5 kullanım | 188 / %65 | 233 / %56 | 263 / %49 | 217 / %42 | 901 |
| pool, sınırsız kullanım | 265 / %69 | 481 / %77 | 516 / %66 | 449 / %59 | 1.711 |
| slots, en fazla 3 kullanım | 173 / %62 | 82 / %33 | 115 / %34 | 119 / %33 | 489 |
| slots, sınırsız kullanım | 483 / %71 | 313 / %51 | 429 / %54 | 272 / %45 | 1.497 |
| *(karşılaştırma) v1: bulmaca başına %75, sınırsız kullanım* | *485 / %69* | *636 / %64* | *824 / %63* | *548 / %57* | *2.493* |

Bütün varyantlarda:
- Doğrulayıcının reddettiği bulmaca yok.
- Kelime tekrar sınırı ve seviye geneli %25 kuralı kod içinde `assert` ile kontrol edildi.
- Aynı ayarlarla iki kez çalıştırınca birebir aynı çıktı alındı (md5 aynı).

## Ana sonucun detayı (pool, en fazla 3 kullanım)

| | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Bulmaca (yeni kelime öğreten / pratik) | 147 (146 / 1) | 183 (173 / 10) | 187 (154 / 33) | 133 (103 / 30) |
| Zayıf (kalite <0.65) | 9 | 10 | 7 | 6 |
| Kalite medyanı | 0.72 | 0.73 | 0.71 | 0.71 |
| Kapsanan hedef lemma | 462 / 777 | 405 / 826 | 461 / 1.135 | 374 / 1.107 |
| Ödünç alınan komşu kelime (limit) | A2: 206 (206) | A1: 194 (194), B1: 283 (283) | A2: 153 (206), B2: 276 (276) | B1: 159 (283), C1: 56 (56) |
| Grid'de komşu seviye kelimesi oranı | %22 | **%49** | %41 | %30 |
| Hedef kelimesi 1–2 olan bulmaca | 9 | **82** | 52 | 21 |

Kelime başına kullanım: 1.054 kelime 1 bulmacada, 340 kelime 2 bulmacada, 714 kelime 3 bulmacada geçiyor. 714 kelimenin sınıra dayanması, sınırın bağlayıcı olduğunu gösteriyor.

## Bulgular

**1. Tekrar sınırı genişlemeyi yiyor.**
Grid kurmak için her çarkta harfleri birbirine bağlayan kısa kelimeler gerekiyor. v1'de ERA 192 bulmacada geçiyordu. Sınır 3 olunca bu bağlantı kelimeleri ilk ~150 bulmacada tükeniyor. Sonra A2 çarklarının çoğu "yeterli kelime yok" diye kurulamıyor.

Sınırı 3'ten 5'e çıkarmak sadece +250 bulmaca getiriyor. Sınırı kaldırmak ise +1.060 bulmaca getiriyor. Yani toplamı asıl belirleyen, kullanım sınırının kendisi.

**2. Toplam sınır, seviyeler arasında da yarışma yaratıyor.**
Seviyeleri A1'den B2'ye sırayla kurdum. Bir A1 kelimesi A1'de 3 kez kullanılırsa, A2 bulmacalarına alt seviye kelimesi olarak giremiyor. Bir sonraki seviyenin kelimesi de en fazla 1 kez ödünç verilebiliyor, böylece 2 kullanımı kendi seviyesine kalıyor. Bu kural benim varsayımım.

Sınır seviye başına olunca bu yarışma kalkıyor: bulmaca sayısı 650'den 992'ye çıkıyor, A2 kapsamı %49'dan %64'e çıkıyor. Bir kelime bu durumda toplamda en fazla 9 bulmacada görünebilir, ama bir seviye içinde en fazla 3. Bunu aralıklı tekrar açısından artı olarak görüyorum.

**3. pool okumasının yan etkisi: bazı bulmacalar hedef seviyede değil.**
Bulmaca başına oran kuralı kalkınca A2'de grid kelimelerinin %49'u A1 ya da B1'den geliyor. 183 A2 bulmacasının 82'sinde sadece 1–2 A2 kelimesi var. Oyuncu açısından bunlar "A2 bulmacası" gibi hissettirmeyebilir.

Hafif bir alt sınır önerim var: her bulmacada en az 2 hedef kelime, ya da hedef oranı en az %40. Bu, eski %75 kuralı kadar darboğaz yaratmaz.

**4. Kapsam hâlâ tavanda.**
Sınırsız kullanımda bile kapsam %59–77. Geri kalan kelimelerin kendi çarkından yeterli kelime çıkmıyor; v1 raporundaki bulguyla aynı. Kök neden, lemma havuzunun küçük olması: seviye başına 800–1.100 kelime.

## Öneriler

1. **Tekrar sınırı seviye başına 3 olsun, toplam için değil.** Tek başına en büyük kazanç bu (650 → 992).
2. **Sınırı sadece "öğretilen" kullanımlara uygula.** Kelime kendi seviyesinde hedef olarak en fazla 3 bulmacada olsun. Başka seviyede alt/üst kelime olarak görünmesi tekrar sayılsın ve sınıra dahil edilmesin. Bunu çalıştırmadım; istersen ölçerim.
3. **Bulmaca başına hafif bir alt sınır:** en az 2 hedef kelime (bulgu 3).
4. **Sınırı sense bazında say.** Gerçek sense'ler gelince çok anlamlı bir kelimenin (bank → banka A1, nehir kıyısı B1) her sense'i ayrı sayılırsa kapasite kendiliğinden artar.
5. **Havuzu büyüt.** Kök çözüm bu. A1–B2'de CEFR-J'de olmayan sık lemmalar eklenebilir. Seviyelerini 2c oylaması zaten veriyor; kaynak olarak Openjam'in A1–B2 kısmı düşünülebilir. Openjam'deki CC BY-SA lisans sorunu burada da geçerli.
6. **Bulmacaya giremeyen kelimeler için oyun dışı mod.** Her seviyede ~%35 kelime kalıcı olarak dışarıda kalıyor. Bu kelimeler kart ya da tekrar modunda öğretilebilir; böylece müfredattan düşmezler.
7. **Engelli kelime listesi.** Bu çalışmada `blocklist_en.txt` kullandım (çalışmaya özel, eksik bir liste). Pool'dan 10 kelimeyi çıkardı: rape, sex, gay, damn, piss, brad, cuba… Gerçek listenin `languages/en.yaml` içine girmesi gerekiyor.
8. **Kural kararlaşınca doğrulayıcı güncellenmeli.** Repodaki `validator.py` hâlâ bulmaca başına %75 kuralını uyguluyor. Seviye geneli kural curriculum/puzzles aşamasına taşınmalı, brief ve `decisions.md` de güncellenmeli.

## Bu çalışmadaki varsayımlar

- Seviye başına iki tur:
  - **1. tur:** Her adımda, henüz hiç görülmemiş en çok hedef kelimeyi öğretebilecek çark kuruluyor (açgözlü küme örtüsü). Sadece en az 1 yeni kelime öğreten bulmaca kabul ediliyor.
  - **2. tur:** Kalan kapasiteyle pratik bulmacaları kuruluyor.
- Her bulmacada en az 1 hedef kelime var ve çarkın en uzun kelimesi grid'de.
- Çark başına en az/en çok kelime sayısı v1 ile aynı. Bu da benim varsayımım.
- Bonus kelimeler tekrar sınırına dahil değil.

## Dosyalar

Hepsi `puzzle_investigate/` içinde.

| Dosya | İçerik |
|---|---|
| `generate_puzzles_v2.py` | v2 üreticisi. `--study` 7 varyantın hepsini çalıştırır; tek başına çalıştırılınca ana sonucu (`pool_cap3`) üretir. |
| `blocklist_en.txt` | Çalışmaya özel engelli kelime listesi |
| `out_v2/puzzles_<varyant>.db` | Bulmacalar |
| `out_v2/samples_<varyant>.txt` | Örnek gridler |
| `out_v2/stats_<varyant>.json` | Tüm sayılar |

```bash
python puzzle_investigate/generate_puzzles_v2.py           # ana sonuç, ~20 sn
python puzzle_investigate/generate_puzzles_v2.py --study   # 7 varyant, ~2.5 dk
```
