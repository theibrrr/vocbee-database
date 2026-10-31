# Native v5 eşleştirilmiş flex pilotu — 31 Ekim 2026

V5 hazırlandı ve V4 ile **aynı250 anlam ×4 ana dil =1000 çift** üzerinde çalıştırıldı.1000 çiftin tamamı kaynak ve gerçek boşluk çıktısıyla yeniden okundu. Kaynak veritabanı değişmedi; sonuçlar içe aktarılmadı, full koşu başlatılmadı.

## Değişiklik

`prompts/native_content.v5.md`, V4 korunarak yeni sürüm olarak yazıldı; config varsayılanı V5. Anlam, aktör/etkilenen kişi, zaman/koşul ilişkileri; doğru sözcük yerine yeni birleşik sözcük kullanmama; doğal dil son okuması; yazmadan önce bağımsız olay/amaç seçme; gerçek cloze bağlamını sınama kuralları eklendi. Mutlak tek cevap zorlaması ve teknik sözlük incelikleri yerine doğal, yeterli öğrenici açıklaması önceliklidir.

Worked örnekler pilot dışındaki ladder, tomar el pelo ve sieben başlıklarından7 native kayıttır; şema ve gerçek dil kontrolleriyle doğrulandılar. Sayı örneği hedefin takvim sahnesini tekrarlamak yerine farklı bir hesap kullanır. İnsan notları veya pilottaki sorunlu başlıkların örnek çözümleri API'ye verilmedi.

Model Luna medium, flex, parti boyutu10 anlam, workers4; V4'le aynı. Girdiler ve25 parti byte-birebir aynı ayrı çalışma klasörüne kopyalandı. Model/çağrı kodu/kontrol kuralları değiştirilmedi. Bu **eşleştirilmiş geliştirme denemesidir**; bağımsız test veya evren hata oranı değildir. Genel kurallar önceki pilotun hata türlerinden öğrenildiği için aynı örneklem üzerindeki iyileşme son başarı kanıtı sayılmaz.

## Koşu

-25 ilk +5 tekrar =30 başarılı çağrı; service_tier tamamında flex.
- Maliyet **$0,04323255**. İçerik filtresine takılan/parse edilemeyen yanıt yok; bu koşunun30 yanıtı maliyet defterinde kayıtlı.
- İlk tur59 çift kontrol nedeniyle tekrarlandı; final1000/1000 çıktı,999 otomatik geçiş,1 gerçek cevap sızıntısı reddi, model işareti0.
- V4'ün78 ilk-tur sorunundan40'ı filtrelenen partinin eksik çıktılarıydı. Dolayısıyla78→59 doğrudan kontrol başarısı artışı değildir: filtre kaynaklı eksikler çıkarılırsa38→59 kontrol sorunu vardır. Final kontrol sayısı tek başına kaliteyi açıklamaz.
- V4'ün kaydedilmiş maliyeti$0,03886823 olup bir filtre yanıtını muhasebeleştirmediğinden kesin fatura maliyetiyle yüzde fiyat karşılaştırması yapılmadı.
-201 yerel test geçti. Kaynak DB, V4 prompt ve eşleştirilmiş girdi hashleri doğrulandı.

## Doğrudan inceleme

| Ölçüt | V4 | V5 |
|---|---:|---:|
| Dil/anlam/sözcük kullanımı veya doğrudan cevap sızıntısı notu |7|3|
| Sayı/göreli gün/renkte bağlamı yetersiz boşluk |10|4|
| Hedef sahnenin çevirisi veya yakın uyarlaması notu |45|41|
| Küçük not bulunan çift |26|26|
| Bu incelemede not bulunmayan çift |912|926|

V5'te48 çift ana kategorilerden en az birinde yeniden yazım notu aldı:3 dil/anlam/sızıntı +4 cloze +41 sahne.26 başka çiftte27 küçük not var; bir çiftin iki küçük notu bulunur. Sahne notları yanlış anlam değildir ve bazı benzerlik değerlendirmeleri yoruma açıktır. Bu farklardan istatistiksel üstünlük veya genel DB hata oranı çıkarılmaz.

### Önceki sorunlar ve yeni sorunlar

Önceki7 ana notun6'sı düzeldi: Türkçede arzu duyma kalıbı doğal oldu; Fransızcada İspanyolca tarde kayboldu; solange zaman anlamını korudu; Blutgruppe yerine doğrudan Blut kullanıldı; place individuelle uyumu düzeldi; yamanmak tanımında yük olan kişi doğru gösterildi.

Devam eden1 not: **FR étroitement→TR “iki ekip yakından çalıştı”** doğal ortak çalışma kalıbı değil. Seçili anlamı koruyan bir örnek olarak “Yeni tasarım kullanıcı ihtiyaçlarıyla yakından bağlantılı.” kullanılabilir. Bu öneri henüz uygulanmış düzeltme değildir.

Yeni2 not:

