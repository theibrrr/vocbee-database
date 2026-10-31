# Uygulanmış V8 — %1 rastgele doğrudan içerik incelemesi

**Sonuç: 2.612 çiftin tamamı doğrudan okundu. Çoğunluk anlamlı ve kullanılabilir; yaygın veya ağır bir bozulma görülmedi.** Bununla birlikte 9 çiftte esas düzeltme ve 21 çiftte küçük iyileştirme notu bulundu. Bulgular öneri olarak kaydedildi; bu incelemede DB’ye uygulanmadı.

| Sınıf | Çift | Oran |
|---|---:|---:|
| Sorun görülmeyen | 2.582 | %98,85 |
| Küçük iyileştirme | 21 | %0,80 |
| Esas düzeltme gerektiren | 9 | %0,34 |
| Ağır / temel anlamı bütünüyle ters veya alakasız bulgu | 0 | %0 |

Yuvarlama nedeniyle yüzdeler tam %100 etmeyebilir. Esas düzeltmelerin 7’si anlam kapsamı, karşılık veya seçili anlamla örnek uyumu; 2’si isim/sıfat yerine farklı dilbilgisel cevap biçimi kullanımıdır. Küçük notlar doğal ifade, sınırlı tanım açıklığı, dilbilgisi ve bir cevap kökü sızıntısıdır. Küçük notlar anlam hatası diye sayılmadı. “Ağır hata 0” yalnız bu örneklemdeki inceleme sonucudur; tüm DB için sıfır hata garantisi değildir.

## Kapsam ve yöntem

