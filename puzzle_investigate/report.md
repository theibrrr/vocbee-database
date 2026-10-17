# Bulmaca fizibilite raporu (A1–B2), 2026-09-27

**Soru:** Bugünkü lemma havuzu ve brief'teki kurallarla her seviyeden kaç bulmaca üretilebiliyor? Hangi kelimeler hiçbir bulmacaya giremiyor?

**Cevap:** Ana senaryoda **2.493 geçerli bulmaca** çıktı: A1 485, A2 636, B1 824, B2 548. Hepsi repodaki doğrulayıcıdan geçti. Asıl sorun bulmaca sayısı değil, **kapsam**. Her seviyedeki hedef kelimelerin %31–43'ü hiçbir bulmacaya giremiyor. Ayrıca havuzda oyuna girmemesi gereken kelimeler var: RAPE 25 bulmacada grid kelimesi olarak çıktı.

## Yöntem

- **AI kullanılmadı.** Senses aşaması sadece 100 lexeme için çalıştı, bu yüzden gerçek sense CEFR'leri yok. Onların yerine her lemma **tek bir sense** sayıldı; seviyesi, POS kayıtları arasındaki en düşük `source_cefr`.
- **Havuz:** `pipeline.db` içinde `game_length_ok=1` olan lemmalar (3–7 harf, a–z). Veritabanı salt okunur açıldı.
  - Ana senaryoda işlev kelimeleri (zamir, edat, bağlaç, belirteç, sayı, modal, ünlem) çıkarıldı.
  - Seviye başına lemma: A1 777, A2 826, B1 1.137, B2 1.112, C1 228.
  - C1 sadece iki yerde kullanıldı: B2 bulmacalarında "üst seviye" kelime olarak ve bonus kelime olarak.
- **Kurallar** `config.yaml` dosyasından okundu, brief'teki haliyle uygulandı:
  - Çark boyutu, en uzun kelimenin uzunluğuna eşit.
  - Hedef seviyeden en az `floor(n × 0.75)` kelime.
  - Sadece komşu seviyeler.
  - En fazla 1 üst seviye kelime.
  - A1'de alt seviye yok.
- **Çark başına kelime sayısı.** Bu benim varsayımım, brief'te yok:

  | Çark harfi | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|
  | En az | 3 | 3 | 4 | 5 | 5 |
  | En çok | 4 | 5 | 6 | 7 | 8 |

- **Her çark için:**
  1. Çarktan yazılabilen havuz kelimeleri bulundu.
  2. 40 farklı grid yerleşimi denendi.
  3. Kalite puanı en yüksek olan seçildi.
  4. Seçilen bulmaca repodaki `validate_puzzle` ile kontrol edildi. Bonus listesinin tam olması da kontrole dahildi.
- **Kalite puanı (0–1):** kesişim oranı %35, doluluk %25, kareye yakınlık %20, kelime sayısı %20. 0.65'in altı "zayıf" sayıldı.
- **Çark başına bir bulmaca.** Aynı harf kümesi aynı seviyede iki kez kullanılmadı.
- **Deterministik:** `random_seed=42` ile iki çalıştırmada aynı çıktı alındı (md5 aynı).

## Sonuçlar: 5 yapılandırma

| # | Yapılandırma | A1 | A2 | B1 | B2 | Toplam | Zayıf |
|---|---|---|---|---|---|---|---|
| 1 | Çark sadece hedef seviye kelimeden | 230 | 291 | 400 | 324 | 1.245 | 40 |
| 2 | 1 + az kullanılan kelimeyi öne al | 230 | 291 | 400 | 324 | 1.245 | 58 |
| **3** | **2 + çark herhangi bir izinli seviyeden çıkabilir (ana sonuç)** | **485** | **636** | **824** | **548** | **2.493** | **126** |
| 4 | 3 + işlev kelimeleri dahil | 618 | 643 | 875 | 561 | 2.697 | 133 |
| 5 | 3 + 5–7 harfli çarklarda 1 kelime daha az | 676 | 768 | 992 | 667 | 3.103 | 676 |

**Hedef kelime kapsamı:** Hedef seviyedeki lemmaların en az bir bulmacada hedef kelime olarak yer alma oranı.

| # | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| 1 | %55.9 | %57.3 | %57.0 | %51.8 |
| 3 | %69.0 | %64.4 | %63.1 | %56.7 |
| 4 | %75.9 | %64.5 | %64.3 | %57.2 |
| 5 | %80.3 | %69.0 | %68.4 | %62.0 |

## Ana sonucun detayı (yapılandırma 3)

| | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Hedef lemma | 777 | 826 | 1.137 | 1.112 |
| Denenen çark | 1.407 | 2.442 | 2.829 | 2.315 |
| **Geçerli bulmaca** | **485** | **636** | **824** | **548** |
| Zayıf (<0.65) | 24 | 35 | 34 | 33 |
| Kalite medyanı | 0.72 | 0.73 | 0.73 | 0.72 |
| Çark 4 / 5 / 6 / 7 harf | 57 / 120 / 134 / 174 | 31 / 76 / 191 / 338 | 27 / 59 / 251 / 487 | 16 / 33 / 147 / 352 |
| En sık kelime sayısı | 5 (103) | 5 (232) | 5 (273) | 5 (220) |
| Ortalama grid | 6.0×6.1 | 6.4×6.5 | 6.6×6.8 | 6.7×6.8 |
| Ortalama bonus | 7.9 | 10.6 | 11.3 | 12.7 |
| Grid kelimesi rolleri (hedef / alt / üst) | 2.394 / – / 388 | 2.718 / 805 / 299 | 3.667 / 992 / 394 | 2.298 / 892 / 86 |
| Kapsanan hedef lemma | 536 (%69) | 532 (%64) | 717 (%63) | 630 (%57) |

**Başarısız çarkların nedeni:**

| Neden | Açıklama | A1 | A2 | B1 | B2 |
|---|---|---|---|---|---|
| too_few_words | Çarktan en az kelime sayısı kadar kelime çıkmıyor | 577 | 423 | 751 | 888 |
| level_mix | Kelime yeterli ama %75 hedef kuralı tutmuyor | 177 | 696 | 570 | 360 |
| no_target_word | Çarkta hiç hedef seviye kelime yok | 168 | 687 | 684 | 519 |
| Yerleşim veya doğrulayıcı hatası | | 0 | 0 | 0 | 0 |

Yerleşim hiç darboğaz olmadı: kelimesi yeten her çark için geçerli bir grid bulundu.

## Bulgular

### 1. Kapsam sorunu: hedef kelimelerin üçte biri hiçbir bulmacaya giremiyor

Kapsanmayan kelimelerin **hiçbiri** üretilmiş bulmacaların çarklarından yazılamıyor. Bu kelimeler yerleştirme hatası yüzünden değil, kuralların kendisi yüzünden dışarıda kalıyor. Kendi çarklarının neden başarısız olduğuna bakınca:

| Neden | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| 1 kelime eksik | 68 | 41 | 93 | 111 |
| 2+ kelime eksik | 134 | 102 | 197 | 290 |
| Seviye karışımı kuralı | 33 | 147 | 125 | 77 |
| 3 harfli, başka çarka sığmıyor (box, jam) | 6 | 4 | 5 | 4 |

Örnekler:
- **2+ kelime eksik:** `animal` çarkından sadece mail ve man çıkıyor. `album`, `above` ve `adult` çarklarından ise hiç başka kelime çıkmıyor.
- **1 kelime eksik:** `afraid` çarkından air, fair ve far çıkıyor; 6 harfli çark için gereken 5 kelimeye 1 eksik kalıyor.
- **Seviye karışımı:** `author` çarkından 10 kelime çıkıyor ama çoğu A1 (hat, hot, out, rat). A2 bulmacasında hedef seviye oranı %75'e ulaşmıyor.

**Sebep:** "Sadece lemma" kuralı ile ~4.000 kelimelik havuz birleşince çark başına yazılabilen kelime sayısı düşüyor. Oyunun türü aynı olsa da Word of Wonders çok daha büyük bir sözlük kullanıyor.

### 2. Kısa kelimeler aşırı tekrar ediyor

Her çarkın en kolay yerleşen kelimeleri 3 harfli kelimeler. En uç örnekler:
- B1'de ERA 192 bulmacada, TIN 84, ANT 79 bulmacada geçiyor.
- A2'de NET 87, TIE 85 bulmacada geçiyor.

Buna karşılık kapsanan hedef kelimelerin yaklaşık yarısı sadece 1 bulmacada görünüyor. "Az kullanılanı öne al" dengelemesi (2 numaralı yapılandırma) bunu pek düzeltmedi: kısa kelimeler zaten birçok çarkın tek bağlantı noktası.

Bu, brief'teki "sık kelime daha çok bulmacada" kuralının tersi. ERA ve TIN gibi kelimeler sık oldukları için değil, harfleri uygun olduğu için tekrar ediyor. Üretimden sonra kelime başına üst sınır konmalı ya da müfredat seçimi tekrar hedeflerini gözetmeli.

