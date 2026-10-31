# Uygulanmış V8 sonrası kalite planı

Durum: **Kullanıcının %10 yerine istediği %1 ön inceleme tamamlandı; yeni API koşusu başlamadı**. 2.612 çift doğrudan okundu: 2.582 sorunsuz, 21 küçük not, 9 esas düzeltme. Bu 30 öneri henüz uygulanmadı. Kanıt `docs/findings/native_random_1pct_2026-10-31.md`. Aşağıdaki %10 kapsamı önceki geniş plan önerisidir; otomatik genişletme izni değildir. Kullanıcı 2026-10-31 tarihinde sonraki aşamalarda %10 rastgele test ve full API review'in yerini açıklamamızı istedi. Bu istek ücretli koşu başlatma talimatı değildir. Güncel sonuç/devir: `docs/handoff_2026-10-31.md`; uygulama kanıtı: `reports/native_full_v8_2026-10-31/application_2026-10-31/REPORT.md`.

## 1. Güncel girdiyi dondur

267.132 anadil çifti artık DB'de. Eski ham V8 girdileri korunur; yeni inceleme güncel hedef tanımı/örneği, sözcük türü, karşılıklar, komşu anlamlar ve uygulanmış anadil tanımı/örneği/form_used üzerinden hazırlanır. Export'un gerçekten gösterdiği boşluk/vurgu da girdiye eklenir. Güncel DB hash'leri ve kelime/anlam eşlemesi kaydedilir. Salt okunur hazırlık ücretli çağrı yapmaz.

## 2. Rastgele insan incelemesi — %1 tamamlandı; olası genişletme

- Amaç: üretimin kendisinin işaretlemediği anlam, doğallık ve boşluk hatalarının sıklığını görmek; yalnız otomatik geçişe güvenmemek.
- Birim **anlam × anadil çifti**; o çiftin tanımı ve örneği birlikte doğrudan okunur. Rastgele birkaç örneğe bakıp kalanları incelenmiş sayma.
- Tarihsel işaretsiz havuz 261.233 çiftti; o havuz için eski %10 önerisi 26.123 çiftti. Son uygulamada ayrıca okunan/kontrol edilen temiz kayıtlar vardır. Nihai aday havuzu güncel DB'yle eşleştirip önceki 5.899 kararı ve belgelenmiş ek doğrudan incelemeleri dışladıktan sonra hesapla. **Yaklaşık 26 bin** beklenir; kesin sayı seçim manifestinde yazılacak.
- Hedef dil × anadil × CEFR tabakalarına orantılı, sabit seed ile örnekle. Yuvarlama ve tabaka kotalarını açık kaydet. Aynı çifti iki kez sayma; küçük gruplar için ek hedefli inceleme yapılırsa rastgele oranlara karıştırma.
- Seçimi, kaynak hash'lerini ve kayıt anahtarlarını içerikleri değerlendirmeden önce dondur. Önceki model işaretlerini/kararlarını ilk içerik okumasında gizle; gerekli kaynak anlamı ve komşu anlamları göster.
- Ölçütler: doğru seçili anlam ve kişi/nesne ilişkileri; doğal ve gramerli tanım/örnek; tanımın cevabı doğrudan vermemesi; doğru örnek biçimi; gerçek uygulama boşluğu ve vurgusu. Gereksiz kozmetik düzeltme, her örnekte benzersiz sahne veya tek mümkün cevap şartı yok. Mevcut kontroller gevşetilmez.
- Sonuçları esas hata / küçük iyileştirme / geçerli olarak ayır; dil çifti ve hata türüne göre pay/payda ver. Rastgele örneklem hata oranıdır, bütün DB'de hatasızlık kanıtı değildir. Küçük teknik yazım notlarını anlam hatası diye toplama.
- Tek sohbet/tek limitte bitecekmiş gibi başlatma. Kullanıcı büyük inceleme kapsamını başlattığında yönetilebilir partilerde ilerle, kararları kalıcı kaydet; alt ajan veya ücretli ikinci görüşü kendiliğinden ekleme.

## 3. Örneklem bulgularını uygula ve reviewer'ı hazırla

