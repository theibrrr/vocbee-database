# Native v6 hazırlığı — 31 Ekim 2026

Kullanıcı V6'yı istedi ve hedefini yeniden netleştirdi: anlamlı, tutarlı, doğru sözcüklerle doğal tanım ve örnek cümle. `prompts/native_content.v6.md` hazırlandı; varsayılan config V6 oldu. **Henüz V6 API pilotu yapılmadı.** Prompt'un daha iyi sonuç verdiği iddia edilmez.

## V5 gerçekte neyi eksik yaptı?

### Açık cevap sızıntısı

TR men etmek → FR birincil karşılık **interdire**.

- V5 tanımı: “interdire officiellement une action ou une activité”
- Yaklaşık anlamı: “bir eylemi veya faaliyeti resmî olarak yasaklamak”
- Sorun: tanım doğrudan cevabı içeriyor. Otomatik kontrol de reddetti; değişmeden içe aktarılmamalı.
- Tanım önerisi: “déclarer officiellement qu’une action n’est pas permise”
- Mevcut “Le règlement interdit de fumer dans les locaux.” örneği doğal ve doğru; tanımın bozulması bu cümlenin de yanlış olduğu anlamına gelmez.

### Anlaşılır ama daha doğal yazılabilecek kalıp

FR étroitement → TR birincil karşılık **yakından**, seçili anlam bağlantılı olma.

- V5 örneği: “Proje boyunca iki ekip yakından çalıştı.”
- Daha doğal, seçili anlamı koruyan örnek: “Yeni tasarım kullanıcı ihtiyaçlarıyla yakından bağlantılı.”
- İlk cümle anlaşılır; bu not doğal kullanım içindir. Bütün cümlenin anlamsız olduğu veya yanlış bir sözcük öğrettiği iddia edilmemeli.

### Yüksek ağırlıklı hata sayılmaması gereken örnekler

“Dün sipariş verdi, paket bugün geldi.” anlamca doğru, doğal ve tutarlı bir cümledir. Önceki cloze notu başka geçmiş zamanların da boşluğa uyabilmesiyle ilgilidir. Kullanıcının yeniden belirttiği amaç için mutlak tek-cevap şartı değildir; tanım ve önceki ipuçları da birlikte değerlendirilir.

Fransızca fonctionnalité ile bütün özellikler/tek bir özellik ayrımı, ince bir kapsam tutarlılığı notudur. Gerçekten başka anlam öğretmiyorsa sırf bu teknik ayrım için yüksek ağırlıklı hata etiketi kullanılmamalı. V5'teki41 sahne yakınlığı notunun büyük bölümü de anlamca doğru cümlelere aittir;41 yanlış tanım/örnek diye sunulamaz.

## V6 yaklaşımı

Öncelik sırası doğru seçili anlam ve ilişkiler → doğal dil → faydalı ipucu. Doğrudan cevap sızıntısı, yanlış sözcük/anlam, bozuk gramer, anlamsız veya yanlış olgu esas hatadır. Sıradan eş anlamlılar, başka makul boşluk cevapları, bilinen ortamlar ve yeterli öğrenici açıklamaları kabul edilir. Yeni sahne tercih edilir; tümden alakasız olay zorunlu değildir. Doğal cümle üretmek için yeterli özgürlük bırakılır.

JSON şeması, uzunluklar, dil biçimleri ve mevcut deterministik kontroller korunmuştur. Olumsuz mastarla açıklama veya başka uygun bir açıklayıcı fiil kullanılabilir; biçim hatasını düzeltmek için cevabın kendisini yazmak hâlâ yasaktır. Bir kontrolü düzeltirken anlam ve sızıntı şartları korunur.

Yeni deneyde **V5 ve V6 aynı güncel değerlendirme ölçütleriyle karşılaştırılmalı**. Ölçütlerin sadeleşmesinden kaynaklanan puan farkı model/prompt iyileşmesi gibi sunulamaz. Önceki raporlar tarihsel ölçütleriyle korunur; onların41 sahne notu yeni hedefte41 esas hata değildir.

Hazırlık doğrulaması:7 worked native örnek şema ve gerçek dil kontrollerinden geçti; mevcut25 partiyle prompt render edildi. Örnek başlıkları pilot dışıdır; önceki promptlar değişmedi. Kanıt `reports/native_v6_preparation_2026-10-31/preflight.json`. V6 pilotu/full koşu/import/publish/push yapılmadı.
