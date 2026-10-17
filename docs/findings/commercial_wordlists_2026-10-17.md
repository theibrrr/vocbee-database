# Ticari kullanıma uygun kelime listeleri (A1–C1, 5 hedef dil) — 2026-10-17

> Görev 1 raporu (`docs/task_full_multilang_db.md`). API kullanılmadı, maliyet $0.
> Kural: uygulamaya giden seçimi belirleyen kaynakta **ticari kullanım serbest** olmalı ve **share-alike olmamalı**.
> İzin e-postası taslakları: `docs/findings/permission_emails_2026-10-17.md`.

## Özet

1. **DE, ES, FR, TR için ticari kullanıma uygun hazır bir CEFR listesi yok.** Önceki araştırmada elenenlerin hepsi hâlâ uygun değil. Yeni bulunan GerVLPro (Almanca, 2026) lisans belirtmiyor.
2. **Önerilen yöntem uygulandı ve aday listeleri çıktı:**
   - Kavram köprüsü (kendi verimiz; seviye CEFR-J'den miras);
   - lisanslı sıklık: Tatoeba (CC BY), Common Voice (CC0) ve Google Books Ngram (CC BY 3.0; TR hariç);
   - sözlük doğrulaması: Wikidata Lexemes (CC0) ve Zemberek (Apache 2.0).
3. **Çekirdek aday sayıları:** TR 9.859, DE 9.133, ES 8.989, FR 8.712. EN için C1 1.500 (Openjam'in yerine). Kullanıcının örnek incelemesinden sonra 5 düzeltme uygulandı (bölüm 3c).
   - Hedeflenen 5.000–8.000'in biraz üstünde. Anlam aşaması (iki model oyu) bir kısmını eleyecek.
4. **Cinsiyet:** Wikidata (CC0), DE/ES/FR isimlerinin %99'unda cinsiyet veriyor (DE 4.857 / 4.878). Artikel için Vikisözlük'e (CC BY-SA) gerek kalmıyor.
5. **Kullanıcı kararları (2026-10-17):**
   - Common Voice Vikipedi cümleleri dahil.
   - Google Books Ngram indirildi.
   - C1 kotası 1.500/dil.
   - Kuyruk girmez.

   İzin e-postaları açık (bölüm 3b'de CEFRLex'in olası etkisi ölçüldü).

## 1. Kaynak tablosu (lisanslar birincil kaynaktan, 2026-10-17)

### Kullanılabilir (seçimi belirleyebilir)

| Kaynak | İçerik | Lisans (birincil kaynak) | Diller | Kullanım |
|---|---|---|---|---|
| **CEFR-J 1.5** | EN A1–B2 lemma + seviye | Atıfla ticari serbest ([repo](https://github.com/openlanguageprofiles/olp-en-cefrj)) | en | Zaten kullanımda; köprü seviyelerinin kaynağı |
| **Kendi verimiz** (`pipeline_v2.db` parmak izleri + content.db çevirileri) | EN anlamlarının tr/de/es/fr karşılıkları | Bizim | tr de es fr | Kavram köprüsü: aday listesi ve miras seviye |
| **Tatoeba** | Öğrenici odaklı cümleler | CC BY 2.0 FR, bir kısmı CC0. [downloads](https://tatoeba.org/en/downloads): "released under CC BY 2.0 FR". [terms](https://tatoeba.org/en/terms_of_use): "not generally opposed to … commercial purposes" | 5 dil | Ana sıklık sinyali (ağırlık 0,5) |
| **Common Voice cümleleri** | Gönüllü cümleleri + Vikipedi'den seçilmiş cümleler | CC0. [README](https://github.com/common-voice/common-voice): `/server/data` metinleri CC0; `server/data/en/LICENSE` = CC0 1.0. `europarl-*.txt` hariç (indirilmedi) | 5 dil | İkinci sıklık sinyali (ağırlık 0,25) |
| **Wikidata Lexemes** | Lemma, sözcük türü, cinsiyet, çekimli biçimler | CC0 ([Licensing](https://www.wikidata.org/wiki/Wikidata:Licensing): Lexeme namespace dahil) | de 242k, es 68k, en 99k, fr 31k, tr 2k lexeme | Lemma doğrulama, özel isim ve çekimli biçim ayıklama, cinsiyet |
| **Zemberek sözlüğü** (zeyrek paketi içinde) | Türkçe kök sözlüğü + özel isim listeleri | Zemberek Apache 2.0, zeyrek MIT | tr (21k isim, 5k sıfat, 3,5k fiil, 61k özel isim) | Türkçe lemma doğrulama ve özel isim ayıklama |
| **Google Books Ngram 2020** | Kitap 1-gram sıklıkları | CC BY 3.0. [datasetsv3](https://storage.googleapis.com/books/ngrams/books/datasetsv3.html) ve dil sayfaları: "This compilation is licensed under a Creative Commons Attribution 3.0 Unported License" | en, de, es, fr (**tr yok**) | Üçüncü sıklık sinyali (ağırlık 0,25). 19 GB akış halinde işlendi, ham dosya saklanmadı (1980+ yılları). |

### Uygun değil (yeniden kontrol edildi)

| Kaynak | Durum (2026-10-17) |
|---|---|
| CEFRLex: FLELex, ELELex, DAFlex (UCLouvain) | İndirme sayfaları: **CC BY-NC-SA 4.0** (değişmedi). İzin istenebilir: Prof. Thomas François. |
| Leipzig Corpora Collection | Kullanım şartları: indirmeler CC BY, ama "commercial use … prohibited without the written consent". Sayfa bot korumalı (Anubis), metin arama sonuçlarından doğrulandı. Yazılı izin istenebilir. |
| Kelly listeleri | DE/ES/FR/TR yok. EN listesi ([ssharoff.github.io/kelly](https://ssharoff.github.io/kelly/)) lisans belirtmiyor; Yunanca ve İsveççe CC BY-NC-SA. |
| FrequencyWords (OpenSubtitles) | README: "CC-by-sa-4.0 for content". LICENSE dosyası MIT, ama yalnızca kodu kapsıyor. |
| wordfreq | README: veri CC BY-SA 4.0; güncellenmiyor. Openjam C1 seviyeleri buradan geliyor. |
| Lexique 4 (fr) | lexique.org: "Partage dans les mêmes conditions 4.0". Bağlantı ise CC BY-NC 4.0'a gidiyor; her iki durumda da uygun değil. |
| SUBTLEX-DE | CC BY-NC-ND 3.0 (OSF aynası). |
| DeReWo (IDS Mannheim) | "Freeware değil", eski sürüm CC BY-NC-ND 3.0 DE. |
| GerVLPro (DE A1–C2, LREC 2026) | [Repo](https://github.com/noahmanu/gervlpro) lisans belirtmiyor, bu yüzden kullanılamaz. Yazarlara sorulabilir. |
| TS Corpus word list (tr) | Sayfada "MIT" rozeti var. Ama yalnızca kelime biçimleri var (lemma ve seviye yok), indirmek Google girişi istiyor, lisans metni yok. Kullanılmadı. |
| Goethe, Profile Deutsch, PCIC (Cervantes), Türkçe tez listeleri | Telifli. |
| UniMorph, Vikisözlük (wiktextract) | CC BY-SA. Daha önce kararlaştırıldığı gibi yalnızca derleme kontrolü için. Cinsiyet artık Wikidata'dan geliyor. |
| Universal Dependencies (de/fr/es) | Eski sürümlerde çoğu NC; aday üretiminde gerekmedi. |

## 2. Yöntem (uygulandı: `tools/build_candidates.py`)

1. **Köprü** (`tools/bridge_candidates.py`): EN A1–B2 anlamlarının tr/de/es/fr karşılıkları.
   - Kelime, karşılık olduğu anlamların en düşük seviyesini miras alır.
   - Köprüdeki "C1" seviyeleri Openjam'den geldiği için seviye miras alınmaz.
2. **Sıklık:** Tatoeba, Common Voice ve Ngram'de (TR'de Ngram yok) simplemma ile lemma sayımı yapılır.
   - Birleşik skor: milyon başına sıklıkların ağırlıklı geometrik ortalaması.
   - Sıralama sadece geçerli lemmalar üzerinde yapılır (sözlükte var, özel isim değil, kısaltma değil).
3. **Seviye çapası:**
   - Sıklık kovaları EN'in kelime dağılımına göre: A1 970, A2 1.408, B1 2.116, B2 2.188 (content.db).
   - Köprüdeki kelime kendi köprü seviyesini alır. Sıklık en fazla bir seviye oynatabilir ve sonuç en fazla B2 olur.
   - Köprüde olmayan kelime sıklık kovasını alır. Bunlar dile özgü kelimeler: DE doch, FR ça, TR birbiri.
   - **C1:** B2 sınırından sonraki en sık, listede olmayan lemmalar; kota 1.500.
   - Bu sadece çapa. Son seviyeyi anlam aşamasında iki modelin oyu verir.
4. **Temizlik:**
   - Özel isim:
     - Wikidata ya da Zemberek'te yalnızca proper noun olarak geçiyorsa;
     - DE dışı dillerde cümle içinde ≥ %60 büyük harfle yazılıyorsa.
   - Kısaltma ve rakam.
   - Çekimli biçim: Wikidata'da yalnızca başka bir lemmanın biçimi olarak geçiyor ve simplemma da başka bir lemma veriyorsa.
   - Ek parçaları (`-a`, `-ir`).
   - Hiçbir lisanslı kaynağın doğrulamadığı köprü kelimeleri.
5. **Çekirdek / kuyruk:** köprüde B1–B2 olup lisanslı derlemlerin hiçbirinde sık geçmeyen kelimeler (sıra > C1 bandı) **kuyruk** olarak ayrıldı.
   - Örnekler: nadir eşanlamlılar ve uzun birleşik kelimeler (Münzprägeanstalt, Servierwagen, admirativamente).
   - Dosyada `tier=tail` olarak duruyorlar, çekirdek sayıma girmiyorlar.
6. **Dönüşlü fiiller:** köprüdeki ES mudarse, FR se fissurer ve DE sich verbeugen temel fiile bağlanır (mudar, fissurer, verbeugen). Dönüşlü kullanımın ayrı bir anlam olup olmadığına anlam aşaması karar verir.
7. **Türkçe:**
   - simplemma fiilleri köke indiriyor (gelmek → gel). Kök, kendi başına bir kelime değilse mastara eşlenir. Örneğin "bile" bilemek'e eşlenmez.
   - Kesme işaretinden sonraki ekler sayılmıyor (Tom'un → Tom).
   - Türetilmiş kelimeler (koşucu, gizlenmek) Zemberek kök sözlüğünde yok. Zemberek çözümleyicisi tanıyorsa geçerli sayılır (`derived` bayrağı).

## 3. Aday sayıları (çekirdek, `data/derived/candidates/<dil>.tsv`)

| Hedef | A1 | A2 | B1 | B2 | C1 | Çekirdek | Tek kelime | Çarka uygun (3–7) | Cinsiyetli isim | Kuyruk | Elenen |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **EN** | (970) | (1.408) | (2.116) | (2.188) | **1.500** | 1.500 yeni | 1.500 | 833 | — | — | — |
| **TR** | 1.268 | 2.440 | 2.208 | 2.443 | 1.500 | 9.859 | 9.223 | 7.276 | — | 5.350 | — |
| **DE** | 856 | 1.576 | 2.475 | 2.726 | 1.500 | 9.133 | 9.115 | 3.897 | 4.835 | 2.407 | — |
| **ES** | 866 | 1.640 | 2.368 | 2.615 | 1.500 | 8.989 | 8.880 | 4.359 | 4.574 | 1.573 | — |
| **FR** | 855 | 1.601 | 2.261 | 2.495 | 1.500 | 8.712 | 8.525 | 4.325 | 4.614 | 1.721 | — |

Tablo 2. tur düzeltmelerinden sonraki son durum (bölüm 3c). "Cinsiyetli isim": cinsiyeti dolu çekirdek isim.

- EN satırında parantez içindeki sayılar mevcut A1–B2 kelimeleri (değişmez). EN için yeni olan yalnızca C1.
- Çarka uygunluk: `play_form` uzunluğu 3–7.
  - TR fiillerinde kök sayılır.
  - DE'de ß → SS sayılır.
  - DE'de oran düşük (%43), çünkü birleşik isimler uzun. Karar 58'de beklenen durum; bu kelimeler eşleştirmeye gider.
- **Ngram'in etkisi:** ortak kelimelerde çapa seviyesi DE'de %14, FR'de %10 değişti. C1 listesinin değişen kısmı: DE %43, FR %32, EN %16.
- TR çekirdeğinde 860 çok kelimeli ifade var (çoğu "X etmek/olmak"; köprüden A1–A2). Kuyrukta 2.900 tane daha var.
- Elenenler:
  - TR: 104 özel isim, 55 büyük harfli, 28 ek, 231 nadir ve sözlükte yok, 91 seviyesiz.
  - DE: 112 çekimli biçim, 176 nadir ve sözlükte yok.
  - ES: 228 çekimli biçim, 227 nadir ve sözlükte yok.
  - FR: 252 çekimli biçim (différents, tué, pouvais).

### Örnekler (rastgele, çekirdek; DE/ES/FR/TR örnekleri Ngram eklenmeden önceki çalıştırmadan, kelimelerin çoğu aynı)

- **DE:**
  - A1: der, Zeit, einmal, Plan, Zahl, fremd, Musiker, Bühne, Toilette.
  - B1: empfehlen, Behandlung, blöd, Fähre, Spielplatz.
  - C1: gewissenhaft, Hefe, Doktorarbeit, weiterleiten, Verwechslung.
- **ES:**
  - A1: terminar, iglesia, avión, nueve, billete, plátano.
  - B2: gratuito, ilustrar, pandilla, canguro, secuestrador.
  - C1: ayuno, adelgazar, quehacer, indiscutible, titanio.
- **FR:**
  - A1: ça, porte, naître, pain, poule, banque, riz.
  - B1: étendre, génie, abri, jeudi, écharpe.
  - C1: abdominal, harmonieux, cigale, dégénérer, gastronomie.
- **TR:**
  - A1: bir, yüz, sorun, asla, yakalamak, boya, tavuk, salata.
  - B2: taktik, devretmek, biyolog, kızamık, otogar.
  - C1: kısayol, veresiye, deodorant, koordinat, baltalamak.
- **EN C1:** diagnose, oblige, contributor, transplant, automate, fertilizer, petal, collide, serum, erode, tavern, consolidate, decree, inherent. Gürültü: "re" (you're), anlam aşamasında düşer.
  - Openjam C1 ile ortak: 110 kelime (Openjam C1 1.105 kelime).
  - `pipeline_v2.db`'de C1 anlamı olan 293 kelimenin 108'i yeni listede; bunların anlam önbelleği yeniden kullanılır.

### Görülen gürültü (anlam aşamasında elenir ya da kara listeye girer)

- Seviye mirası bazen fazla düşük. Köprüde A1 gelenler: DE fressen, Johannes; FR frapper. Sebep: EN A1 anlamının ikincil karşılığı. İki modelin oyu ve çapa ±1 kuralı düzeltecek.
- Kaba/argo kelimeler: ES cojón, FR emmerder. Dil başına `*_game_blocklist.txt` gerekli (Görev 2).
- Bazı çekimli biçimler kaldı: TR memeliler, sanayii; EN won. Az sayıda; anlam aşamasında `unsuitable` olur.
- FR'de Wikidata kapsaması zayıf (31k lexeme). Bu yüzden FR'de sözlük katı filtre değil, sadece destek.

## 3c. Örnek incelemesi sonrası 5 düzeltme (kullanıcı isteği, 2026-10-17)

Kullanıcı her dil ve seviyeden 30'ar örnek istedi. Görülen sorunlar ve düzeltmeler (`tools/build_candidates.py`, yeni `tools/corpus_grammar.py`):

1. **Cinsiyet.**
   - Cinsiyet artık sadece isim lexeme'lerinden alınıyor. Kelime aynı zamanda sıfat, sayı ya da fiilse cinsiyet boş kalıyor (verde, cuatro, querer); bu durumda cinsiyeti anlam aşaması isim anlamına verir.
   - Wikidata'nın kendisinde hata var (razón m, homosexualité m). Bu yüzden ES/FR'de Tatoeba ve Common Voice'taki artikel sayımıyla çapraz kontrol ekledi: el/la, le/la; ES'te "el agua" istisnası ayrı sayılıyor.
     - Wikidata ile çelişen kayıtlar düzeltildi: ES 45, FR 35.
     - Cinsiyeti olmayan kelimelere artikel kanıtından cinsiyet eklendi: ES 85, FR 496.
   - DE'de birden çok isim lexeme'i varsa biçim sayısı çok fazla olan kazanıyor (der Tag). Gerçekten belirsiz olanlar (das/der/die Band, Moment) `gender_ambiguous` olarak işaretli: DE 107.
2. **Çekimli biçimler.** Sadece sıklıktan gelen kelime Wikidata'da başka bir lemmanın biçimiyse elenir. FR'de 485 kelime çıktı: consulte, guette, blanche, chère. İstisna: fiil biçimi olup isim olarak da sık kullanılanlar kalır (la télécommande, la donne).
3. **Biçim:**
   - FR kesme işareti geri getirildi (être d'accord);
   - DE isimler sözlükteki büyük harfli haliyle alındı (rauch → Rauch);
   - TR kökler, derlemde fiil eki görülürse mastara çevriliyor (diril → dirilmek). bile ve kan gibi köprüde kendi başına bulunan kelimeler korunuyor.
   - ES'te sadece dönüşlü kullanılan fiiller -se ile alındı: jactarse, atreverse, enamorarse, abstenerse. Ölçüt: derlemde ≥ %88 dönüşlü kullanım. llamar (%72) ve desconocer (%88'in altında, "se desconoce") dönüşlü sayılmadı.
4. **Gürültü:**
   - ses taklitleri: bip, ah, er;
   - harf adları: elle, efe;
   - kesme parçaları: aujourd, jusqu;
   - kaba kelimeler: sikmek;
   - DE'de sadece sıklıktan gelen özel isimler: Johannes, 37 kelime.

   Bunlar küçük bir aday kara listesiyle ve sözlük türüyle elendi.
5. **TR çok kelimeli ifadeler:** çekirdekte 860 → 636.
   - Kuyruğa giden bileşimsel tamlamalar: kamp yeri, ısıtma sistemi, saç kesimi, fırında pişirmek. Tatoeba'da ≥ 20 kez geçenler kalır (doğum günü, yıl dönümü).
   - Hafif fiilli birleşikler (yardım etmek) ve kapalı sınıf kelimeli ifadeler (o yüzden, her biri) korunuyor.
   - Tüm dillerde Tatoeba'da hiç geçmeyen çok kelimeli ifadeler de kuyruğa gitti (pilla pilla).

| Dil | Çekirdek (önce → sonra) | Çıkan | Giren |
|---|---|---|---|
| TR | 10.163 → 9.859 | 361 | 57 |
| DE | 9.211 → 9.133 | 113 | 35 |
| ES | 9.000 → 8.989 | 30 | 19 |
| FR | 8.991 → 8.712 | 485 | 206 |
| EN C1 | 1.500 → 1.500 | 5 | 5 |

- **Girenlerin sebebi:**
  - TR: mastara dönüşen kökler (küsmek, kayırmak, bezemek);
  - ES: -se ile alınan fiiller;
  - FR/DE: elenenlerin yerine C1 kotasını dolduran kelimeler.

## 3b. CEFRLex izni ne kadar fark yaratır? (ölçüm, sadece geliştirme amaçlı — karar 57 DEV ONLY)

FLELex-TT ve ELELex indirildi (`data/raw/a1/{fr,es}`, CC BY-NC-SA, **seçimde kullanılmadı**). Sadece bizim seviyelerimizle karşılaştırmak için kullanıldı.
- CEFRLex seviyesi: frekansın ≥ 1/milyon olduğu ilk seviye. ELELex için ayrıca en az 2 belge şartı var.
- Karşılaştırma ortak lemmalar üzerinde yapıldı.

| | Ortak lemma | Bizim çapa = CEFRLex | ±1 seviye | Sadece köprü ±1 | Sadece sıklık ±1 |
|---|---|---|---|---|---|
| ES (ELELex) | 5.216 | %34 | %78 | %79 | %82 |
| FR (FLELex) | 6.554 | %31 | %75 | %75 | %79 |

- **Kapsama iyi.** CEFRLex A1 kelimelerinin %90'ı bizim çekirdekte var. Eksik olanlar çoğunlukla şunlar:
  - özel isim: américa, andalucía, atlantique;
  - ünlem: ah, ay, allô;
  - bölgesel kelime: anticucho;
  - çekimli biçim: ajoute, allons, arrivé.

  B1'de eksik oranı %25–28. Bunlar bizde C1'e ya da kuyruğa düşen nadir kelimeler.
- **Tam uyum düşük, ±1 uyum yüksek.** Bu beklenen bir durum.
  - CEFRLex ders kitabı sıklığı. Uzman listeleri de birbiriyle zayıf uyuşuyor: GerVLPro makalesinde Almanca listeler arası κ ≤ 0,31.
  - FLELex'in kendisi de gürültülü: 2.794 lemmayı A1 sayıyor (ailler, auvergnat gibi).
- **Sonuç:** izin gelirse CEFRLex üçüncü bir seviye sinyali olur.
  - Tahmini etkisi: FR/ES/DE'de kelimelerin ~%20–25'inin çapası bir seviye kayar.
  - Kelime **seçimini** değiştirmez; zaten %90 örtüşüyor.
  - Son seviyeyi yine anlam aşamasındaki iki model oyu veriyor.
  - TR için CEFRLex yok.
  - Fayda orta, şart değil. İzin beklenmeden ilerlenir.
- **"Scraping" (açık sitelerden toplama) çözüm değil.** Bir listenin internette serbestçe görünmesi lisans vermez.
  - Seviye listeleri derlemedir: seçim ve düzenleme telifli. AB'de ayrıca veritabanı hakkı (sui generis) var: Goethe, CEFRLex ve Leipzig AB kaynaklı.
  - Toplama yöntemi bu hakları ortadan kaldırmaz. Çoğu sitenin kullanım şartı da toplamayı yasaklar.
  - Açık lisanslı derlemlerden (CC0/CC BY) metin toplayıp kelime saymak zaten yaptığımız şey ve sorunsuz.

## 4. Riskler

| Risk | Değerlendirme | Önlem |
|---|---|---|
| Common Voice Vikipedi cümleleri | Mozilla CC0 olarak yayınlıyor. Dayanak "fair use": makale başına en fazla 3 cümle, Mozilla hukuk incelemesi. Biz cümleleri dağıtmıyoruz; sadece kelime sayıyoruz. | Düşük. İstenirse yalnızca gönüllü cümleleri (`sentence-collector`) kullanılır: B2/C1 sıralaması zayıflar. |
| Köprü seviyelerinin kaynağı | EN seviyeleri CEFR-J (atıfla ticari serbest) + bizim model kararlarımız. | Uygun. CEFR-J atfı zaten var. |
| simplemma verisi | Kod MIT; sözlükleri farklı açık kaynaklardan derlenmiş. Yalnızca sayımı lemmaya çevirmek için araç. Çıktısı uygulamaya gitmiyor. | Araç olarak kabul (2026-10-15 kararıyla aynı). |
| Sıklık listesinin sınırlı büyüklüğü | Tatoeba es 443k, tr 750k cümle. Ngram eklendi (en/de/es/fr). | TR için ek ticari kaynak bulunamadı; TR'de C1 bandı daha gürültülü. Leipzig izni TR için en çok fark yaratacak olan. |
| Wikidata çekimli biçim tabloları | CC0; doğrudan dağıtılabilir. | Morfoloji (Görev 2 D4) için UniMorph'a ek olarak da kullanılabilir. |

## 5. Kararlar

Kullanıcı kararları (2026-10-17), hepsi önerilen seçenek:

1. Common Voice Vikipedi cümleleri **dahil**.
2. Google Books Ngram **indirildi**: en, de, es, fr; ağırlık 0,25.
3. C1 kotası **1.500/dil**.
4. Kuyruk **girmez**. Çekirdekteki çok kelimeli ifadeler sadece eşleştirme için kalır.

Açık:

5. **İzin e-postaları:** CEFRLex için öneri gönder (etki: bölüm 3b). Leipzig sadece TR sıklığı için anlamlı.

## 6. Dosyalar ve komutlar

```bash
pip install -r requirements-multilang.txt
python tools/fetch_sources.py tatoeba commonvoice wikidata      # ~1,1 GB (ngram ayrı: ~19 GB)
python tools/reduce_wikidata_lexemes.py                          # → data/derived/wikidata/ (git'e girmez, 55 MB)
python tools/reduce_zemberek_lexicon.py                          # → data/derived/lexicon/tr_zemberek.tsv
python tools/bridge_candidates.py                                # → data/derived/bridge/{tr,de,es,fr}_from_en.tsv
python tools/build_freq_tatoeba.py en de es fr tr                # → data/derived/freq/<dil>_tatoeba.tsv
python tools/build_freq_tatoeba.py en de es fr tr --corpus commonvoice
python tools/build_freq_ngram.py en de es fr                     # ~19 GB akış (~40 dk); parçalar data/derived/freq/ngram_parts/
python tools/corpus_grammar.py es fr                             # artikel/dönüşlü kanıtı → data/derived/grammar/
python tools/build_candidates.py de es fr tr en --c1 1500        # → data/derived/candidates/<dil>.tsv
```

- Windows'ta `PYTHONIOENCODING=utf-8` gerekli.
- `SOURCE.json` dosyaları (url, tarih, sha256, lisans): `data/raw/{tatoeba,commonvoice,wikidata}/`.
- `candidates/<dil>.tsv` sütunları:
  - `lemma`, `anchor_cefr`, `bridge_cefr`, `freq_cefr`, `freq_rank`;
  - `pos`, `gender`, `play_len`;
  - `sources` (bridge/freq), `flags`, `keep`, `tier` (core/tail), `en_senses`.
- **Uygulamaya atıf (attributions):** Tatoeba (CC BY 2.0 FR) ve Google Books Ngram (CC BY 3.0) zorunlu. Common Voice, Wikidata ve Zemberek atıf istemiyor ya da isteğe bağlı; nezaketen eklenmesi önerilir. Openjam ve wordfreq kalkar.
