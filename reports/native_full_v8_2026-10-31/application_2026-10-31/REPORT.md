# Onaylı V8 içeriklerinin veritabanına uygulanması

Kullanıcı 2026-10-31 tarihinde düzeltmeleri veritabanına uygulama talimatı verdi. Önceki import/export yasağı bu işlem için bu açık talimatla kaldırıldı. Ücretli API veya uygulamaya yayınlama başlatılmadı.

## Sonuç

- 5 çalışma veritabanına 267.132 V8 anadil çifti yazıldı. 5.899 zorunlu inceleme kararı içeriklerle birleştirildi; eksik zorunlu kayıt 0.
- 47 benzersiz karşılık, 18 İngilizce gloss, 12 kaynak alanı düzeltmesi uygulandı. Kaynağı değişen 10 anlamın 40 anadil çifti yeniden okundu ve yeni kaynakla kontrol edildi.
- Aktarım sırasında örnek uzunluğu ve tanımda cevap sızması için iki kaynak önerisi aynı anlam korunarak yeniden ifade edildi. wornout → worn-out yazımı düzeltildi; 5 kayıt anahtarı kimlikleri korunarak taşındı.
- Dört Türkçe örnekte çekim eşleşmesi ve bir Almanca örnekte çift boşluk düzeltildi. Son dışa aktarımda sumergir#tr örneğinin yanlış daldı biçimi dalınca yapıldı; aynı dışa aktarma yardımcılarıyla yalnız bu kayıt yeniden yazıldı. Bu ekler native_revalidation_adjustments.json ve single_span_repair.json içinde.
- dist/content.db güncellendi. 267.132 tanım ve 267.132 anadil boşluğu doğrulandı; 5.899 onaylı kayıt ve tüm diğer V8 metinleri dışa aktarılan dosyayla karşılaştırıldı.
- 66.783 anlamın kimlikleri ve bütün kelime kimlikleri korundu. 18.651 bulmaca ile bunların kelime/bonus kayıtları önceki dosyayla birebir aynı.
- SQLite integrity=ok, foreign_key_check=0. 204 test geçti. Ham üretim çıktısının hash'i değişmedi. Deterministik kurallar gevşetilmedi.

## Yedek ve kanıt

Yedekler build/backups/native_v8_reviewed_2026-10-31 altında: beş çalışma DB'si, eski content.db ve eski kimlik kaydı. Son tek boşluk düzeltmesinden önce ayrıca content_before_single_span_repair.db alındı. Tam dosya yolları ve yedek hash'leri backup_manifest.json içinde.

application.json sonuç; effective_deltas.json uygulanan alanlar; application_editorial_notes.json birleştirme kararları; export_verification.json son dosya doğrulamasıdır. Kaynak kayıtlarının İngilizce martyr gloss çatışması, hedef tanıma uyan son onaylı kararla çözüldü.

## Kalan işler, sırayla

1. Güncel veritabanından yeni girdi hazırlayıp işaretsiz içerikleri de kapsayan ayrı son tam veritabanı incelemesi. Eski dondurulmuş V8 girdisi kaynak düzeltmelerinden önceki hâli temsil eder; eski aktarım yardımcılarını tekrar çalıştırma.
2. O incelemede çıkacak hataları düzeltip son veritabanını yeniden doğrulama ve sürümü hazırlama.
3. Uygulamaya yayınlama; 20 dil çiftinde tanım, örnek, boşluk, vurgu ve kullanıcı ilerlemesi testi.

Bu işlem sırasında temiz %10 örneklem, yeni ücretli inceleme, alt ajan, uygulama kodu değişikliği, publish veya push yapılmadı. Zorunlu kuyruğun bitmesi, işaretsiz tüm içeriklerin elle incelendiği anlamına gelmez.


## Güncellenen devir ve sonraki kalite sırası

2026-10-31 tarihli sonraki dokümantasyon talebinde %10 insan incelemesi tam API review öncesine önerildi. Güncel tek plan docs/plan_native_final_review_2026-10-31.md, devir docs/handoff_2026-10-31.md. Yukarıdaki önceki kısa kalan-iş listesi bu ayrıntılı sırayla tamamlanmıştır. Örneklem veya ücretli koşu başlamadı.
