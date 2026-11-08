# Anlam paketi inceleme pilotu — 2026-11-08

1.000 rastgele anlamın tamamı Codex tarafından doğrudan okundu: EN → DE → TR → ES → FR,
her hedef dilde 200. Ayrı 10 bilinen hata tohumu da okundu. Yeni anlam taraması ve ücretli API çağrısı yok.

## Sonuç

| Hedef | Okunan rastgele anlam | Hatalı anlam | Alan düzeltmesi | Hatalı anlam oranı |
|---|---:|---:|---:|---:|
| EN | 200 | 2 | 3 | %1,0 |
| DE | 200 | 3 | 6 | %1,5 |
| TR | 200 | 2 | 2 | %1,0 |
| ES | 200 | 1 | 3 | %0,5 |
| FR | 200 | 3 | 5 | %1,5 |
| Toplam | 1.000 | 11 | 19 | **%1,1** |

Oran, tohumsuz **hatalı anlam / okunan anlam** üzerinden hesaplandı. Bir anlamdaki birden fazla
alan ve bağlı metin yenilemeleri ayrı hatalı anlam sayılmadı. 19 alan satırının ikisi, değişen
karşılığın bağlı tanım/örneğidir. Önceki %0,34 ölçümü tek ana dil çifti başınaydı; burada bir
anlamın dört ana dili birlikte okunuyor. Bu iki oran doğrudan kalite artışı/düşüşü diye kıyaslanamaz.

Alan düzeyinde: 1 karşılık, 11 ana dil tanımı, 7 ana dil örneği. Hedef tanım ve hedef örnek
değişikliği yok. Sorunun kaynağına göre birbirini dışlayan sınıflama: karşılık 1; hedef tanım 0;
hedef örnek 0; doğrudan ana dil metni hatası 5; paket içi tutarsızlık ve buna bağlı onarım 13.
Son grup; karşılık/tanım kapsam uyuşmazlığı, yanlış anlamda veya türemiş fiille yazılmış örnek
ve karşılık değişikliğinin bağlı metinlerini içerir. Bu 13 ayrıca ilk alan tablosuna eklenmez.

Örnekler: bekommen/ES `dar` hastalığı yaşamak yerine hastalığa sebep olmayı anlatıyordu;
ganimet/ES tanımına Almanca `oder` karışmıştı; confianza/EN-DE-TR örnekleri isim karşılığını
öğretmek yerine türemiş fiili kullanıyordu; public/EN-DE-TR tanımları seyirciyi hizmet
kullanıcılarıyla birleştiriyordu. onto/DE-FR tanımlarında birincil cevap açıkça bulunuyordu.

## Seçim ve okuma kaydı

- Kaynak `dist/content.db`, built_at `2026-10-31T22:53:31Z`. 66.783 anlamın hedef/native metinleri,
  karşılıkları, tür ve CEFR'i beş pipeline DB ile karşılaştırıldı. İçerik farkı 0; yalnız export'un
  ilk harfini küçülttüğü 7 Türkçe hedef tanımı ayrı kaydedildi.
- Seed `20261108`; hedef başına CEFR'e orantılı kotalar. Rastgele kelime grupları seçilip bir
  kelimenin bütün anlamları birlikte tutuldu; tam 200/dil sağlandı. Bu, bağımsız tekil anlam
  örneklemi değil, CEFR kotalı kelime kümeli örneklemdir; belirsizlik yorumunda bu dikkate alınmalı.
- Seçim içerikler okunmadan `selection.json` ile donduruldu; kopyası rapor klasöründe. Bilinen
  tohumların kelimeleri ve çözümlü örnekler rastgele havuzdan çıkarıldı. Önceki %1 denetimin
  bilinen 9 hatası ayrıca tohumdur. Diğer eski denetim kayıtları genel popülasyondan çıkarılmadı;
  istenen pilot bütün güncel DB'den örnektir.
- Paketler `review_work_packets/pilot_2026-11-08/<target>/batches/`, yanında entries/index.
  Yaklaşık 20 anlam/parti; kelime bölünmez. Bütün rank-1 ana dil metinleri ve bütün karşılık
  alternatifleri okundu. Native tanımlar rank alanı taşımadığı için tek kayıt kullanıldı.