- **EN functionality→FR:** tanım seçeneklerin bütünü, örnek ise “bir sesli arama özelliği ekleme” anlamında tekil bir fonctionnalité. Seçili toplu kapsam ile tek özellik karışmış.
- **TR men etmek→FR:** tanım “interdire officiellement...” diye başlayıp birincil interdire cevabını doğrudan veriyor. Otomatik kontrol doğru biçimde reddetti. Örneğin “ne pas permettre une action par une règle officielle” gibi bir açıklama düşünülebilir; mevcut çıktı olduğu gibi içe aktarılmamalı.

### Boşluklar

Bir buçuk için4 dildeki hesaplamalar cevabı belirliyor. Turuncu için iki belirsiz güvenlik yeleği yerine yaygın turuncu balkabağı bağlamı geldi. Bu6 önceki cloze notu düzeldi.

Ayer/dün için4 dildeki boşluklar hâlâ zayıf: bir paketin bugün gelmesi onun mutlaka dün gönderildiğini göstermez; bugün ikinci ders olması dersin mutlaka dün başladığını kanıtlamaz. Cevabı belirleyen açık bir gün/tarih/tek günlük süre ilişkisi gerekir. Bunlar yanlış çeviri iddiası değil, bağımsız boşluk ipucunun yetersizliğidir.

### Sahne bağımsızlığı

V4'ün45 sahne notundan37'si aynı kayıtta düzelmiş;8'i devam etmiş, başka33 kayıtta yeni sahne yakınlığı notu çıkmıştır. Net41, güçlü bir iyileşme değildir. Özellikle yeni bağlam için isim değiştirmek hâlâ sık görülüyor.

İyi değişiklik: on iki artık dört dilde hedefteki yıl/ay cümlesini çevirmek yerine3×4 hesabını kullanıyor; trans örneklerinde müzikle transa girme yerine hipnozdan çıkma anlatılıyor; şikayet etmek örnekleri soğuk yemek/garson bağlamından çıktı.

Kalan/yeni tekrarlar: Fransızca kasada yavaş ilerleyen kuyruk, hedefteki uzun kuyruk/bekleme bağlamını tekrar ediyor. Kilise için dört örnek de hedefin yardım faaliyeti çerçevesinde kalıyor. Bazı örnekler işten çıkarılanların yeni iş araması veya aynı direğe farklı nesne bağlamasıyla hedefi yeniden kuruyor. Bu metinler anlamca doğru olabilir; yeni sahne şartına tam uyum ayrı ölçüttür.

### Gereksiz hata sayılmayanlar

Life/alive, vida/vivo gibi katı kök kuralı notları küçük kategoriye bırakıldı; doğru anlamı bozduğu iddia edilmedi. Küçük yazım/büyük harf farkları ve sıradan eş anlamlıların boşluğa uyabilmesi hata sayılmadı.

Ragbi örneklerindeki “pasın geriye verilmesi” basit anlatımı kontrol edildi. Resmî başlangıç rehberi de benzer anlatımı kullanır; ayrıntılı kural ileri pası yasaklar. Kullanıcının yeterli öğrenici açıklamalarını koruma isteği gereği bu teknik hassasiyet üç yeni anlam hatası olarak şişirilmedi ([World Rugby başlangıç rehberi](https://www.world.rugby/the-game/beginners-guide/open-play?lang=en), [kural11](https://passport.world.rugby/laws-of-the-game/laws-by-number/11-knock-forward-or-throw-forward/)).

V4 inceleme notundaki yakından için “takip etmek” önerisi de ayrıca geri çekildi: dikkatle takip etme, bu kayıttaki bağlantılı olma anlamının yerine geçmemeli. Bu eski öneri hiçbir zaman uygulanmadı; V5'teki doğal bağlantı örneği seçili anlamı korur.

## Karar önerisi

V5 daha iyi başlangıçtır; fakat yalnızca promptu güçlendirerek sıfır hata beklemek bu deneyin desteklediği bir sonuç değildir. Aynı örnekleme daha fazla kural ekleyip başarı ilan etmek yerine V5'i sabit tutup ayrık bir örneklemle kontrol etmek daha sağlıklı olur. Sonrasında üretim için otomatik redler/işaretler ve ayrı son içerik incelemesi birlikte kullanılmalıdır.

Bu turda V6 yazılmadı; başka ücretli pilot, full native üretimi, Sol ikinci görüşü veya full verification başlatılmadı. Kaynak DB'ye import, app'e aktarım ve push yok.

Kanıt kökü: `reports/native_v5_pilot_2026-10-31/`. `codex_verdicts.jsonl`1000 doğrudan inceleme kararı, `summary.json` eşleştirilmiş kayıt listeleri ve sayılar, `records.json` çıktıların tamamı, `progress.json` hashler/kapsam/maliyet içerir. Log `build/native_v5_pilot_2026-10-31.log`; test logu `build/native_v5_pilot_tests_2026-10-31.log`.
