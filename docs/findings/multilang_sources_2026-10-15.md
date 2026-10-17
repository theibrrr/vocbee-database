# Çok dilli genişleme: veri kaynakları araştırması — 2026-10-15

Hedef: TR→EN'den sonra (1) EN→TR (İngilizce konuşanlar Türkçe öğrenir) ve (2) DE, ES, FR'nin hem ana dil hem hedef dil olarak eklenmesi.

## İki farklı iş türü

| İş | Ne gerekir | Maliyet (cost_model_multilang.md) |
|---|---|---|
| **A. Mevcut hedefe (EN) yeni ana dil** (DE/ES/FR konuşanlar İngilizce öğrenir) | Sadece çeviri aşaması; anlam + içerik hazır | ana dil başına ~$1,6–2,1 |
| **B. Yeni hedef dil** (TR, DE, ES, FR) | Kelime listesi + seviye, dil kuralları (yaml), morfoloji, artikel/cinsiyet, yeni prompt sürümleri, pilotlar | hedef başına ~$17–23 (4 ana dille) |

## Kaynak değerlendirmesi (lisans odaklı)

Kural (karar 1 ve 54'ten): uygulamaya giden veriyi belirleyen kaynaklar ticari kullanıma açık ve paylaşım-zorunluluğu (share-alike) olmayan lisanslı olmalı. Share-alike kaynaklar yalnızca **derleme sırasında kontrol** için (çekim tabloları, cinsiyet doğrulaması) kullanılır; içerikleri content.db'ye kopyalanmaz.

| Kaynak | İçerik | Lisans | Karar |
|---|---|---|---|
| [CEFRLex](https://cental.uclouvain.be/cefrlex/): FLELex (fr), ELELex (es), DAFlex (de) | Ders kitaplarından CEFR seviyesine göre kelime sıklıkları | CC BY-NC-SA 4.0 | ✗ Ticari kullanım yok. İleride yazarlardan ticari izin istenebilir; en değerli seviye kaynağı bu olurdu. |
| Goethe-Institut Wortliste (A1/A2/B1 PDF) | Sınav kelime listeleri | Telif hakkı Goethe-Institut | ✗ Kullanılmaz (çıkarılmış GitHub kopyaları da). |
| Instituto Cervantes PCIC, Profile Deutsch | Seviye envanterleri | Telif / ticari | ✗ |
| [Leipzig Corpora Collection](https://wortschatz.uni-leipzig.de/en/usage) | Sıklık listeleri (de, es, fr, tr) | CC BY, ama "ticari kullanım yazılı izin olmadan yasak" | ✗ (izin alınırsa ✓) |
| [Kelly listeleri](https://spraakbanken.gu.se/en/resources/kelly) | CEFR seviyeli listeler | CC BY-SA / CC BY | DE/ES/FR/TR yok (IT var — ileride) |
| [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (OpenSubtitles) | Kelime biçimi sıklığı | İçerik CC BY-SA 4.0 | ⚠ Share-alike; Openjam ile aynı risk. Kullanılmadı. |
| wordfreq | Çok kaynaklı sıklık | Veri CC BY-SA 4.0; artık güncellenmiyor | ⚠ Aynı sebeple kullanılmadı. |
| **[Tatoeba](https://tatoeba.org/downloads)** | Dil öğrenenler için cümleler: de ~12 MB, tr/es/fr benzer (bz2) | **CC BY 2.0 FR** (bir kısmı CC0) | ✓ **Ana sıklık sinyali.** Günlük dil, öğrenici odaklı; lemma sıklığını biz hesaplıyoruz. Atıf: Tatoeba. |
| **Kendi verimiz** (senses_propose.v5 parmak izleri + TR çevirileri) | Her İngilizce anlamın tr/de/es/fr karşılığı ve seviyesi | Bizim | ✓ **Kavram köprüsü**: aday liste + miras seviye. |
| [UniMorph](https://github.com/unimorph) deu/spa/fra/tur | Çekim tabloları (deu: 28.989 isim, 6.810 fiil, 519.143 biçim) | CC BY-SA 3.0 | ✓ Sadece derleme kontrolü (cloze, kelime ailesi). |
| [wiktextract / kaikki.org](https://kaikki.org/dictionary/rawdata.html) dil sürümleri | Sözlük maddeleri: tür, cinsiyet etiketleri, çekimler (de 294 MB, es 98 MB, fr 703 MB, tr 42 MB gz) | Vikisözlük: CC BY-SA + GFDL | ✓ Sadece derleme kontrolü (artikel/cinsiyet doğrulama, çekimler). |
| [simplemma](https://pypi.org/project/simplemma/) | Lemmatizer (de 0,97, es 0,93, fr 0,96, tr 0,92 doğruluk) | Kod MIT; veri ODbL / CC BY 4.0 vb. | ✓ Araç (sıklık listesini lemma bazına çevirmek). |
| [zeyrek](https://pypi.org/project/zeyrek) / [zemberek-python](https://www.pypi.org/project/zemberek-python) | Türkçe biçimbilim (analiz + lemma) | MIT / Apache 2.0 | ✓ Araç: Türkçe cloze ve kelime ailesi kontrolü. |
| Türkçe seviyeli kelime listeleri | Sadece akademik tezler (YÖK açık erişim) | Açık lisanslı veri seti yok | — Türkçe seviyesi köprüden + sıklıktan gelecek. |

## Yöntem: yeni hedef dil için kelime listesi

1. **Köprü adayları** (`tools/bridge_candidates.py`): İngilizce anlamların parmak izi karşılıkları (de/es/fr/tr) + content.db çevirileri (tr). Her aday, karşılık olduğu anlamların en düşük seviyesini miras alır.
2. **Sıklık** (`tools/build_freq_tatoeba.py`): Tatoeba cümlelerinden lemma sıklığı. Köprüde olmayan ama sık kullanılan kelimeler eklenir (dile özgü kelimeler, dilbilgisi kelimeleri).
3. **Eleme:** özel isimler (cümle içinde büyük harfle yazılanlar), çok kelimeli ifadeler (çarka değil eşleştirmeye), çekimli biçimler, kaba kelimeler.
4. **Seviye çapası:** köprü seviyesi; köprüde yoksa sıklık sırası kovası (kovaların sınırları köprüdeki A1/A2/B1/B2 kelimelerinin Tatoeba sıralarına göre kalibre edilir).
5. **Anlam aşaması** her zamanki gibi: iki model önerir, oylar, hakem karar verir; seviye çapa olarak verilir (CEFR-J'de olduğu gibi).

## Şimdiden çıkan sonuç: Türkçe hedef dil için aday liste (API yok, $0)

`data/derived/bridge/tr_from_en.tsv` — content.db'deki 20.417 Türkçe çeviriden:

| Miras seviye | Aday ifade | Tek kelime, 3–7 harf (çarka uygun) |
|---|---|---|
| A1 | 1.364 | 934 |
| A2 | 2.321 | 1.174 |
| B1 | 3.523 | 1.422 |
| B2 | 3.725 | 1.043 |
| **Toplam** | **10.933** | **4.573** |

Not: çok kelimeli ifadeler ("terk etmek") ve -mak/-mek mastarları dahil; Türkçe hedef için fiil lemması mastar mı kök mü olacak (çarkta GEL mi GELMEK mi) ürün kararı.

DE/ES/FR köprü listeleri `pipeline_v2.db` gerektirdiği için yerelde üretilecek: `python tools/bridge_candidates.py`.

## Yeni hedef diller için açık ürün kararları

1. **Çark harfleri:** ES (ñ, á é í ó ú ü), FR (é è ê à â ç ô û ï œ…), DE (ä ö ü ß), TR (ç ğ ı ö ş ü). Aksanlı harf çarkta ayrı harf mi, yoksa çarkta aksansız yazılıp ızgarada aksanlı mı gösterilecek? (Words of Wonders'ın İspanyolca/Fransızca sürümleri aksanları atar.) Almancada ß → büyük harfte "SS" mi, "ẞ" mi?
2. **Türkçe fiiller:** çarkta mastar (GELMEK) mi, kök (GEL) mi? Uzunluk sınırı (3–7) mastarlarla çok daralır.
3. **Artikel:** DE/ES/FR isimlerinde artikel ipucunda ve özette gösterilsin mi (der Tisch / la mesa / la table)? Şema hazır (`senses.grammar`).
4. **Almanca birleşik isimler:** 7 harf sınırı birçok A1 kelimesini (Kühlschrank) çarktan çıkarır → eşleştirme payı büyür.
5. **Seviye kaynağı:** köprü + sıklık yeterli mi, yoksa CEFRLex/Leipzig için ticari izin istenecek mi?

## Önerilen sıra

1. **A işi: EN hedef × DE/ES/FR ana dil** (~$6 toplam). Hızlı kazanç; ayrıca DE/ES/FR köprüsünü gerçek çevirilerle güçlendirir.
2. **TR hedef (EN ana dil):** köprü hazır. Gerekenler: `languages/tr.yaml` hedef dil alanları, Türkçe morfoloji modülü (zeyrek), Türkçe prompt sürümleri, pilotlar.
3. **DE / ES / FR hedef:** kaynakları indir → köprü + sıklık → dil yaml + morfoloji + artikel → pilotlar.

## İndirme durumu

Bu araştırma bulut oturumunda yapıldı; o ortam veri sitelerine (Tatoeba, kaikki, GitHub) erişemiyor. İndirme yerelde yapılır:

```bash
pip install -r requirements-multilang.txt
python tools/fetch_sources.py --list
python tools/fetch_sources.py tatoeba unimorph                 # ~100–150 MB
python tools/fetch_sources.py wiktextract --langs tr de es     # fr 703 MB, gerektiğinde
python tools/reduce_wiktextract.py de                          # (es, fr, tr)
python tools/build_freq_tatoeba.py de es fr tr en
python tools/bridge_candidates.py                              # pipeline_v2.db gerekir
```

Her indirilen dosyanın URL'si, tarihi ve sha256'sı `data/raw/<kaynak>/SOURCE.json`'a yazılır. Büyük ham dosyalar git'e girmez; SOURCE.json ve türetilmiş küçük tablolar (`data/derived/freq`, `data/derived/bridge`) girer.
