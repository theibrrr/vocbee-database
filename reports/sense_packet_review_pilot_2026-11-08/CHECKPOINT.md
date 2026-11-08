# Tarihsel kayıt: anlam paketi pilotu — 250 durağı (2026-11-08)

Bu ilk durak kaydıdır. Pilot sonradan 1.000/1.000'e tamamlandı; nihai sonuçlar
`docs/findings/sense_packet_review_pilot_2026-11-08.md` ve buradaki `summary.json` içindedir.

Kullanıcının her 250 anlamda durma talimatıyla ilk limit ölçüm durağı.
Pilot tamamlanmadı. Rastgele 250/1.000 anlam: EN 200, DE 50; diğerleri 0.
Okuma yaklaşık 3 dakika; hazırlık ve testler bu süreye dahil değil. Başlangıç/bitiş
kronometresi tutulmadığından bu ilk süre yaklaşık, tam tarama hızı henüz hesaplanamaz.
Kullanım yüzdesi uygulamadan görülemiyor; kullanıcı kendi ekranından kaydedecek.

## Dondurulmuş girdi ve kapsam

- Ortak paketler: `review_work_packets/pilot_2026-11-08/<target>/`.
- `selection.json` bu rapor klasörüne birebir kopyalandı; DB SHA256, meta,
  bütün pipeline karşılaştırması, CEFR kotaları ve 1.000 anahtar içeriyor.
- Tohumlar ayrı `seeds/<target>/` altında: geben + önceki 9 esas hata. Henüz okunmadı.
- Beş hedef dilde toplam 66.783 anlamın tür, CEFR, hedef/native tanım, örnek ve
  çevirileri pipeline ile karşılaştırıldı. İçerik farkı 0. TR'de 7 hedef tanımın
  ilk harfi export tarafından küçültülmüş; kayıtta ayrı belirtiliyor.
- Prompt v1 oluşturuldu, kullanıldı ve artık değiştirilmemeli. Mond/lighthouse
  ve bilinen hataların kelimeleri rastgele seçimden çıkarıldı. Kelime anlamları
  bölünmeden tam 200/dil ve orantılı CEFR kotası sağlandı.
- Azure sense şeması eski şemayı değiştirmeden eklendi; prompt adıyla otomatik
  seçilir. CLI ayrıca `--schema sense` kabul ediyor.
- Mevcut karar 92 gereği tanımlarda alternatif karşılıklar kullanılabilir;
  birincil cevabın açıkça geçmesi raporlandı. Biçim/üslup kusurları raporlanmadı.

## Geçici bulgular

`findings.jsonl`: 2 anlamda 3 içerik düzeltmesi, 3 bağlı native_ok satırı.
EN handshake/TR örneği isim yerine türemiş fiili kullanıyor; EN onto/DE ve FR
tanımları birincil cevabı açıkça içeriyor. Bunlar henüz ücretsiz doğrulamadan
geçmedi ve uygulanmadı. İlk sayım geçicidir; pilot sonu kesinleşir.

## Devam noktası

`progress.json` sayılan 250 anahtarı tek tek içeriyor. Sıra EN → DE → TR → ES → FR.
DE batch_003'ün ilk 10 anlamı (Atheist dahil) sayıldı. Araç bütün partiyi göstermiş
olsa da son 10 anlam henüz karara bağlanmadı; devamda gemein'den başlanmalı.
Sonraki duraklar 500, 750, 1.000; 1.000'den sonra dur.

Kalan işler: 750 rastgele anlam + 10 tohumun doğrudan okunması; ortak toplayıcı,
bağımlılık/ücretsiz kontroller, altı DB yedeği, high düzeltmeleri apply-fixes ile
uygulama, export ve ID/bulmaca/native doğrulaması, testler; openpyxl kurulumu ve
requirements kaydı, manual_fixes üzerinden Excel; Luna tam / Sol işaretli paket
tahminleri; nihai rapor, karar 117 ve CLAUDE.md sayacı; anlamlı commit'ler.

`.env` okunmadı. `offline_command.py` ayar yükleyicisinin dotenv adımını devre
dışı bırakıp ağ bağlantılarını engeller. Yerel komutlar bununla çalıştırılmalı:

```powershell
$env:PYTHONIOENCODING='utf-8'
.venv/Scripts/python.exe tools/review/offline_command.py -m wabeely --target en apply-fixes <file>
.venv/Scripts/python.exe tools/review/offline_command.py tools/review/azure_review.py --costs
```

`--costs` sonucu $122,8736 (kayıtlı toplam, portal bakiyesi değil). Ücretli API
çağrısı, DB düzeltmesi/export, uygulama değişikliği, publish veya push yapılmadı.
Disk kontrolünde yaklaşık 65 GB boştu; hiçbir eski yedek silinmedi.
