# DeepSeek Pro inceleme pilotu (2026-10-22, karar 73)

Hedef: content.db'nin tamamını (EN, TR, DE hedef; 6 çift) DeepSeek ile **sadece raporlayarak** incelemek. Düzeltme yapılmıyor; liste kullanıcıya gidiyor, kullanıcı elle kontrol edip düzeltiyor.

- Araç: `tools/deepseek_review.py`. Prompt: `prompts/content_review.v1.md`. Rol: `providers.reviewer` (deepseek-v4-pro, thinking açık, reasoning_effort high).
- Çağrılar `build/deepseek_review.db` dosyasına yazılıyor. Pipeline DB'lerine dokunulmuyor.
- Çıktı: `reports/deepseek_review/<ad>.csv`. Ayraç `;`, kodlama UTF-8 BOM; Türkçe Excel doğrudan açar. Kullanıcının dolduracağı `verdict` ve `note` kolonları boş geliyor.

## Pilot

- 202 anlam: hedef dil başına ~67, kelimeler bütün (tohum 73). 12 çağrı (parti başına en fazla 20 anlam).
- Çalışma zamanı: perşembe 10:39 UTC, indirimli saat.
- **Maliyet $0,4304** (≈ €0,37). Tahmin $0,07'ydi; aradaki fark düşünme token'larından geliyor.

| | Token | Anlam başına | Fiyat (indirimli, 1M) | Tutar |
|---|---|---|---|---|
| Giriş, önbellekten | 8.064 | – | $0,022 | ~$0 |
| Giriş, normal | 48.826 | ~242 | $0,66 | $0,032 |
| Çıkış, düşünme | 200.054 | ~990 | $1,98 | $0,396 |
| Çıkış, cevap | 968 | ~5 | $1,98 | $0,002 |

- Maliyetin %93'ü düşünme token'ı. Parti başına düşünme 7.900–26.800 token; anlam başına 540–1.550 token, ortalama ~1.000.
- Pilotta sistem mesajı 12 çağrının sadece 3'ünde önbellekten geldi, çünkü hepsi aynı anda başladı. Tam çalıştırmada neredeyse hepsi önbellekten gelir. Sabit kısım çağrı başına ~2.700 token.
- Süre: çağrı başına 100–330 sn, ortalama ~217 sn.

## Bulgular