### 3. Havuzda oyuna girmemesi gereken kelimeler var (acil)

Ana sonuçta:

| Kelime | Grid'de | Bonusta |
|---|---|---|
| RAPE | 25 | 85 |
| GAY | 10 | 17 |
| GUN | 14 | 22 |
| DAMN | 6 | 10 |
| PISS | 1 | 7 |
| SEX | 1 | 2 |
| QUEER | 0 | 1 |

Özel isim kaçakları da var: BRAD 1 grid, 13 bonus, CUBA başka bir çarkta. Bonus kelimeler "onaylı havuzdan otomatik" geldiği için oyuncu bunları hiçbir filtreye takılmadan görür.

**Öneri:** `languages/en.yaml` içine deterministik bir `game_blocklist` eklensin ve hem grid hem bonus havuzuna uygulansın. Ayrıca 2c oylamasındaki `game_eligible` tanımına "çocuk/aile için uygun değil" açıkça eklensin.

### 4. Bonus havuzu

Ortalama bonus sayısı 8–13; 7 harfli çarklarda 25'i geçebiliyor. Toplam 26.857 bonus kaydının 2.057'si C1 (87 farklı kelime: HART, REV, EARL…). C1 Openjam'den geldiği için bonus havuzunda en çok gürültü buradan geliyor. Bonusun sadece A1–B2 havuzundan gelmesi düşünülebilir.

### 5. İşlev kelimeleri

İşlev kelimelerini (she, his, and, from…) dahil etmek A1'i 485'ten 618 bulmacaya çıkarıyor, diğer seviyelere neredeyse etkisi yok. Öğrenme değerleri düşük olduğu için ana sonuçta hariç tuttum. Karar senin.

## Karar bekleyen konular

1. **Çark başına en az kelime sayısı.** Brief'te yok, benim varsayımım. 1 azaltmak (5 numaralı yapılandırma) bulmaca sayısını %25 artırıyor ve kapsamı 5–11 puan yükseltiyor. Ama zayıf bulmaca sayısı 126'dan 676'ya çıkıyor.
2. **Seviye karışımı.** A2 ve B1'de 700'e yakın çark sadece %75 kuralına takılıyor. Kural "hedef ≥ %60" olursa kapsam artar. İstersen bunu da ölçerim.
3. **Kapsam dışı kalan kelimeler** (seviye başına ~240–480). Seçenekler:
   - (a) Bu kelimeler müfredatta kalır ama sadece kart/tekrar modunda öğretilir.
   - (b) Çark boyutu en uzun kelimeden 1 fazla olabilir. Bu brief'e aykırı.
   - (c) Kabul edilir.
4. **Blocklist.** Tam üretimden önce eklenmeli.

## Sınırlar

- Gerçek sense seviyeleri geldiğinde tablo değişir. Bir lemmanın farklı seviyede birden fazla sense'i olabilir. `game_eligible=0` olan sense'ler havuzdan düşer.
- Bu rakamlar bir üst sınır tahmini değil, bugünkü verinin fotoğrafı.
- "Çark başına bir bulmaca" muhafazakâr bir varsayım. Aynı çarktan farklı kelime alt kümeleriyle ikinci bir bulmaca da üretilebilir, ama bu kapsamı artırmaz.

## Dosyalar

Hepsi bu klasörde; repodaki başka hiçbir dosyaya dokunulmadı.

| Dosya | İçerik |
|---|---|
| `generate_puzzles.py` | Üretici. `--study` 5 yapılandırmayı da çalıştırır; tek başına çalıştırılınca ana sonucu (3) üretir. |
| `out/puzzles_<yapılandırma>.db` | `content.db` şemasına benzer SQLite: `puzzles`, `puzzle_words`, `puzzle_bonus_words`. `sense_id` yerine `lexeme_id` ve `cefr` var. |
| `out/samples_<yapılandırma>.txt` | Her seviyeden en iyi, orta ve en zayıf örnek grid'ler |
| `out/stats_<yapılandırma>.json` | Tüm sayılar ve kapsanmayan kelime örnekleri |
| `out/failures_<yapılandırma>.csv` | Başarısız her çark, nedeni ve aday kelime sayısı |

Çalıştırmak için (repo kökünden, yaklaşık 40 sn / yapılandırma):

```bash
python puzzle_investigate/generate_puzzles.py           # ana sonuç
python puzzle_investigate/generate_puzzles.py --study   # 5 yapılandırmanın hepsi
```
