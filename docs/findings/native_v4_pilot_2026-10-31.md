# Temiz kaynakla native v4 flex pilotu — 31 Ekim 2026

250 anlam ×4 ana dil =1000 tanım/örnek çifti üretildi ve tamamı mevcut Codex modeli tarafından tek tek okundu. Üretim Azure Luna medium, native_content.v4, flex ile yapıldı. Full üretim ve ikinci model API incelemesi başlatılmadı; sonuçlar pipeline'a aktarılmadı.

## Örneklem ve yöntem

Her hedef dilden50 rastgele kelime, her kelimeden uygun1 anlam seçildi; seed20261031, parti boyutu10 anlam. Beş hedef dilin tamamında A1–C1 ve toplam20 yön kapsanır. Seviyeler eşit kotalı değildir; bu sözcükler üzerinden rastgele bir pilot, tüm anlamlar için hata oranı tahmini değildir. Prompt'taki çalışılmış örnek kelimeleri dışarıda tutuldu. Önceki native pilotuyla3 anahtar çakışır; bu yüzden kesinlikle tamamen ayrık örneklem olarak adlandırılmamalıdır.

Kaynak hedef tanımı/örneği, gloss, dört dilde karşılık ve kardeş anlam bağlamı gerçek pipeline verisinden alındı. Model eski insan notlarını görmedi. Prompt ve girdi hashleri progress.json'da donduruldu; pilot sürerken değiştirilmedi. Manuel okumada kaynak anlamı, native tanım/örnek ve uygulamanın kullandığı gerçek cloze_text çıktısı birlikte görüldü.

