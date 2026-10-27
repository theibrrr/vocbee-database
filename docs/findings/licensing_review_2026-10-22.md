# Lisans incelemesi: uygulamada ticari kullanım (2026-10-22)

Kullanıcının sorusu: "App'te ve veritabanında kullanılan kaynaklar ve kelimeler… hepsini mobil uygulamamda ticari amaçla kullanabilir miyim? Her şey legal olarak temiz olmalı."

Kapsam: content.db'ye giren her şey (kelime seçimi, seviyeler, sıklık, cinsiyet, tanım, örnek, çeviri, ipucu, bulmaca), bunları üreten araçlar ve modeller, uygulamanın paketlediği dosyalar. Önceki araştırma: `commercial_wordlists_2026-10-17.md`. Bu belgede her lisans birincil kaynağından yeniden kontrol edildi.

> Bu bir hukuk görüşü değil. Yayından önce özellikle bölüm 3'teki iki madde için bir avukata ya da ilgili şirkete danışılması önerilir.

## 1. Özet

| | Durum |
|---|---|
| Kelime listesi ve seviyeler (CEFR-J, Tatoeba, Common Voice, Ngram, Wikidata, Zemberek) | **Temiz.** Atıfla ticari kullanım serbest; share-alike yok. Atıf metinlerinde küçük düzeltmeler önerilir (bölüm 4). |
| DEV ONLY listeler (FLELex, ELELex, Goethe …) | **Uygulamaya girmiyor.** Aday üretiminde okunmuyor; `content_dev.db` yalnızca ES/FR dil satırı içeriyor. |
| Openjam / wordfreq (CC BY-SA) | **Temizlendi.** Pipeline'da kaynağı olan satır kalmadı (`lexeme_sources`'ta 0). |
| OpenAI ve DeepSeek çıktıları (anlam, tanım, örnek, çeviri) | **Temiz.** Çıktılar müşteriye ait ya da devredilmiş. DeepSeek, son kullanıcıya "AI ile üretildi" bilgisinin verilmesini istiyor. |
| **Claude incelemesi (Pro plan, Claude Code)** | **Açık soru.** Bize gösterilen tüketici koşullarında "Non-commercial use only" maddesi var. Bölüm 3.1. |
| **simplemma sözlükleri** (sıklık sayımında lemma bulmak için) | **Düşük risk.** Bir kısmı ODbL ve Vikisözlük kaynaklı. Uygulamaya gitmiyor ama ODbL'nin bildirim şartı için bir satır atıf eklemek ucuz bir önlem. Bölüm 3.2. |
| Uygulama: yazı tipleri ve açık kaynak paketler | **Eksik var.** OFL lisans metinleri ve Flutter paket lisansları uygulamada gösterilmiyor. Bölüm 5. |

## 2. Kaynak kaynak (EN, TR, DE)