- `progress.json` 1.000 rastgele anahtarı ve 10 tohumu ayrı ayrı içeriyor; tekrar ve eksik 0.
  Paket içerik hash'leri kontrol edildi. Tarihsel Windows dosyaları değişmedi; index hash'leri
  modelin okuduğu LF-normalize içeriğe ait, ham dosya hash'leri `packet_hashes.json` içinde.
  Builder sonraki üretimlerde doğrudan UTF-8 baytları yazar; prompt v1 kullanılınca donduruldu.

| Durak | O anda bildirilen sorun | O anki önerilen alan | Yaklaşık toplam okuma süresi |
|---|---:|---:|---:|
| 250 | 3 | 3 | 3 dk |
| 500 | 11 | 13 | 3 dk |
| 750 | 12 | 14 | 6 dk |
| 1.000 | 21 | 23 | 9 dk |

İlk durakta talimat yanlış yorumlanıp sohbet sonlandırıldı; kullanıcı düzelttikten sonra kalan
750 tamamlandı. 500 bildirimi bütün partiler okunduğundan 537'de iletildi; 750 ve 1.000
eşikleri ayrı kaydedildi. Bu tablo o anki geçici sayıları korur. Son muhafazakâr değerlendirmede
Raute'nin 3 açı tanımı ve grandeza'nın bina örneği yeterince bariz bulunmadığı için geri çekildi:
nihai 19 alan, 11 anlam. Geri çekilenler `withdrawn_proposals.json` içinde, uygulanmadı.

Süreler yaklaşık okuma süreleridir; kesinti, hazırlık, yedek, uygulama ve uzun tam export dahil
değildir. Kesin kronometre tutulmadı; ilk iki durak aynı yaklaşık dakikaya yuvarlandı. Kullanım
limiti yüzdeleri bu ortamdan görülemedi ve kullanıcı tarafından bildirilmedi; yüzdesel tüketim
hesaplanmadı. 1.000'den sonra yeni rastgele anlam okunmadı.

## Tohum ve uygulama

geben + önceki 9 esas hata: **10/10** tespit edildi; ek olarak aynı paketlerdeki açık bağlı
sorunlar da düzeltildi. Tohumlarda 22 alan, rastgele örneklemde 19 alan: toplam **41 alan
uygulandı**, 33 native_ok satırı metin değiştirmeden doğrulandı. Bekleyen 0, nihai kontrolden
geçemeyen 0, low 0. Tohumlar baştan biliniyordu ve geben promptta çözümlü örnekti; bu sonuç
kör yakalama oranı veya bağımsız model başarısı değildir.

- Altı DB önceden `build/*_before_sense_review_pilot_2026-11-08.db` olarak yedeklendi;
  boyut/hash ve ID kaydı `backup_manifest.json` içinde. Eski yedek silinmedi.
- Ortak `collect_sense_review.py`, Codex JSONL veya seçilen tek Azure sonuç klasörünü alır.
  Alan/anahtar/eski değer ve bağımlılık denetimi, yüksek güven kapısı ve kopya DB'de gerçek
  apply-fixes çalıştırması vardır. Bir anlamdaki bir alan kalırsa bağımlı grubun tamamı bekletilir.
- İlk denemede 3 öneri mevcut ücretsiz kontrollerden kaldı; gerekçeleri
  `preflight_initial.json` içinde. Metinler onarıldı, kontroller gevşetilmedi; son denemede hepsi geçti.
- Gerçek uygulama her hedef için `.venv` ile `python -m wabeely --target <t> apply-fixes`
  üzerinden yapıldı. `offline_command.py` dotenv yüklemesini ve ağ bağlantılarını engelledi.
- `manual_fixes` eski metinleri saklar. Karşılık değişince eskimiş native metinlerin eski değeri
  boş kaydedilebiliyordu; bu kayıt sorunu düzeltildi ve regresyon testi eklendi.
- openpyxl 3.1.5 kuruldu, requirements'a eklendi. `changes.xlsx` uygulamadan sonra gerçek
  manual_fixes kayıtlarından üretildi; 41 eski değer paketle birebir karşılaştırıldı. EN/DE/TR/ES/FR
  ve Özet sayfaları, durum/tohum sütunları, filtre ve sabit başlık var. Altı sayfa render edilerek
  kontrol edildi; formül hata taraması temiz.

