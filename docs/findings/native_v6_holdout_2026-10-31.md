# V6 — farklı 500 anlamlık flex pilotu

31 Ekim 2026. Kullanıcı bu pilotun çalıştırılmasını ve raporlanmasını istedi; tam üretimi açıkça kapsam dışında bıraktı. **Pilot tamamlandı; tam üretim ve veritabanına aktarım yapılmadı.**

## Sonuç

500 yeni anlam için üretilen **2000 tanım–örnek çiftinin tamamı Codex tarafından doğrudan okundu**: kaynak anlam, birincil/alternatif karşılık, tanım, örnek ve form_used birlikte değerlendirildi. Mevcut araçla bütün örneklerin boşluk oluşturma kontrolü de çalıştırıldı; işaretli dilbilgisi/kalıp kayıtlarının gerçek boşlukları ayrıca incelendi.

| Ham çıktı değerlendirmesi | Çift |
|---|---:|
| Sorun notu olmayan | 1961 |
| Küçük iyileştirme veya biçim/denetim notu | 31 |
| Düzeltme gereken | 8 |
| Toplam | 2000 |

Bu örneklemde düzeltme gereken çift oranı **%0,4**. Bu, bütün veritabanının hata oranı veya %99,6 doğruluk garantisi değildir. Ölçüt, önceki V6 pilotundaki kullanıcı odaklı ölçüttür: doğru anlam, doğal dilbilgisi ve tutarlı örnek. Ortak sahne, sıradan eşanlamlılar, başka cevapların da uyabileceği boşluklar ve kozmetik yazım farklılıkları esas hata sayılmadı.

**Kararım: V6 çoğunlukla iyi içerik üretiyor; mevcut otomatik kontrollerle denetimsiz tam üretim/aktarım için yeterince güvence yok.** Sekiz açık sorunun ikisi son otomatik kontrolde tutuldu, altısı geçti. Yalnız otomatik redleri ve modelin kendi işaretlerini okumak bu altı sorunu kaçırırdı.

## Deneyin kapsamı ve maliyeti

- Her hedef dilden 100 farklı kelime, her kelimeden bir anlam: EN/TR/DE/ES/FR toplam 500 anlam; dört ana dil karşılığıyla 2000 çift ve 20 dil yönü.
- Önceki eski native pilot ve V4/V5/V6 pilotlarının hedef dil/kelime çiftleri ile prompt örnekleri dışlandı. Toplam 750 kelime çifti seçim dışı; önceki pilotlarla kelime düzeyinde çakışma **0**. Bu sadece farklı sense_key seçmek değildir.
- Seed 20261101. Çıktılar görülmeden örneklem ve değerlendirme ölçütü donduruldu. Seviyeler: A1 36, A2 97, B1 142, B2 164, C1 61. Seviye bazında eşit kota uygulanmadı.
- Prompt V6 değişmedi; aynı Luna medium/flex ve aynı deterministik denetimler kullanıldı.
- 50 ilk parti + sekiz tekrar çağrısı = **58 başarılı çağrı**. Dönen servis katmanlarının hepsi flex; kayıtlı başarısız çağrı yok.
- İlk turda 163 çift kontrolden kaldı ve bir kez tekrarlandı. Son ham çıktı: 2000 çift, 19 otomatik red, sekiz model işareti.
- Tahmin tekrar dahil yaklaşık $0,09; gerçek kayıtlı maliyet **$0,07651153**. Ek API incelemesi veya başka pilot yapılmadı.
- Girdi, prompt ve `dist/content.db` hash'leri değişmedi. Çalışan iş kalmadı.

Bu, önceki 250 anlamın geliştirme örnekleminden farklı, sabit V6 ile yapılan yeni örneklem sınamasıdır. Sonuç incelendikten sonra bu 500 kayıt da bilinen test verisi hâline gelir; ileride bunlara göre prompt değiştirilirse aynı verideki iyileşme bağımsız doğrulama diye sunulmamalı.

