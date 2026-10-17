# Bulmaca fizibilite raporu v3: kullanıcının kuralları, 2026-09-27

Önceki raporlar (`report.md`, `report_v2.md`) duruyor. Bu rapor iki kesinleşen kuralla yapılan çalışmayı anlatıyor.

## Kurallar

1. **Tekrar sınırı seviye başına:** Bir kelime aynı seviyenin en fazla 3 bulmacasında grid kelimesi olabilir.
2. **Kelime dağarcığı %75 kendi seviyesi, %25 ödünç:** Seviyenin kendi N kelimesine, alt ve üst komşu seviyelerden toplam N/3 kelime eklenebilir. Senin örneğinle: A2'de 750 kelime varsa A1 ve B1'den toplam 250 kelime alınır ve bulmacalar 1.000 kelimeyle kurulur. Bulmaca başına bir oran kuralı yok.

Seviye başına ödünç kelime limiti ve ortaya çıkan kelime dağarcığı:

| | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Kendi kelime | 777 | 826 | 1.135 | 1.107 |
| Ödünç limit | 259 | 275 | 378 | 369 |
| Kelime dağarcığı | 1.036 | 1.101 | 1.513 | 1.476 |

## Sonuç

**897 bulmaca.** Her hücrede: bulmaca sayısı / hedef kelimelerin bulmacaya girme oranı.

| Varyant | A1 | A2 | B1 | B2 | Toplam |
|---|---|---|---|---|---|
| **Senin kuralların, ana sonuç (`vocab_level3`)** | **199 / %67** | **185 / %52** | **267 / %52** | **246 / %49** | **897** |
| Ödünç kelimeler baştan en kullanışlılar seçilerek | 156 / %54 | 230 / %55 | 266 / %51 | 215 / %45 | 867 |
| Aynısı + her bulmacada en az 2 hedef kelime | 150 / %53 | 195 / %52 | 245 / %49 | 203 / %44 | 793 |
| Tekrar sınırı yok (karşılaştırma) | 320 / %63 | 479 / %73 | 611 / %69 | 476 / %60 | 1.886 |
| %60 kendi + %40 ödünç | 237 / %66 | 313 / %68 | 405 / %58 | 291 / %50 | 1.246 |
| %50 kendi + %50 ödünç | 236 / %67 | 414 / %73 | 406 / %58 | 293 / %50 | 1.349 |

Bütün varyantlarda:
- Doğrulayıcı hiçbir bulmacayı reddetmedi.
- İki kural da kod içinde `assert` ile kontrol edildi.
- Aynı ayarlarla iki kez çalıştırınca birebir aynı çıktı alındı (md5 aynı).

Ana sonucun detayı:

| | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Ödünç alınan (limit) | A2: 259 (259) | A1 160 + B1 115 = 275 (275) | A2 189 + B2 189 = 378 (378) | B1 311 + C1 58 = 369 (369) |
| Grid'de ödünç kelime oranı | %32 | %45 | %46 | %46 |
| Hedef kelimesi 1–2 olan bulmaca | 34 | 70 | 109 | 92 |
| Zayıf bulmaca (kalite <0.65) | 11 | 12 | 25 | 15 |
| Kalite medyanı | 0.73 | 0.74 | 0.74 | 0.73 |
| Bulmacaya giremeyen hedef kelime | 258 | 395 | 551 | 569 |

## 250 ödünç kelime darboğazı neden kapatmıyor?

Ödünç kelimeler çarka kelime ekliyor. Ama bir hedef kelimenin bulmacaya girebilmesi için, **onun harflerinden** en az 4–5 kelime yazılabilmesi gerekiyor. 250 kelime 750 farklı harf kümesine yetmiyor. Tavan hesabı, yani tekrar sınırı olmadan bile ulaşılabilecek en yüksek kapsam:

| Kullanılabilen kelimeler | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Sadece kendi seviyesi | %48 | %36 | %35 | %30 |
| Kendi + %25 ödünç (senin kuralın, tekrar sınırı yok) | %63 | %73 | %69 | %60 |
| Kendi + komşu seviyelerin **tamamı** | %76 | %86 | %75 | %66 |
| A1–C1 havuzunun tamamı | %92 | %91 | %89 | %89 |

Ödünç alma kuralı gerçekten genişleme sağlıyor: sadece kendi kelimeleriyle %30–48 olan kapsamı %60–73'e çıkarıyor.

Sonra iki etki devreye giriyor:
- **3 kullanım sınırı:** Kapsamı %49–67'ye indiriyor. Bağlantı kelimeleri (kısa, sık harfli) 3 kullanımda tükeniyor.
- **Havuzun kendisi:** Komşu seviyelerin tamamını alsak bile kapsam %66–86'da kalıyor. `animal`, `album`, `adult` gibi kelimelerin harflerinden bu havuzda yeterli kelime çıkmıyor.

