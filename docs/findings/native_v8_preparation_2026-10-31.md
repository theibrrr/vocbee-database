# V8 hazırlığı — 31 Ekim 2026

Kullanıcı daha fazla uzatmadan, doğru anlamlı ve doğal tanım/örnek üreten net bir V8 istedi. Immutable `prompts/native_content.v8.md` hazırlandı; varsayılan prompt v8 olarak güncellendi. Ücretli API koşusu, tam üretim ve veritabanına aktarım başlatılmadı.

V8'in ana işi: seçili anlamı kısa ve anlaşılır biçimde açıklamak, aynı anlamı doğal ve gramatik bir cümlede kullanmak. Nadir sahne veya mutlak tek cevap istenmiyor. Bütün cümlenin doğru dilde olması, özne/nesne ve sebep/sonuç ilişkisinin korunması, doğal karşılık ve gerçek form_used öne alındı.

V7'de model, fark ettiği yabancı kelimeyi düzeltmeden quality_language işaretiyle bırakabildi. V8 açıkça **bildiğin hatayı önce düzelt** diyor. Kalite işareti yalnız düzeltme sonrasında kalan somut şüphe için. Doğal olmayan birincil karşılık kötü cümleye zorlanmıyor; uygun alternatif veya doğal kuruluş kullanılıyor, gerçek karşılık sorunu inceleme işaretiyle tutuluyor. Bu durumda mevcut deterministik denetimler/import kapısı korunuyor.

EN/TR/DE/ES/FR için kısa dil kuralları var. Türkçe mastar/özne uyumu ve Almanca çekim/refleksif/istem yapısı özellikle açık; fakat önceki pilot kelimeleri veya düzeltme cevapları prompt'a eklenmedi. Yalnız önceki sürümlerdeki pilot dışı worked örnekler korundu.

V7'nin kalite bayrağı şeması aynı; V6 ve daha eski şemalar değişmedi.50 mevcut parti render edildi ve203 ücretsiz test geçti. Ücretsiz test ve kaynak hash kanıtı `reports/native_v8_preparation_2026-10-31/preflight.json` içinde. Bu hazırlık, V8'in API'de kusursuz sonuç vereceği veya pilotu geçtiği iddiası değildir.