## Sekiz açık sorun

| Hedef / üretilen dil | Sorun | Öneri |
|---|---|---|
| DE unbeeindruckt → TR | `Pahalı teklif onu hiç etkilenmemiş bıraktı.` doğal Türkçe değil; yabancı kalıp aktarılmış | `Teklif karşısında etkilenmemiş görünüyordu.` Tanımı da etkilen- kökünü tekrar etmeden açıklamak |
| EN achievable → FR | Örnek hedef anlamla alakasız: kaptan rütbesine yükselme cümlesi; atteignable/réalisable yok | `Cet objectif est atteignable avec un peu de travail.` |
| EN armor → FR | `son lourde armure` yanlış uyum | `sa lourde armure` |
| EN outgrow → TR | `Kızım kışlık montuna artık büyüyerek sığmıyor.` mekanik ve doğal değil | Doğal örnek: `Kızım büyüdüğü için artık kışlık montuna sığmıyor.` Mevcut birincil `büyüyerek sığmamak` da yeniden ele alınmalı |
| FR allergique → TR | `bazı maddeler vücutta olumsuz tepkiye yol açan` bozuk tanım; tepki veren kişi/vücut ilişkisi kurulamamış | `vücudu bazı maddelere olumsuz tepki veren` |
| FR coucher, güneşin batması → TR | `güneşin ufkun altına doğru kaybolmak` genitif ve mastarı yanlış birleştiriyor | `ufkun altına inerek görünmez olmak` |
| TR amortisör → ES | `Los amortiguadores machen die Fahrt auf unebenen Wegen angenehmer.` İspanyolca başlayıp Almanca devam ediyor | `Los amortiguadores suavizan los golpes en caminos irregulares.` |
| TR önde → DE | `an einer Stelle, die anderen am nächsten liegt` başkalarına en yakın yeri anlatıyor; önde olmayı değil | `an der Spitze oder vor anderen Personen oder Dingen` |

Ana dil dağılımı: TR dört, FR iki, ES bir, DE bir; EN'de bu incelemede açık düzeltme gerektiren sorun bulunmadı. Bu, İngilizce üretimin her koşulda hatasız olduğu iddiası değildir.

Sekiz hatalı çıktının her biri kayıtlı ham API cevabında kendi anahtarı altında doğrulandı; rapor oluştururken yanlış satıra bağlama hatası değil. Achievable örneğinin aynısı elevation kaydında da bulunuyor; modelin tekrar cevabında girdiler arası içerik karışması görülüyor. Bu mekanizmanın genel sıklığı yalnız bu örnekten çıkarılamaz.

Yedi kayıt için somut alan düzenlemesi ayrı `proposed_fixes.jsonl` dosyasına yazıldı ve mevcut otomatik kontrollerden geçti. Outgrow için doğal cümle önerildi fakat birincil karşılığın da editoryal olarak ele alınması gerektiği açık bırakıldı. **Önerilerin hiçbiri ham çıktıya veya veritabanına uygulanmadı.**

## Otomatik redler ile gerçek hataların ayrımı

19 otomatik reddin ikisi yukarıdaki açık sorunlarla örtüşüyor: achievable/FR ve outgrow/TR. Kalan **17** red, bu incelemede yanlış anlam iddiası sayılmadı:

- Dört yanlış dil uyarısı: metinler aslında istenen dilde.
- Üç uzunluk aşımı: iki 13 kelimelik örnek, bir 16 kelimelik tanım.
- Dört doğru çekim/kelime sırası eşleştirme sorunu: `aklımdan çıkmıyor`, `le quedó pequeño`, `trat … mit Füßen`, `entsandte`.
- Dört geçerli mastar cümlesinin biçim reddi: üç Almanca yan cümleli tanım, bir İspanyolca olumsuz mastar.
- İki doğru açıklamada birincil karşılıkla aynı kök uyarısı: hängen/aufhängen ve épaule/épaulière. Mevcut kural korunuyor; kullanıcı açısından yanlış anlam diye sayılmıyor.