Yani bulmaca tek başına her kelimeyi öğretemiyor. Bu, eşleştirme fikrini güçlü şekilde destekliyor.

## Eşleştirme oyunu: puzzle ve eşleştirme sırayla

Ana sonuçla bir "ünite" planı çıkardım. Her ünite 1 bulmaca ve ardından 1 eşleştirme oyunu.

| | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Ünite (= bulmaca) | 199 | 185 | 267 | 246 |
| Bulmacaya giremeyen kelime | 258 | 395 | 551 | 569 |
| Eşleştirme başına düşen yeni kelime | 1.3 | 2.1 | 2.1 | 2.3 |

Bir eşleştirme 6 çiftten oluşur: bulmacadaki 3–4 hedef kelime (tekrar) ve bulmacaya giremeyen 2–3 kelime (yeni). Bu yapıyla **kapsam %100 olur**.

**Bu yaklaşımın getirdikleri:**
- Bulmacanın her kelimeyi öğretme yükü kalkıyor. Bulmaca kuralları kaliteye göre sıkı tutulabilir, çünkü kapsam artık eşleştirmenin işi.
- 8+ harfli kelimeler de müfredata girebilir. Şu an `game_eligible=0` oldukları için hiç öğretilmiyorlar. Seviye başına yaklaşık lexeme sayısı:

  | A1 | A2 | B1 | B2 |
  |---|---|---|---|
  | ~150 | ~350 | ~950 | ~1.300 |

  B1–B2'de bu, müfredatın neredeyse yarısı.
- Ek AI maliyeti yok. Eşleştirme için gereken çeviri ve tanım zaten 3. aşamada üretiliyor. Eşleştirme setleri de bulmacalar gibi deterministik Python'la kurulabilir.

**Dikkat edilecekler:**
- **Çeldirici çakışması:** Aynı eşleştirmede Türkçe karşılığı aynı ya da çok yakın iki sense olmamalı (kıyı / sahil gibi). Aynı lemmanın iki sense'i de aynı sete girmemeli.
- **Eşleştirme türü seviyeye göre değişebilir:**
  - A1–A2: İngilizce kelime ↔ Türkçe karşılık.
  - B1–B2: İngilizce kelime ↔ İngilizce tanım. Tanımlar da zaten üretiliyor.
- **Sıralama:** Önce bulmaca, sonra eşleştirme doğal bir ritim. Bulmacada bulunan kelimeler eşleştirmede pekişir, yeni kelimeler eşleştirmede tanıtılır. Sonraki ünitelerde yeni kelimeleri tekrar göstermek için ayrıca kural gerekir: her sense müfredat boyunca en az 3 kez görünsün. Bu olmazsa sadece eşleştirmede görülen kelimeler bir kez görülüp unutulur.
- **İlerde başka modlar:** Örnek cümlelerden boşluk doldurma yapılabilir; cümleler zaten var.

**Brief'e ve şemaya etkisi:** "Bulmacalar" yerine "üniteler" kavramı gelir. `content.db` şemasına iki tablo eklenir:

```sql
units(unit_id INTEGER PK, curriculum_id TEXT, seq INTEGER, kind TEXT,   -- 'puzzle' | 'match'
      puzzle_id INTEGER NULL)
unit_words(unit_id INTEGER, sense_id INTEGER, role TEXT)                -- 'new' | 'review'
```

Curriculum aşaması, her sense'in müfredatta hangi ünitelerde geçtiğini belirler.

## Öneriler

1. **Ana kurallar kalsın:** seviye başına 3 kullanım, %75/%25 kelime dağarcığı. Kapsamı tamamlama işini eşleştirmeye ver.
2. **Her bulmacada en az 2 hedef kelime** olsun. Maliyeti ~75 bulmaca. A2–B2'de 70–109 bulmacada sadece 1–2 hedef kelime var; bunlar o seviyenin bulmacası gibi hissettirmeyebilir.
3. **Eşleştirmeyi müfredata al:** üniteler ve "her sense en az 3 kez görünsün" kuralı. Bir sonraki adım olarak curriculum aşamasını bu yapıyla simüle edebilirim.
4. **Engelli kelime listesini `languages/en.yaml`'a taşı.** Eşleştirmede de uygulanmalı.
5. **Brief, `decisions.md` ve `validator.py` güncellensin.** Validator hâlâ bulmaca başına %75 kuralını uyguluyor.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `generate_puzzles_v2.py` | Üretici. Tek başına çalıştırılınca ana sonucu (`vocab_level3`) üretir. `--round3` bu raporun varyantlarını çalıştırır. |
| `out_v2/puzzles_vocab_*.db`, `samples_vocab_*.txt`, `stats_vocab_*.json` | Bu raporun çıktıları |

```bash
python puzzle_investigate/generate_puzzles_v2.py            # ana sonuç, ~25 sn
python puzzle_investigate/generate_puzzles_v2.py --round3   # bu rapordaki varyantlar
```
