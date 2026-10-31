# İçeriği tamamlama ve Azure ile son inceleme planı

Bu belge 2026-10-30 sohbetindeki plan önerisidir; ücretli koşu onayı değildir. Bu aşamada yalnız planlama yapıldı.

## Öncelikler

Anlam ve karşılık doğruluğu; oynanabilir ve içerikle tutarlı bulmacalar; doğru, doğal, mantıklı tanım ve örnek; boşluklu örneğin gerçekten seçilen anlamı öğretmesi. Anlamı değiştirmeyen şapka, yazım tercihi ve kozmetik üslup önerileri kapsam dışı. Kadın biçimleri, bilinçli dilbilgisi maddeleri ve korunmasına karar verilmiş çekimli biçimler mevcut kararlara göre korunur. Başlık değişiklikleri yapılmaz.

## Sıra

1. Yeni 38 anlamın inceleme kuyruğunu kapat; 3.883 yeni anlamdan ~50 rastgele örnek kontrol et. Kabul/ret/düzeltme gerekçelerini kaydet.
2. 331 düşük güvenli kararı tek tek sonuçlandır. Silme, yeni anlam veya kaynak içerik değişikliği varsa izlenebilir düzeltme kaydı tut. Yeni anlamın ücretli üretimi gerekiyorsa ayrı tahmin ve onay al.
3. Önceki 14.944 + 431 düzeltmeden yaklaşık %1 tabakalı denetim yap; eski/yeni metni karşılaştır, yanlışları geri al. Silme/tür gibi riskli işlemler yeterince temsil edilsin; çeviri kayıtları 20 çifte yayılsın.
4. 500 anlamlık Codex pilotundaki 7 hata, 6 iyileştirme ve 2 doğrulama maddesini sonuçlandır. Hedef kaynak hatalarını v4 öncesinde düzelt. Zaten v4 ile değişecek eski ana dil metinlerini gereksiz yere yeniden yazmak yerine bulguları v4 kabul kontrollerine taşı. İki belirsiz maddeyi otomatik silme.
5. Bulmaca onarımını genişlet: yalnız 317 atlanan bulmaca değil; güncel game_eligible, play_form ve CEFR rolüyle uyuşmayan yayımlanmış bulmacaları da tüm dillerde tara. Pilotun 774 bağlı bulmacasında 19 böyle kayıt bulundu; 19 tüm veritabanının toplamı değildir. Sağlam kimlikleri koru, emekli kimlikleri yeniden kullanma; --force kullanma. Etkilenen bulmacaları onar; çark, yerleşim, bonuslar ve seviye/tekrar kurallarını doğrula.
6. Temiz hedef kaynak üzerinden ana dil v4 tam üretimi: Luna flex, işaretli/geçemeyenlere Sol ikinci görüşü, yedek sonrası içe aktarma. Mevcut kabaca tahmin $9–11; güncel sayılarla yeniden hesaplanacak. Source işaretleri hedef içerik düzeltmesi gerektirir; düzeltmeden sonra yalnız etkilenen ana dil metinlerini yeniden üret. Eksik/eskimiş/işaretli kayıtları sonuçlandır.
7. Güncel export'un sabit bir kopyasını/fingerprint'ini al. Final verification prompt'unun yeni sürümünü ve kayıt bazında kapsam takibini hazırla. Azure GPT-6.1 Sol medium flex ile küçük pilot yap, sonuçların isabetini ve gerçekleşen maliyeti ölç. Ardından ayrıca onaylanmış bütçeyle tam inceleme yap.
8. Son inceleme notlarını Codex değerlendirir. Uygun düzeltmeler pipeline'a audit kaydıyla uygulanır; hedef kaynak değiştiyse ilgili ana dil metinleri yenilenir. Değişen kayıtlar yeniden kontrol edilir. İşaretlenmeyenlerden küçük, 20 çifte dengeli örneklem de incelenir; bu modelin kaçırdığı hata riskini ölçmeye yardımcı olur. Bulmacalar tekrar doğrulanır; export ve yayın kontrolleri tamamlanır.
9. Son export → publish_to_app.py. Uygulamadaki .gz paketlemesi uygulama tarafında yapılır.