31 küçük notun 17'si bunlardır. Diğer 14 not doğal ifade, ayırt edicilik/bağlam, işaretlenmeden alternatif kullanımı veya açıklığı artırma önerileridir. Küçük notlar zorla hata sayısına eklenmedi.

Bir küçük not özellikle yeniden kontrol edildi: EN myth örneğinin havuç/gece görüşü iddiası sağlıklı kişi bağlamı belirtilmeden fazla genel. NIH'nin [beslenme ve göz sağlığı açıklaması](https://irp.nih.gov/our-research/research-in-action/how-to-feast-for-your-eyes) ve AAO'nun [A vitamini eksikliği açıklaması](https://www.aao.org/eye-health/diseases/vitamin-deficiency), eksiklik durumunun ayrı ele alınması gerektiğini destekliyor. Bu nedenle kesin yanlış diye saymak yerine daha açık veya tıbbi olmayan bir örnek önerildi. Ayrıca ankern fiilinin geçişliliği için sözlükler kontrol edildi; kullanım kaynaklarında farklı kapsamlar bulunduğu için tartışmalı örnek açık hata sayısına eklenmedi.

## Sekiz model işareti

Üç `ambiguous` işareti listelenmiş, uygun alternatif kullanımıyla ilgili: hastaneden çıkarma için ES dar de alta ve FR laisser sortir; toast konuşması için TR kadeh kaldırma konuşması. Beş `grammar` işareti ise ek/kalıp karşılıklarla ilgili: TR -ken, -ebilmek, -miş olmak, ki onun ve DE Sport-. İçerikleri doğrudan okundu, gerçek boşlukları incelendi; sekizi de ek bir açık anlam hatası olarak sayılmadı. Ek/kalıp kayıtlarının aktarımında mevcut inceleme kapısı korunmalı. Ayrıntı `flag_review.json` içinde.

## Tam üretimden önce önerdiğim adım

1. Doğal bir karşılık dayatmak yerine bozuk birincil karşılığı da işaretleyebilme/onarabilme yolunu netleştirmek; outgrow buna somut örnek.
2. Karışık dili kaçırıp doğru kısa cümleleri yanlış dil sayabilen denetimi ve doğru çekim/mastarları reddeden kuralları iyileştirmek. Bu pilotta üretim kodu veya kontroller değiştirilmedi.
3. Nihai incelemeyi yalnız 19 red ve sekiz model işaretiyle sınırlamamak. Anlam/doğallık için bütün çıktıyı kapsayan ayrı bir kontrol planlamak; bu geceki altı kaçan örnek bunun gerekçesi.

Yeni prompt veya başka model otomatik başlatılmadı. Kullanıcının tam üretime geçmeme talimatı korunuyor.

## Kanıtlar

`reports/native_v6_holdout_2026-10-31/`:

- `items.json`, `progress.json`: dondurulmuş seçim ve tamamlanma.
- `records.json`: değişmemiş 2000 ham çıktı.
- `codex_verdicts.jsonl`, `issues_*.json`: bütün çiftlerin incelemesi ve gerekçeler.
- `validation.json`: kapsam, otomatik kontrol, maliyet, hash ve tekrar sayıları. Tek boşluk oluşturulamayan örnek achievable/FR; diğer 1999 örnek render ediliyor.
- `review_evidence.json`: sekiz hatanın ham cevap kanıtı, iki yakalanan/altı kaçan ayrımı.
- `flag_review.json`: model işaretlerinin incelenmesi ve gerçek boşluklar.
- `proposed_fixes.jsonl`: uygulanmamış düzeltme önerileri.

Ürün kodu değişmedi; 201 testlik ürün paketi bu rapor turunda tekrar çalıştırılmadı. Bütün 2000 kayıt mevcut içerik denetimleriyle tekrar kontrol edildi; kaynak veritabanının değişmediği hash ile doğrulandı.