Tam export tamamlandı (yaklaşık 9 dakika). Sonuç `export_verification.json`:
66.783 anlam, 267.132 native çift; eksik/eskimiş/işaretli 0, vurgu/boşluk eksiği 0.
18.651 bulmaca, 115.389 bulmaca kelimesi ve 436.917 bonus kaydı yedekle birebir aynı.
43.540 kelime ve 66.783 anlamın kimlik eşlemesi, kalıcı ID kaydı hash'i değişmedi;
yeni ID 0, atlanan bulmaca 0. SQLite bütünlüğü temiz, yabancı anahtar hatası 0.
Yeni export'un bütün hedef/native metinleri ve karşılıkları pipeline'larla karşılaştırıldı;
bütün 267.132 kaynak fingerprint'i güncel. 210 test geçti. Önceden pasif kaynaklı 62 kelimenin
export dışında kalması değişmedi; içerik bitmemiş/eksik metin/ana dil yok sayıları 0.
Test günlüğündeki temsili çağrı/maliyet satırları test istemcilerinin sahte çıktılarıdır;
Azure kayıtlarında son gerçek çağrı 2026-10-31'de, toplam harcama değişmedi.

## Tam tarama seçenekleri

1. **Codex doğrudan okuma:** yaklaşık 9 dk/1.000 anlam × 66.783 = 601 dk, yani **yaklaşık 10 saat
   yalnız okuma**. Süre ölçümü yaklaşık; hazırlık/onarım/export buna eklenir. Kullanım limiti
   yüzdesi bilinmediği için bunun kaç limit yenilemesi gerektireceği çıkarılamaz.
2. **API, flex:** gerçek tam paketler üzerinde azure_review estimate-only hesabı:

| Hedef | Tam anlam | Luna tarama | Sol işaretli senaryosu |
|---|---:|---:|---:|
| EN | 14.649 | $1,13 | $0,23 |
| DE | 12.202 | $0,92 | $0,29 |
| TR | 12.745 | $0,96 | $0,20 |
| ES | 13.979 | $1,06 | $0,12 |
| FR | 13.208 | $1,00 | $0,32 |
| Toplam | 66.783 | **$5,08** | **$1,17** |

Yuvarlanmamış toplam $6,2477; %15 tekrar payıyla **$7,18**. Sol girdisi, hedef başına pilotta
hatalı bulunan anlam oranının tam DB'ye taşındığı varsayımsal paketlerdir (2/200, 3/200,
2/200, 1/200, 3/200); gerçek Luna işaretleri henüz yok. Kelime grupları korunarak 731 anlamlık
boyut senaryosu hazırlandı; bu ek anlamlar içerik incelemesinden geçirilmedi. Sol'un model
başarısı veya Luna'nın kaçıracağı hatalar bu pilotla ölçülmedi. Tahmin bir harcama garantisi değildir.

Kayıtlı Azure toplamı `azure_review.py --costs`: **$122,8736 / $200**, aritmetik kalan $77,1264;
portal bakiyesi değildir. Bu pilotun API maliyeti **$0**. Flex kapasitesi yoksa beklenir;
kullanıcı istemeden standarda geçilmez. Tier değişikliği cache anahtarını değiştirir; tamamlanmış
partiler yeni tier'a tekrar gönderilmez. API aşaması ayrı kullanıcı onayı bekler.

## Yeniden kullanım ve kanıt

`prompts/sense_packet_review.v1.md` sabit system + `{{batch}}`; `azure_review.py --prompt
sense_packet_review.v1` sense şemasını otomatik seçer. Eski review/followup şemaları değişmedi.
İngilizce promptta yalnız bariz hatalar ve kapsam dışı alanlar, çözümlü geben/hatasız Mond,
alan başına güven ve eski değer, karşılık/kaynak bağımlılıkları tanımlı. Yeni sürüm gerekiyorsa v2 açılır.

`reports/sense_packet_review_pilot_2026-11-08/`: selection, progress, findings, preflight,
hedef başına apply, application_audit, summary, cost_estimate, backup_manifest ve changes.xlsx.
`estimate_sense_review.py` yalnız mevcut estimate-only fonksiyonunu çalıştırır; API çağrısı yapmaz.
`verify_sense_review.py` yedekle kimlik/bulmaca ve bütün native fingerprint karşılaştırması yapar.
Tam tarama başlatılmadı; publish_to_app, uygulama reposu değişikliği, force bulmaca üretimi ve push yok.