## Final verification tasarımı

- Kapsam: son durumda mevcut bütün anlamlar ve her birinin dört ana dil çifti; hedef tanım/örnek ve ana dil tanım/örnekleri dahil. Bugünkü taban 66.563 anlam; önceki adımlar sayıyı değiştirebilir.
- Aynı kelimenin kardeş anlamları bağlam olarak gösterilir. Asıl işaretler belirli sense_id ve native_lang üzerinden tutulur; tek belirsiz genel tick yeterli değildir.
- Küçük partiler kullanılır, fakat her anlam birer birer değerlendirilir. Parti çalıştırmak tek tek inceleme kapsamını kaldırmaz.
- Her anlam için hedef içerik durumu, her ana dil için karşılık/tanım/örnek durumu açıkça döner: ok / issue / uncertain. Sorunlu alanda eski metin, gerekçe, öneri ve güven belirtilir. Temiz kayıtlarda uzun açıklama istenmez.
- Eksik/tekrarlı ID, eksik dil çifti, yarım yanıt veya çözümlenemeyen çıktı kapsam tamamlandı sayılmaz. Tekrar yalnız eksik partiler için yapılır; kaynak hash'i inceleme boyunca sabit kalır.
- Anlam hatası ile kozmetik öneri ayrılır. Yanlış düzeltme kaçırılan hata kadar zararlıdır. Doğru alternatif çeviriler yalnız örneğe farklı biçimde uyuyor diye çıkarılmaz.
- Bilinen hatalı pilot örnekleri + temiz kontrol örnekleriyle prompt sınanır. Bilinen örneklerdeki başarı, rastgele tüm veri üzerinde duyarlılık ölçümü diye sunulmaz.
- Geometri, çark çokluğu, bonus üretilebilirliği, güncel anlam uygunluğu ve kimlik korunumu kodla doğrulanır. Dilsel incelemedeki ok işareti, bulmaca motorunun yapısal denetiminin yerine geçmez.
- Flex kapasitesinde beklenir; kendiliğinden standarda geçilmez. Önbellek ve istek kimlikleri korunur. Tahmin, bütçe sınırı ve ücretli koşu için ayrı açık kullanıcı onayı gerekir.

## Bütçe

Yerel build/azure_review.db salt okunur sorgusu: kayıtlı toplam $112,0044. Devir belgesindeki başlangıç kredisi $200 kabul edilirse yaklaşık $87,9956 kalır. Bu, Azure portalından doğrulanmış canlı bakiye değildir.

V4 ve son incelemenin maliyetleri ayrıdır. Önceki hedef içerik + dört çeviri Sol incelemesi $43,21 idi; dört ana dilde tanım/örneğin de eklenmesi kapsamı büyütür. Bu nedenle kalan bütçenin her şeye kesin yeteceği varsayılmaz. Final pilotu maliyet ölçümü için gereklidir; harcamanın tamamını final koşuya ayırmadan önce üretim/onarım tekrarlarına pay bırakılır.

## Yayına hazır sayma koşulları

Kayıtların tamamı inceleme çıktısında mevcut; çözülmemiş yüksek önem/güven sorunu yok; hedef metin ve karşılıklarda eksik yok; ana dil metinlerinde açıklanmamış eksik/eskimiş/işaretli yok; onarım kapsamındaki bulmacalar tutarlı; kalıcı kimlik kontrolleri, bütünlük/yabancı anahtar kontrolleri ve gerekli testler geçiyor. İstisnalar varsa kullanıcıya açıkça bildirilir. Bu koşullar yayına hazır olmayı tanımlar; dilsel içeriğin mutlak %100 hatasız olduğunu kanıtlamaz.