12 bulgu, 12 anlamda (anlamların %5,9'u). EN 4, TR 4, DE 5. Claude'un ön değerlendirmesi:

| Durum | Sayı | Örnekler |
|---|---|---|
| Gerçek sorun | 7 | korrigieren tanımı küçük harfle "fehler"; untereinander TR "üst üste" yanlış; gün tanımında "güneş" (aynı kök); tümgeneral tanımında tuğgeneral/korgeneral; photographic (hafıza) DE "bildhaft" yanlış; Magister tanımı çok genel; capitalist tanımı örnekle uyuşmuyor |
| Makul, tartışılabilir | 2 | Kies C1 → B1 (B2 daha doğru olabilir); birkaç "ikiden fazla" → "birden fazla" |
| Muhtemelen yanlış alarm | 3 | aufeinander "on top of each other" (sadece 3 kelime kuralına takıldı, önerisi daha kötü); photographic TR birincil (zevk meselesi); şımarmak ikinci anlam (TDK'de ayrı anlam var) |

Yaklaşık değerlendirme: bulguların %60–75'i işe yarıyor.

## Tam veritabanına ölçekleme (37.423 anlam, ~1.909 çağrı, indirimli saat)

| Kalem | Hesap | Tutar |
|---|---|---|
| Sabit sistem mesajı (önbellekten) | 1.909 × ~2.700 = 5,2M × $0,022 | $0,11 |
| Anlam girdisi | 37.423 × ~122 = 4,6M × $0,66 | $3,0 |
| Çıkış, düşünme dahil | 37.423 × ~995 = 37,2M × $1,98 | $73,7 |
| **Toplam** | | **~$77 ≈ €66** (yoğun saatte ~$154) |

- Aralık: anlam başına düşünme 540–1.550 token olursa toplam ~€37–99.
- Beklenen liste uzunluğu ~2.200 satır (%5,9).
- Süre: 8 paralel çağrıyla ~14 saat, 32 paralel çağrıyla ~3,6 saat. Pro'nun eşzamanlılık sınırı 500.
- Önceki ilk tahmin (Pro thinking ~€10) anlam başına 120 düşünme token'ı varsayıyordu. Ölçülen değer bunun ~8 katı.

## Ucuzlatma seçenekleri (ölçülmedi)

- `reasoning_effort: low`. Aynı 202 anlamla bir pilot ~$0,1–0,2 tutar.
- Flash, thinking açık. Düşünme benzer kalırsa ~$23 ≈ €20.
- Pro, thinking kapalı: ~€4–5, ancak kalite düşük olabilir.

## Karşılaştırma: Pro high, Pro low, Flash high (aynı 202 anlam, 2026-10-22 ~10:55 UTC, indirimli saat)

Komutlar:
- `--effort low --name pilot200_pro_low`
- `--role reviewer_flash --name pilot200_flash`

Listeler: `reports/deepseek_review/pilot200*.csv`.

| | Pro high | Pro low | Flash high |
|---|---|---|---|
| Maliyet (202 anlam) | $0,430 | $0,154 | $0,126 |
| Düşünme, anlam başına | ~990 (540–1.540) | ~300 (2–464) | ~980 (358–1.995) |
| Çağrı süresi, ortalama | 217 sn | 61 sn | 76 sn |
| Bulgu (anlam) | 12 (12) | 11 (10) | 15 (15) |
| Gerçek / tartışılabilir / yanlış alarm (Claude'un ön değerlendirmesi) | 7 / 2 / 3 | 6 / 4 / 1 | 9 / 5 / 1 |
| **Tam veritabanı (×185), indirimli** | **~$77 ≈ €66** | **~$28 ≈ €24** | **~$23 ≈ €20** |
| Tam veritabanı, liste satırı | ~2.200 | ~2.000 | ~2.800 |

- **Örtüşme çok düşük.** Üç modelin birlikte bulduğu tek sorun korrigieren. Pro low ve Flash'ın ortak bulguları: erkenden, irisch. Pro high ve Flash'ın ortak bulguları: tümgeneral, photographic TR.
- Üçünün bulduğu gerçek sorunların birleşimi 17. Tek başına bir model bunun 6–9'unu buluyor, yani yakalama oranı ~%35–55. Tek bir geçiş sorunların yarısını kaçırıyor.
- **Flash + Pro low birleşimi:** 17 gerçek sorunun 12'sini buluyor. Tam veritabanında ~$51 ≈ €44 ve ~4.300 satır.
- **Sadece bir modelin bulduğu gerçek sorunlar:**
  - Pro low: Rohstoff "ham madde" (TDK'ye göre "hammadde"); antun EN "to do to" ve TR "yapmak | etmek". (irisch TR birincil "İrlanda" ülke adı; bunu Flash da buldu.)
  - Flash: baş örneği mantıksız; fail tanımında "suçu yapan"; istek EN "ask" (fiil); stajyer DE "Auszubildender"; Vaterland tanımında "Land" geçiyor.
- **Uyarı:**
  - Örneklem küçük (202 anlam). Değerlendirme Claude'un, anadil konuşanın değil.
  - Aynı model tekrar çalıştırılsa da farklı bulgular çıkabilir; düşük örtüşmenin bir kısmı rastlantı.

## Bulguların kaynağı (2026-10-22)

17 gerçek sorunun nereden geldiği:
- **1'i bekleyen DE çeviri kısmında:** stajyer → "Auszubildender".
- **1'i export hatası:** korrigieren. Claude doğru düzeltmişti, export ilk harfi küçültüyordu; 71 Almanca tanım etkilenmişti. Düzeltildi (karar 74).
- **15'i tam incelenmiş kısımda gözden kaçmış.** İki model hemfikir olsa da hata kalabiliyor; Claude incelemesi de her şeyi yakalamıyor. Kalan oran ~%5–7 (küçük örneklem).

## Yalnızca anlam: content_review.v2 + Flash thinking (karar 75)

Kullanıcı: "büyük küçük harf gibi sorunlardan ziyade anlam problemlerini yakalamak istiyorum".
- v2'nin raporlamadıkları: büyük/küçük harf, noktalama, bitişik/ayrı yazım, biçim kuralları (kelime sayısı, "to", artikel), kelime ailesi kuralı, zevk meselesi, bir seviyelik CEFR farkı.
- Komut: `--pilot-words 200 --seed 75 --role reviewer_flash --name pilot200w_flash_v2`.
- Örneklem: önceki pilottan farklı. Dil başına 67 rastgele kelime; toplam 201 kelime, 312 anlam, 18 çağrı.

**Maliyet ve token**
- Toplam $0,086. Giriş 81.780 token; hepsi aynı anda başladığı için önbellekten hiç gelmedi. Çıkış 122.835 token, bunun 121.932'si düşünme.
- Anlam başına ~390 düşünme token'ı; v1 Flash pilotunda ~980'di.
- Çağrı başına ortalama 34 sn.

**Bulgular:** 10 anlam (%3,2). Biçim bulgusu yok. Claude'un ön değerlendirmesi:

| Durum | Sayı | Bulgular |
|---|---|---|
| Gerçek | 4 | koruyucu: sıfat diye işaretli ama anlam, tanım ve çeviriler isim (koruyan kişi); Manuskript TR "taslak" (draft) dar, "el yazması / müsvedde" daha doğru; Tradition tanımı sadece aileleri sayıyor; girmek DE alternatif "kommen" tek başına anlamı vermiyor |
| Tartışılabilir | 5 | verändern A1 → B1; lack A2 → B2; competitor DE "Konkurrent"; broker tanımı dar mı; oynak "şakacı" anlamı |
| Yanlış alarm | 1 | rumänisch: tanım "Rumänien" demiyor, ama bu kasıtlı (kelime ailesi kuralı); model bunu bilmiyor |

**Tam veritabanına ölçekleme**
- 37.423 anlam × $0,000276 ≈ $10,3 ≈ €9 (indirimli saat).
- ~1.200 satır.
- 24 paralel çağrıyla ~45 dakika.

**Uyarı:** v1 Flash pilotuyla örneklem farklı olduğu için birebir karşılaştırma değil. Tek geçiş sorunların bir kısmını kaçırır (yukarıdaki karşılaştırma).

## v2: Pro low ve Flash karşılaştırması (aynı 312 anlam, tohum 75, 11:42 UTC, indirimli saat)

Komut: `--pilot-words 200 --seed 75 --effort low --name pilot200w_pro_low_v2`.

| | Flash high | Pro low |
|---|---|---|
| Maliyet (312 anlam) | $0,086 | $0,218 |
| Düşünme, anlam başına | ~391 | ~257 |
| Çağrı süresi, ortalama | 34 sn | 55 sn |
| Bulgu (anlam) | 10 (10) | 30 (27) |
| Gerçek / tartışılabilir / yanlış alarm (Claude'un ön değerlendirmesi) | 4 / 5 / 1 | 9 / 12 / 9 |
| **Tam veritabanı, indirimli** | **~$9,5 ≈ €8, ~1.200 satır** | **~$23 ≈ €20, ~3.600 satır** |

- **Örtüşme:** 4 bulgu ortak (koruyucu, Manuskript, rumänisch, broker). 6 bulguyu yalnızca Flash, 26 bulguyu yalnızca Pro low buldu.
- **Gerçek sorunların birleşimi 11.** Pro low bunların 9'unu buldu, Flash 4'ünü.
  - Yalnızca Pro low: Zahnarzt tanımında "Medizinstudium" (diş hekimleri Zahnmedizin okur); compromise DE "nachgeben" (boyun eğmek); then DE yalnızca "damals" (anlam gelecek zamanı da kapsıyor); Kind tanımı "oğul/kız" anlamını dışarıda bırakıyor, örnek ise bu anlamda; verändern tanımı dar; olarak tanımı yalnızca kişilerden söz ediyor; Radfahren TR birincil "bisiklet sürmek" fiil, kelime ise isim.
  - Yalnızca Flash: Tradition tanımı dar; girmek DE "kommen".
- **Pro low'un yanlış alarmları:**
  - seat (siyasi) TR "sandalye": Türkçede meclis sandalyesi denir, doğru;
  - seat TR "yer": "yerimizi bulduk" doğal;
  - shadow DE "beschatten": gölge vermek anlamı da var;
  - süslemek EN "to exaggerate" ve DE "aufbauschen": anlam zaten abartılı ayrıntı eklemek;
  - yığın EN "crowd": örnek "bir yığın insan";
  - auflegen EN ve TR: zevk meselesi.
- **Tartışılabilir olanlar** çoğunlukla "tanım ya da birincil karşılık biraz dar/genel" türünden (beauty, share, paste, raw, sporcu, auffordern, Pariser).
- **Sonuç:**
  - Pro low gerçek sorunların ~2 katını buluyor, ama liste ~3 kat uzun ve isabet oranı daha düşük (gerçek %30, Flash'ta %40; yanlış alarm %30, Flash'ta %10).
  - Flash daha temiz bir liste veriyor ama daha çok sorun kaçırıyor.
  - Örneklem küçük. Değerlendirme Claude'un, anadil konuşanın değil.