- Kullanıcı önce %10 yerine %1 inceleme istedi. Seçilen içerik V8 üretiminin düzeltmeler uygulanmış, güncel DB’de bulunan hâlidir. V9 çıktısı kullanılmadı.
- 267.132 çift içinden önceki 5.899 zorunlu karar ve belgelenmiş ek incelemeler dışlandı: toplam 5.901 dışlanan çift; aday havuz 261.231. Örneklem floor(%1 × havuz) =2.612.
- Sabit seed 20261107; hedef dil × anadil × CEFR tabakalarına orantılı, en büyük kalan yöntemiyle kota. Seçim içerik incelemesinden önce donduruldu. selection.json ve snapshot.json değişmez kanıttır.
- Bir çift, tek kaynak anlamın tek anadildeki tanımı + örnek cümlesi + boşluk/vurgu biçimidir. 2.612 ayrı kelime değildir. Tüm 20 dil çifti ve A1–C1 kapsandı.
- Tüm çiftlerin tanımı, örneği, karşılığı ve cevap biçimi doğrudan okundu. Gerekenlerde asıl hedef tanımı/örneği ve komşu anlamlar açıldı; yalnız İngilizce gloss’a bakılarak karar verilmedi. Model işaretleri ilk okumaya gösterilmedi.
- Tüm 2.612 kayıtlı boşluk/vurgu aralığı metinle karşılaştırıldı; ayrık/çekimli span örnekleri ayrıca açılıp okundu. 2.612 güncel kaynak parmak izi eşleşti. DB hash’i değişmedi.
- Güncel otomatik kontrolde tek ek cevap-kökü uyarısı (#692 kuruluşu → kurmak ailesi) çıktı ve küçük notlara eklendi. Diğer sorunlar semantik/doğrudan okumada bulundu; teknik kontrollerden geçmek doğru anlam garantisi değildir.
- 30 düzeltme önerisinin tamamı mevcut kontrollerden ve boşluk üretiminden geçti. Kurallar gevşetilmedi. 204 test geçti. Ücretli API, alt ajan, %10 yeni seçim, full API review ve publish yok.

## Esas düzeltmelerin tamamı

| No | Kayıt / anadil | Sorun |
|---:|---|---|
| 463 | `de/zu:marker_before_infinitive#en` | Karşılık olarak gerçek İngilizce to yerine infinitive marker etiketi verilmiş; örnek de bu etiketi anlatıyor. |
| 468 | `de/zweifach:double_twofold#tr` | İki kopya/iki kez anlamı, iki kişilik yatak örneğine kaymış. |
| 619 | `en/custody:legal_custody#tr` | Velayet tanımı, çocuk bakımının yanına değerli eşya muhafazasını da eklemiş; Türkçe karşılığın kapsamı bu değil. |
| 1082 | `es/amerindio:native_american#tr` | Avrupa’dan önce ifadesinde Avrupalıların gelişi eksik; tanım anlamı açık ve doğru kuramıyor. |
| 1501 | `es/reparación:fixing_repair#fr` | İsim réparation yerine örnekte fiil réparer kullanılıyor; doğru konudan söz edilse de öğretilen cevap biçimi farklı. |
| 1806 | `fr/grillé:burnt_out#es` | Sıfat quemado yerine bitmiş olay fiili quemó kullanılmış. |
| 2246 | `tr/enstrümantal:music_instrumental#en` | Enstrümantal müziğin tanımı yalnız yaylı/tuşlu/vurmalı çalgıları sayıp üflemelileri dışlıyor. |
| 2290 | `tr/haftalık:weekly_wages#de` | Haftalık ücret tanımı yedi gerçek iş günü şartı gibi kurulmuş; haftalık ödeme böyle bir zorunluluk ifade etmez. |
| 2421 | `tr/onun:of_that_person#fr` | Onun evi iyelik ilişkisi yerine onun hakkında konuştum örneği verilmiş; de lui farklı bir ilişkiyi gösteriyor. |

Örnek düzeltmeler: çift kişilik yatak yerine sözleşmenin iki kez yazdırılması; réparer yerine la réparation; haftalık ücret için yedi iş günü yerine yedi günlük zaman dilimi; iyelik için Sa maison… gibi doğru ilişkiyi gösteren örnek. Tam önce/sonra metinleri findings.json ve validated_proposals.json içinde.

## Küçük notların tamamı

Bunlar ağır anlam hatası değildir; bir bölümü tanımı daha açıklayıcı yapmaya yönelik editoryal öneridir.

| No | Kayıt | Tür |
|---:|---|---|
| 31 | `de/Beilage:food_side_dish#fr` | Doğal anlatım |
| 57 | `de/Eichel:acorn_fruit#es` | Tanımı açıklayıcı yapma |
| 343 | `de/gebären:give_birth#fr` | Doğal anlatım |
| 368 | `de/je:ever_at_any_time#es` | Doğal anlatım |
| 487 | `en/agreement:state_having_same#tr` | Gönderim / anlatım açıklığı |
| 596 | `en/conveniently:in_a_useful_way#tr` | Doğal anlatım |
| 680 | `en/favorite:preferred#tr` | Doğal anlatım |
| 692 | `en/found:establish_organization#tr` | Tanımda cevap ailesi |
| 701 | `en/garage:repair_shop#es` | Tanımı karşılığa daraltma |
| 750 | `en/jealous:envious#tr` | Doğal anlatım |
| 789 | `en/mile:distance_unit#de` | Küçük dilbilgisi |
| 896 | `en/relaxing:restful#tr` | Doğal anlatım |
| 1340 | `es/hindú:india_related#de` | Tanımı açıklayıcı yapma |
| 1428 | `es/paraguayo:from_paraguay#fr` | Tanımı açıklayıcı yapma |
| 1589 | `es/árabe:relating_arab_peoples#en` | Tanımı açıklayıcı yapma |
| 1667 | `fr/celtique:celtic_related#es` | Tanımı açıklayıcı yapma |
| 1800 | `fr/geler:freeze_weather#de` | Küçük dilbilgisi |
| 1830 | `fr/indirect:not_direct_route#tr` | Küçük dilbilgisi |
| 1910 | `fr/paresseux:sloth_animal#de` | Küçük dilbilgisi |
| 2544 | `tr/viyola:viola_instrument#es` | Gönderim / anlatım açıklığı |
| 2568 | `tr/zurna:wind_instrument#es` | Doğal anlatım |

## Dil çiftlerine dağılım

Her satır yalnız kendi örneklemini gösterir; küçük sayılarla diller arasında kalite sıralaması yapılamaz.

| Hedef → anadil | İncelenen | Sorunsuz | Küçük | Esas |
|---|---:|---:|---:|---:|
| de → en | 119 | 118 | 0 | 1 |
| de → es | 119 | 117 | 2 | 0 |
| de → fr | 119 | 117 | 2 | 0 |
| de → tr | 119 | 118 | 0 | 1 |
| en → de | 140 | 139 | 1 | 0 |
| en → es | 144 | 143 | 1 | 0 |
| en → fr | 142 | 142 | 0 | 0 |
| en → tr | 142 | 135 | 6 | 1 |
| es → de | 135 | 134 | 1 | 0 |
| es → en | 138 | 137 | 1 | 0 |
| es → fr | 137 | 135 | 1 | 1 |
| es → tr | 137 | 136 | 0 | 1 |
| fr → de | 129 | 127 | 2 | 0 |
| fr → en | 131 | 131 | 0 | 0 |
| fr → es | 130 | 128 | 1 | 1 |
| fr → tr | 130 | 129 | 1 | 0 |
| tr → de | 123 | 122 | 0 | 1 |
| tr → en | 126 | 125 | 0 | 1 |
| tr → es | 126 | 124 | 2 | 0 |
| tr → fr | 126 | 125 | 0 | 1 |

## Karar ve sonraki adım

Örneklemde %99,66 çiftte esas düzeltme gerektiren sorun görülmedi (küçük notlar dahil). Bu olumlu sonuç, yalnız işaretli kuyruğu kapatmanın yeterli olduğunu göstermez: 9 esas bulgu daha önce işaretsiz havuzda kalmıştı. Örneklem oranlarını tüm DB’de kesin hata adedi diye çarpmıyoruz; tabakalı küçük örneklemde nadir hata türleri hâlâ kaçabilir.

Önce bu 30 önerinin gözden geçirilip yedekli uygulanması mantıklıdır; kullanıcı bu turda inceleme ve rapor istediği için henüz uygulanmadı. Kaynak veya karşılık değişirse ilgili diğer anadiller tekrar kontrol edilmeli. Ardından native tanım/örnek/boşlukları gerçekten taşıyan API reviewer hazırlığı ve küçük pilot yapılabilir. Mevcut eski reviewer bu native alanları yüklemediğinden olduğu gibi çalıştırılmamalı. Daha büyük insan örneklemi istenirse bu 2.612 kayıt tekrar sayılmadan genişletilir; %10’a kendiliğinden geçilmez.

İki gloss yardımcı notu: religiös örneğinde ve demek çıkarım anlamında asıl hedef kaynak native metinle uyumluydu; geniş/yanlış İngilizce gloss native hata sayılmadı. Bunların kaynak notları reviewed.json içinde. Fransızca agonie’nin mecazi sıkıntı anlamı da yanlış çeviri diye reddedilmedi; tarihsel sözlükte bu kullanım doğrulanır: [Académie française, agonie](https://www.dictionnaire-academie.fr/article/A7A0624).

Kanıtlar: selection.json, snapshot.json, reviewed.json (2.612 karar), findings.json (30 not), validated_proposals.json (30 kontrol edilmiş öneri), summary.json, original_automatic_warnings.json, span_inspection.json, proposal_validation_final.json. Üretim DB’si ve eski raporlar korunmuştur.