Bulunan gerçek hataları insan kararıyla kaydet. Aynı hatanın başka kayıtlara yayılma ihtimalini hedefli kontrol et; bütün benzer kayıtları otomatik hatalı sayma. Kaynak değişirse ilgili dört anadili tekrar değerlendir. Yedek, parmak izi, boşluk ve kimlik kontrolleriyle düzeltmeleri uygula. Tam API inceleme girdisi örneklem düzeltmelerinden **sonraki** DB'den üretilir.

Mevcut `tools/deepseek_review.py:load_entries` hedef tanım/örnek ve karşılıkları yükler; anadil tanımı/örneği/boşluğu yüklemez. `config.yaml` içindeki `content_review: v2` de bu yeni tam kapsamın doğrulandığı anlamına gelmez. Eski aracı olduğu gibi çalıştırıp native içeriklerin incelendiğini raporlama.

Gerekli hazırlık: yeni ve değişmez reviewer prompt sürümü, anadil alanlarını taşıyan girdi ve bulgu şeması, beş dil/yirmi çift kapsamı ve kapsam manifesti. Önce küçük bir pilotta bilinen hata örneklerini yakalama ve geçerli örneklerde yanlış alarm ölçülür. Pilotun gördüğü örnekler bağımsız kalite örneklemi diye tekrar sunulmaz. Bu belgede model, effort, tier veya bütçe seçilmiş değildir.

## 4. Tam API review

Kapsam: bütün 66.783 kaynak anlam; hedef anlam/örnek, sözcük türü/cinsiyet/seviye tutarlılığı ve karşılıklar; **267.132 anadil çiftinin tamamında** tanım, örnek, seçili anlamla uyum, doğal dil, boşluk ve vurgu. Önceden elle incelenen çiftler de son bütünsel kontrolde kapsanır; bu, onları yeni insan incelemesi diye tekrar saymak değildir.

Önce yeni payload üzerinden güncel maliyet tahmini ve bütçe durdurucusu hazırlanır. Eski hedef-içerik reviewer tahmini native alanlar eklenmiş kapsam için kullanılamaz. Kullanıcıya kapsam/model/maliyet gösterilip çalıştırma talimatı alındığında koşu başlar; bu dokümantasyon adımında çağrı yapılmaz. Önceden verilmiş açık çalıştırma talimatı varsa yeniden izin istenmez, ancak kapsam/tahmin somutlaştırılır.

Koşu yalnız bulgu raporu üretir; otomatik düzeltme uygulamaz. Başarılı yanıtlar önbelleğe alınır; başarı, eksik, hata ve tekrarlar ayrı sayılır. Her anlam/çift için inceleme kapsamı kanıtlanır; yanıt vermeyen kayıtlar tamamlandı sayılmaz. Tam review, %10 kontrolün yerine geçen bir örneklem değil, ayrı ve daha geniş bir kontroldür.

## 5. İnsan kararı ve son DB

API bulguları doğrudan kaynak ve native metinler okunarak kabul/reddedilir; yanlış alarm korunmaz. Kabul edilenler yedekli uygulanır, değişen kaynakların diğer anadilleri yeniden doğrulanır. Güncel export ile tüm native tanım/örnek/boşluk/vurgu varlığı, parmak izleri, veritabanı bütünlüğü ve ID/bulmaca korunması kontrol edilir; gereken kod testleri çalışır. Gerekirse düzeltme yapılan alanlarda ek kontrol yapılır. Review sonuç vermedi diye otomatik yayın yoktur.

## 6. Uygulamaya geçiş

Son sürüm/metadata hazırlanır. Ayrı uygulama reposunda nativeDefinition/nativeCloze desteği ve mevcut sözleşme doğrulanır; hazır olduğu varsayılmaz. Kullanıcı yayınlamayı istediğinde içerik uygulamaya aktarılır. 20 dil çiftinde ipucu sırası, doğal örnek, boşluk/vurgu, kelimeyi açma ve eski kullanıcı ilerlemesi denenir. Puzzle ID'leri zorla yeniden üretilmez; uygulama kodu, paketleme veya push ayrıca verilen görev kapsamında yapılır.
