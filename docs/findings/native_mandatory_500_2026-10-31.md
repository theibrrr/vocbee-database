# Zorunlu kuyruktan 500 kayıt — inceleme ve kullanım ölçümü

Kullanıcı ilk 612 çiftlik aşamanın sonunda %67 kaldığını bildirdi: başlangıç %79'dan **12 yüzde puanı** tüketildi. Ardından 5.287 dolu zorunlu kayıt içinden 500 kayıtlık ayrı bir inceleme istedi. İkinci aşamanın başlangıç kalan kullanımı **%67** olarak kaydedildi.

## Seçim

500 çift, yalnız işaretli veya otomatik kontrolden kalan 5.287 dolu kayıt içinden seçildi. Önceden tamamlanan 612 eksik çiftle çakışma yok. Seed 20261101; hedef dil × anadil × sorun kategorisi gruplarına orantılı, en büyük kalan yöntemiyle kotalandırılmış rastgele seçim yapıldı. Seçim içerik incelenmeden donduruldu. Temiz havuzdan %10 denetim başlamadı.

Hedef dil dağılımı DE78, EN142, ES108, FR83, TR89; anadil dağılımı EN42, ES74, TR116, FR117, DE151. Başlangıçta 179 otomatik red vardı; model işaretleri bu grupla kısmen çakışıyor.

## Sonuç

- **500 çift tek tek incelendi.**
- **293 çiftin mevcut tanım/örnek/form_used alanları korundu.**
- **207 çiftte 286 metin veya cevap işaretleme alanı düzenlendi.** Bu sayı gerçek anlam hatası sayısı değildir; uzunluk, yanıt kökü, doğru çekimin eşleşmemesi ve doğal anlatım düzenlemeleri de içerir.
- **8 karşılık düzeltmesi** hazırlandı; bunların ikisi bozuk gösterim/virgülle birleşmiş gramer seçeneklerinin normalleştirilmesidir.
- Güncel kaynaklarla özgün fingerprint eşleşmesi **500/500**. Sekiz düzeltme gerektiren karşılıkta son metinler önerilen yeni karşılık listesiyle doğrulandı; ilgili kaynak delta ve native metin birlikte aktarılmalıdır.
- Son deterministik kontrollerde **0 red**, boşluk üretiminde **500/500 başarı**.
- Ücretli API çağrısı **0**. Ham üretim ve mevcut export değiştirilmedi; pipeline aktarımı yapılmadı.

## Somut düzeltmeler

- forbidden/TR kaydındaki Almanca tanım ve çoğunlukla Almanca cümle Türkçeye çevrilerek yeniden yazıldı.
- pod/ES kaydındaki Almanca Samen yerine semillas yazıldı; alquiler/FR içindeki mit dieser kaldırıldı.
- tumor/DE için eine kleine Tumor → einen kleinen Tumor düzeltildi.
- ignore/TR cümlesindeki bozuk mesajıma görmezden gelerek kuruluşu düzeltildi.
- martyr/ES,FR,TR tanımlarında fail/mağdur yönü gerçek İngilizce kaynak tanımına göre düzeltildi. Yanlış İngilizce gloss ayrıca düzeltme listesine alındı.
- gasp/FR için sürekli soluk soluğa kalma anlamındaki haleter yerine aniden nefes alma karşılığı hazırlandı.
- entry/FR için katılma eylemi ile yarışmaya sunulan eser ayrıldı; counterpart değişikliği native metinle eşleştirildi.
- paça/DE kaydındaki geleneksel domuz ayağı iddiası kaldırıldı, anlaşılır yemek karşılığı hazırlandı.
- which/TR için eksik ki bağlacı, doğal bir Türkçe örnekle kullanıldı; uyurgezer/DE için örneğe gerçek karşılık eklendi.

Modelin source işaretlerinin önemli bölümü reddedildi: Türkçe Derste ve Dernek başlangıçları Almanca sanılmıştı; sıcak havada buzun küçülmesi yanlış ilan edilmişti; underground train system ifadesinin sıfat kullanımı gereksiz yere hatalı sayılmıştı. Fransızca noktalama ve şehir üzerinden ülke anlatımları, kullanıcının anlam/doğallık ölçütüne uygun oranda değerlendirildi.

## Kaynak delta ve aktarım sınırı

los, martyr, batmak ve yetim için dört İngilizce gloss düzeltmesi hazırlandı. Götürmek/dayanmak anlamı silinmedi: sözlük kaydı bu anlamı ve yönelme durumunu (-e) veriyor. Hatalı davranışlarını nesnesi için davranışlarına biçimi ayrı kaynak örnek düzeltmesi olarak hazırlandı. Bu kaynak örneği değiştiğinde diğer üç native çıktının da fingerprint/uyumluluğu yeniden ele alınmalı; henüz kaynak veriye uygulanmadı. [İncelenen sözlük kaydı](https://kelimeler.gen.tr/goturmek-nedir-ne-demek-136892); doğrudan TDK sayfasına bu araçla erişilemedi.

Onaylı 500 native kayıt, bu delta dosyalarıyla birlikte daha sonraki toplu aktarım için kayıtlıdır. Tam veritabanı review'i veya export/publish başlatılmadı. İnceleme kapanışı, uygulanmış üretim veritabanı değişikliğiyle karıştırılmamalıdır.

## İş yükü ve tüketim hesabı

Zorunlu dolu kuyrukta **4.787 çift** kaldı. Önceki 612 ile toplam **1.112 çift** editör onaylı katmanda hazır.

Kullanıcı bitiş kalanını **%49** bildirdi: **%67 → %49 = 18 yüzde puanı**. Ölçülen 500 kayda göre kaba doğrusal tahmin:

- 5.287 dolu zorunlu kaydın tamamı: **190,332 yüzde puanı**, yaklaşık1,90 tam5h kullanım hakkı.
- Şimdi kalan 4.787 kayıt: **172,332 yüzde puanı**, yaklaşık1,72 tam5h kullanım hakkı.

Örneklem orantılı seçildi, ancak düzeltmelerin karmaşıklığı, bağlam büyümesi, yuvarlama ve sonraki hız farkları nedeniyle bu bir tahmindir. Temiz %10 denetiminin tüketimini zorunlu hata kuyruğuyla aynı kabul etmek doğru değildir; gerekirse ayrı ölçülür.

Bu hak eşdeğerleri geçen saat tahmini değildir. Uzun chat'in etkisini ayırmak için kısa devirli yeni chat'te başka bir orantılı500 kaydın aynı model/efor ile ölçülmesi önerildi; henüz yapılmadı. Kısa devir reports/native_full_v8_2026-10-31/NEXT_CHAT.md içinde.

Kanıtlar: `reports/native_full_v8_2026-10-31/mandatory_500/selection.json`, `reviewed.json`, `approved_overrides.json`, `validation.json`, `translation_fixes.jsonl`, `source_gloss_fixes.json`, `source_usage_fix.json`, `source_flag_assessments.json` ve parti düzenleme dosyaları.