| Kaynak | Ne için | Lisans (birincil kaynak, 2026-10-22) | Ticari | Yükümlülük |
|---|---|---|---|---|
| **CEFR-J Vocabulary Profile 1.5** | EN A1–B2 kelimeleri ve seviyeleri. TR/DE seviyeleri buradan kavram köprüsüyle miras alındı. | [Repo README](https://github.com/openlanguageprofiles/olp-en-cefrj): "can be used for research and commercial purposes with no charge, provided that you cite the dataset properly". [cefr-j.org](https://cefr-j.org/download.html): ticari kullanım ücretsiz ve atıfla; listeyi değiştirip yeni liste yapmak serbest, kaynak gösterilmeli. Ücret yalnızca proje ekibinden danışmanlık istenirse. | Evet | Atıf (liste adı, sürüm, derleyen, URL, indirme tarihi) |
| Octanove C1/C2 (aynı repo) | **Kullanılmıyor** | CC BY-SA 4.0 | – | – |
| **Tatoeba** | Sıklık sayımı (5 dil); ES/FR'de artikel ve dönüşlü fiil kanıtı | [İndirmeler](https://tatoeba.org/en/downloads): "released under CC BY 2.0 FR", bir kısmı CC0 | Evet | Atıf. Cümleleri dağıtmıyoruz, yalnızca sayıyoruz. |
| **Mozilla Common Voice cümleleri** | Sıklık sayımı | [README](https://github.com/common-voice/common-voice): `/server/data` metinleri, Vikipedi'den alınanlar dahil, CC0. Europarl dosyaları indirilmedi. | Evet | Yok (atıf nezaketen) |
| **Google Books Ngram 2020** | Sıklık sayımı (en, de, es, fr; TR yok) | [datasetsv3](https://storage.googleapis.com/books/ngrams/books/datasetsv3.html): "This compilation is licensed under a Creative Commons Attribution 3.0 Unported License" | Evet | Atıf |
| **Wikidata Lexemes** | Lemma, sözcük türü, cinsiyet, çekimli biçimler; export'ta isim tanıma (karar 74) | [Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing): Lexeme namespace dahil bütün yapısal veri CC0 | Evet | Yok |
| **Zemberek** (zeyrek paketiyle) | TR lemma doğrulama ve özel isim ayıklama | [zemberek-nlp](https://github.com/ahmetaa/zemberek-nlp): Apache 2.0. [zeyrek](https://github.com/obulat/zeyrek): MIT. | Evet | Yalnızca derleme aşamasında kullanılıyor, uygulamaya gitmiyor; dağıtım yükümlülüğü yok |
| **simplemma** | Sıklık sayımında kelimeyi lemmaya çevirmek | Kod MIT. [Sözlük kaynakları](https://github.com/adbar/simplemma): Měchura lemma listeleri (ODbL), Kaikki/Vikisözlük, FreeLing, spaCy, UniMorph, Wikinflection (CC BY 4.0). TR verisi lisansı belirtilmemiş bir tezden. | Bölüm 3.2 | Bölüm 3.2 |
| **Kendi verimiz** | Kavram köprüsü, model kararları, bulmacalar | Bizim | Evet | – |

## 3. Açık sorular

### 3.1 Claude incelemesi Pro planıyla yapıldı

- [Claude Code belgeleri](https://code.claude.com/docs/en/legal-and-compliance): Free, Pro ve Max kullanıcılarına **Consumer Terms** uygulanıyor. Team, Enterprise ve API kullanıcılarına **Commercial Terms** uygulanıyor.
- Bize gösterilen [Consumer Terms](https://www.anthropic.com/legal/consumer-terms) sürümü (yürürlük 8 Ekim 2025):
  - AB/İsviçre'de oturan tüketiciler için, sözleşme tarafı Anthropic Ireland.
  - Bölüm 11'de "Non-commercial use only" başlığı altında: "You agree that you will not use our Services for any commercial or business purposes".
  - Bölüm 4: çıktılar üzerindeki haklar kullanıcıya devrediliyor, ama "subject to your compliance with our Terms".
- Arşivdeki İngiltere sürümünde de aynı madde var ([2024](https://www.anthropic.com/legal/archive/5efdead9-86f7-429b-95fb-b86b06beb3e6)).
- Diğer ülkeler için güncel sürümü doğrudan göremedim. Hangi sürümün geçerli olduğu kullanıcının oturduğu yere bağlı.
- Tüketici tanımı "ticari işi dışında hareket eden" kişi. Ticari bir uygulama için içerik üretmek bu tanımın dışına düşebilir.
- **Etkisi:** Claude'un önerdiği ve uygulanan ~5.300 düzeltme var: EN 1.0 için 1.220; karar 66'da TR 1.627 + 96 ve EN 261 + 3; karar 69 ve 71'de DE 1.535 + 54 ve Almanca çeviriler 547 + 11. Ayrıca bundan sonraki Claude incelemeleri (kalan DE çevirileri, ES, FR) de etkileniyor.
  - Bu bir telif değil sözleşme meselesi. Düzeltmelerin çoğu tek kelimelik karşılık ya da kısa tanım; kendi başına telif koruması zayıf.
  - Ama koşullara uymamak çıktı haklarının devrini koşula bağlıyor.
- **Seçenekler:**
  1. Anthropic destek ekibine yazılı soru: "Pro planla bir ticari uygulamanın içeriğini incelettim, bu kullanım izinli mi?" Cevap yazılı olarak saklanır.
  2. Bundan sonraki Claude işleri Commercial Terms altında yapılır: API anahtarıyla Claude Code ya da Team plan. API'de maliyet token başına ödenir; DE kalan inceleme için ayrıca hesaplanmalı.
  3. Geçmiş düzeltmeler için avukat görüşü alınır.

### 3.2 simplemma sözlükleri

- simplemma yalnızca derleme aşamasında, derlem cümlelerindeki kelimeleri lemmaya çevirip saymak için kullanıldı. Ne sözlüğü ne de çıktısı olduğu gibi uygulamaya gidiyor. Uygulamaya giden şey bizim kelime seçimimiz ve sıklık sıramız.
- **ODbL**, veritabanından üretilen bir eseri ("Produced Work") kamuya sunarken veritabanının kullanıldığını belirten bir bildirim istiyor. Share-alike yalnızca türetilmiş veritabanları için geçerli; kelime sayımları buna girmiyor.
- **Vikisözlük (CC BY-SA)** verisinde tek tek biçim → lemma eşlemeleri olgu, telif konusu değil. Ama AB'de veritabanı hakkı tartışmalı bir alan.
- **TR verisi** lisansı belirtilmemiş bir tez listesinden geliyor. TR sayımında Zemberek de kullanıldı.
- **Öneri:**
  - Ucuz yol: attributions'a bir satır ekle. Örneğin: "Lemmatization during frequency counting: simplemma (MIT) and its data, incl. lemmatization lists by Michal Měchura (ODbL)."
  - Tamamen temiz yol: sıklık sayımlarını CC0 ve Apache verisiyle yeniden yap (Wikidata biçimleri ve Zemberek), sonra kelime seçimi ve seviyeleri karşılaştır. API'siz bir iş; Ngram akışı ~40 dakika. Seçilen kelimeler değişirse karar gerekir.

## 4. Atıf satırlarında önerilen düzeltmeler (content.db `attributions`)

- **CEFR-J:** citation "Retrieved from http://www.cefr-j.org/download.html on 1/20/2020" repo README'sinden kopyalanmış. Bizim gerçek kaynağımız GitHub ve indirme tarihimiz 2026-09-26. Doğrusu:
  > The CEFR-J Wordlist Version 1.5. Compiled by Yukio Tono, Tokyo University of Foreign Studies. Retrieved from https://github.com/openlanguageprofiles/olp-en-cefrj on 2026-09-26.
- **Tatoeba ve Google Books Ngram:** CC BY, lisans bağlantısının verilmesini istiyor. Satırlara ekle:
  - Tatoeba: https://creativecommons.org/licenses/by/2.0/fr/
  - Google Books Ngram: https://creativecommons.org/licenses/by/3.0/
- **Zemberek:** isteğe bağlı nezaket satırı.
- **simplemma:** bölüm 3.2.
- **AI bildirimi:** DeepSeek koşulları ([Open Platform Terms](https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html), madde 8.1, yürürlük 29 Nisan 2026) son kullanıcıya içeriğin AI ile üretildiğinin açıkça söylenmesini istiyor. Mevcut "wabeely" satırı bunu söylüyor ("two independent AI models + arbiter + Claude review"). Daha açık bir cümle önerilir, örneğin: "Definitions, example sentences, translations and hints are AI-generated and were reviewed."

## 5. Uygulama tarafı (vocbee-app; bu repodan yazılmadı)

- **Yazı tipleri (Baloo 2, Nunito, SIL OFL 1.1):** ticari kullanım ve uygulamaya gömme serbest.
  - OFL, font dağıtılırken telif bildirimi ve lisans metninin de verilmesini istiyor.
  - `assets/fonts/*-OFL.txt` dosyaları depoda var ama pubspec'te asset olarak paketlenmiyor. Kredi ekranında sadece "SIL Open Font License 1.1" yazıyor.
  - Öneri: OFL metinlerini `LicenseRegistry.addLicense` ile ekle.
- **Flutter ve paket lisansları:** Flutter (BSD) ve kullanılan paketlerin çoğu (MIT/BSD/Apache) lisans bildiriminin dağıtılmasını istiyor.
  - Uygulamada `showLicensePage` ya da `LicensePage` yok.
  - Öneri: kredi ekranına "Açık kaynak lisansları" bağlantısı ekle. Flutter bunları otomatik toplar.
- **`content_dev.db`:** pubspec'te "Remove before release" notuyla paketleniyor. İçeriği temiz (gerçek veri ve ES/FR dil satırları), ama yayından önce çıkarılmalı.
- **Ses efektleri:** kendi aracımızla üretildi (`tool/make_sfx.py`).

## 6. ES ve FR

Pipeline'ları hazır ama tam üretim yapılmadı (yalnızca pilotlar).

| Kaynak | ES | FR | Durum |
|---|---|---|---|
| Aday listesi | `candidates_es` | `candidates_fr` | EN/TR/DE ile aynı lisanslı girdiler: köprü (CEFR-J), Tatoeba, Common Voice, Ngram, Wikidata. Pipeline DB'lerinde başka kaynak yok. |
| Artikel / dönüşlü fiil kanıtı (`corpus_grammar.py`) | Tatoeba + Common Voice | Tatoeba + Common Voice | Temiz (CC BY + CC0) |
| Cinsiyet | Wikidata | Wikidata | CC0. FR'de kapsam zayıf; eksikler derlemdeki artikel sayımıyla dolduruldu. |
| CEFRLex (ELELex, FLELex) | `data/raw/a1/es` | `data/raw/a1/fr` | **CC BY-NC-SA, kullanılamaz.** Yalnızca karşılaştırma ölçümünde kullanıldı (bulgu 2026-10-17, bölüm 3b), seçime girmedi; kod okumuyor (kontrol edildi). Ticari bir CEFR listesi bulunamadı; izin e-postası taslağı hazır. |
| simplemma (es, fr) | Měchura ODbL ve Vikisözlük | aynı | Bölüm 3.2 |
| Gelecekteki model çıktıları | DeepSeek, OpenAI | aynı | Temiz. Claude incelemesi için bölüm 3.1. |

ES ve FR'de ek bir lisans sorunu yok. Uygulanacak önlemler EN/TR/DE ile aynı.

## 7. Model çıktıları

| Sağlayıcı | Koşul | Ticari kullanım |
|---|---|---|
| OpenAI API ([Services Agreement](https://openai.com/policies/services-agreement/), yürürlük 1 Ocak 2026) | 4.1: "Customer … owns all Output. OpenAI hereby assigns to Customer all OpenAI's right, title, and interest, if any, in and to Output." | Evet |
| DeepSeek Open Platform (yürürlük 29 Nisan 2026) | 4.2: çıktılar üzerindeki haklar kullanıcıya devrediliyor; türev ürün geliştirme açıkça sayılmış. 8.1: son kullanıcıya AI bildirimi. 5.2: DeepSeek markası izinsiz kullanılamaz. | Evet, bildirimle |
| Anthropic Claude (Pro, Consumer Terms) | Bölüm 3.1 | Açık soru |

Not: AI çıktıları birçok ülkede telif korumasına girmeyebilir. Bu, içeriği kullanmamızı engellemez; yalnızca başkalarının kopyalamasına karşı koruma zayıf olur. Kelime seçimi, düzenleme ve insan incelemesi veritabanı korumasını güçlendirir.