Ölçütler: aynı anlamı koruma; doğal ve dilbilgisel kullanım; doğrudan cevabı vermeyen yararlı tanım; gerçekçi yeni sahne; anlamlı boşluk; işaretlerin kaynağa göre doğruluğu. Gereksiz teknik sözlük ayrımları veya kozmetik yazım hata sayılmadı. Bu yapı, otomatik ölçümleri doğrudan incelemeyle birlikte değerlendirme yaklaşımıyla uyumludur ([OpenAI değerlendirme rehberi](https://developers.openai.com/api/docs/guides/evaluation-best-practices)).

## Koşu ve maliyet

- İlk tur25 parti. Bir FR partisi Azure content_filter nedeniyle eksik yanıt verdi;40 çift ilk turda eksik sayıldı. Diğer38 kontrol sorunu ile birlikte78 çift otomatik tekrar turuna girdi. Tekrar turunda tüm kapsam tamamlandı.
- Son durumda1000/1000 çıktı,999 deterministik geçiş,1 biçim kuralı reddi ve1 model işareti var.
-29 başarıyla kaydedilmiş çağrının maliyeti **$0,03886823**; bu29 yanıtın service_tier değeri flex. Toplam gönderim25 ilk+5 tekrar=30 çağrıdır.
- Mevcut araç parse edilemeyen content_filter yanıtını çağrı defterine ve maliyet toplamına kaydetmiyor. Bu nedenle yukarıdaki tutar kaydedilmiş başarılı yanıtların maliyetidir; Azure faturasıyla kesin toplam uzlaştırılmış değildir. Filtrelenen yanıtta varsa token ücreti bu toplama dahil değildir. Bu araç muhasebesi sınırlaması full koşudan önce düzeltilmelidir. Tekrar turu kapsamı tamamladı, yeni ücretli koşu başlatılmadı.

## Manuel sonuç

| Karar | Native çift |
|---|---:|
| Bu incelemede sorun bulunmadı |912|
| Küçük/isteğe bağlı iyileştirme |26|
| Dil, anlam veya sözcük kullanımı düzeltme notu |7|
| Sayı/göreli gün/renk için yetersiz bağlam |10|
| Hedef sahnenin çevirisi veya fazla yakın uyarlaması notu |45|
| Toplam |1000|

Son üç satır62 farklı çifttir; bunların hepsi yanlış anlam değildir. Özellikle45 sahne notu prompt'un yeni durum üretme talebine uyumla ilgilidir ve bazıları yakınlık değerlendirmesine açıktır.26 küçük not doğru anlamı bozduğu iddiası taşımaz. Yaşam/life/vida/vie ailesi gibi katı prompt kurallarına dair3 not da bu küçük gruptadır; kullanıcının öncelikleri gereği anlam hatası sayılmadı.

### Yedi düzeltme notu

1. **DE begehren → TR örnek:** “kendi işini kurmaya arzu duyuyordu” doğal tamlayıcı kullanmıyor. “Kendi işini kurma arzusu duyuyordu” veya uygun bir arzulamak cümlesi gerekir.
2. **DE mäßig → FR örnek:** “pendant toute la tarde” içinde İspanyolca tarde kalmış; Fransızca après-midi gibi bir ifade gerekir.
3. **DE solange → EN örnek:** hedef, zaman boyunca/while anlamı; “as long as you return it tonight” ise iade şartını anlatıyor. Seçili anlamdan koşul anlamına kaymış.
4. **EN blood → DE örnek:** birincil Blut iken örnekte Blutgruppe kullanılmış; bütün birleşik sözcük boşaltılıyor. Öğrenilen “kan” yerine “kan grubu” cevabı bekleniyor. Birleşik yeni sözcük çekim sayılmamalı.
5. **ES butaca → FR tanım:** “place individuel” yerine “place individuelle” gerekir.
6. **FR étroitement → TR örnek:** “iki ekip ... yakından çalışıyor” doğal ortak çalışma ifadesi değil. Yakından ile doğal bir fiil veya yakın işbirliği ifadesi gerekir.
7. **TR yamanmak → EN tanım:** “follow someone so closely that they become a nuisance” en doğal okumada yük olan kişiyi takip edilene bağlar; yük olanın takip eden kişi olduğu açıklaştırılmalı.

İlk, ikinci, beşinci ve altıncı maddeler dil/doğallık; üçüncü anlam kayması; dördüncü farklı sözcükle cevap/cloze; yedinci tanımdaki özne belirsizliğiyle ilgilidir. Bunları topluca “7 yanlış anlam” diye sunmak doğru olmaz. Inert→DE ekranın reglos kalması ilk okumada daha güçlü işaretlenmişti; son değerlendirmede anlaşılır ama tuhaf bir örnek olarak küçük öneriye indirildi,7'ye dahil değildir.

### Boşluk ve sahne örnekleri

- Eineinhalb/bir buçuk için “Tarife ____ su bardağı süt ekle” gibi dört dildeki örnekler miktarı belirlemiyor. Kesin bir ölçüm veya denklem bağlamı gerekir.
- Ayer/dün için bugün cuma bilgisi tek başına geçmişteki alışveriş/sinema olayının hangi gün olduğunu belirlemiyor. İkinci tarih/gün bağı gerekir. Bunlar anlam hatası değil, güçlü bir boşluk ipucunun eksikliğidir.
- Turuncu için güvenlik yeleği iki dilde tek cevabı belirlemiyor; yelek sarı da olabilir. Yaygın, rengi belirleyen bir özellik daha iyi olur.
- On iki için dört örnek de hedefteki “bir yılda on iki ay vardır” cümlesini çeviriyor. Doğru ve çözülebilirler; yeni sahne kuralını karşılamıyorlar.
- Trans için EN/ES/FR örnekleri hedefteki müziğin transa sokması sahnesini tekrar kullanıyor. Şikayet etmek→EN yine soğuk yemek/çorba ve garsona şikayet sahnesini kullanıyor.

### Model işareti ve otomatik red

- **Tocino→DE Speck:** model, Speck'in yalnız işlenmiş et olduğunu düşünüp ambiguous işaretlemiş. Bu yanlış alarmdır; sözcük domuz derisi altındaki yağ dokusunu da karşılar ([Duden](https://www.duden.de/rechtschreibung/Speck)). Native içerik kabul edilebilir, karşılık değişikliği gerekmez.
- **Attacher→DE tanım:** “etwas ... anbringen, dass es hält” dilbilgisel ve anlamca doğrudur. Araç son kelimenin mastar olmasını istediği için hält'ı reddediyor. Bu içerik hatası değildir. Mevcut biçim kuralına uygun daha kısa bir tanım yazılabilir; salt bu red nedeniyle karşılık/anlam değiştirilmez.

## Öneri

V4 kaynak temizliğinden sonra da çoğunlukla doğru metin üretiyor; ancak otomatik geçiş oranı tek başına full koşu onayı için yeterli değil. Önce küçük bir v5 revizyonu önerilir:

1. Native örnekteki karşılığın **seçili anlam ve sözcük** olduğunu açıkça kontrol et; farklı anlamdaki eşsesli kullanım veya yeni birleşik sözcük çekim sayılmasın.
2. Her dilin çıktısına kısa bir son okuma ekle: başka dil sözcüğü, yanlış tamlayıcı, özne gönderimi ve doğal olmayan kalıp kalmasın. Basit, doğal örnek tercih edilsin; kelime ailesi kuralları yüzünden yapaylaşmasın.
3. Sayı/gün/renkte gerçek cloze bağlamını sınayıp keyfî cevapları yeniden yaz; sahne seçimini yazmadan önce yap ve hedefin yalnız isimlerini değiştirme.

Aynı250 anlam üzerinde v4/v5 karşılaştırması prompt etkisini gösterebilir. Bu karşılaştırma mevcut örnekleme uyum denemesidir; sonrasında ayrı bir örnekle doğrulamak gerekir. Yeni v5 API koşusu, full native üretimi veya full verification incelemesi bu pilotun parçası olarak başlatılmadı.

Kanıtlar: `reports/native_v4_pilot_2026-10-31/` altında items.json, records.json, progress.json, summary.json,1000 satırlık codex_verdicts.jsonl,5 küçük issue dosyası ve flag_verdicts.json. Log: `build/native_v4_pilot_2026-10-31.log`. Bu rapor üretim verisinde değişiklik yapmaz.
