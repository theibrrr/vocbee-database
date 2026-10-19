# DE pilotu: çalışılmış örnekli prompt'lar + OpenAI önbelleği — 2026-10-19

Bu not karar 67 ve 68'i kapsıyor. Komut: `--target de run --pilot --redo --natives en,tr --yes` (kullanıcı onayıyla). Pilotta 87 kelime vardı; çok kelimeli 3 pilot kelimesi DB'de bulunmadığı için atlandı.

## Maliyet ve önbellek

| | Çağrı | Giriş token | Önbellekten | Maliyet |
|---|---|---|---|---|
| DeepSeek (A) | 593 | 862 bin | %78 | $0,0528 |
| OpenAI (B) | 621 | 793 bin | **%88** | $0,0503 |
| Hakem | 33 | 20 bin | %0 | $0,0081 |
| **Toplam** | 1.247 | | | **$0,1112** |

- **Önbellek oranları:**
  - OpenAI'de yeni prompt'ların önbellek oranı %87–96. senses_merge ve translate_check eski kısa prompt'lar olduğu için %0'da kaldı.
  - Önceki çalıştırmalarda OpenAI önbellek oranı %0'dı: TR'de 39,4M girişin yalnızca 1.068 token'ı önbellekten geldi.
  - Bir prompt'un ilk çağrısı önbelleğe yazıyor; aynı saniye içindeki birkaç çağrı daha kaçırıyor, sonrakiler okuyor.
  - translate'in önbelleğe giren öneki 1.125 token; 1.024 minimumunun hemen üstünde.
- **Kelime başı maliyet:** $0,00128 (2 ana dil). Eski DE pilotunda $0,00233'tü (4 ana dil); bugünkü yöntemle 2 ana dil için tahmin $0,00154 olurdu, yani ~%17 daha ucuz.
  - OpenAI tarafı ucuzladı: B'nin girişi artık çoğunlukla 0,1× fiyatından ödeniyor.
  - DeepSeek tarafı çağrı başına ~%25 pahalandı (prompt'lar uzadı), ama DeepSeek de %78 önbellekten okuyor.
  - Hakem prompt'ları kısa; payları küçük olduğu için değiştirilmedi.
  - Maliyetin büyük kısmı hâlâ OpenAI reasoning çıktısı.
- **Tam DE için tahmin** (9.047 kelime, 2 ana dil): ~$11–13; önceki tahmin ~$14'tü. EN ve TR'ye DE çevirisi eklemek (~$5) eski prompt'larla yapılıyor, bu kısımda kazanç yok.

## Uyuşma (eski DE pilotu → yeni)

| Ölçüt | Eski | Yeni |
|---|---|---|
| GENEL (eşik %85) | %94,4 | **%95,1** |
| Anlam listesi birebir eşleşme | %38,9 | **%50,0** |
| İçerik ilk denetimde geçti | %86,7 | %89,7 |
| keep | %89,3 | %90,6 |
| CEFR ±1 | %99,2 | %96,6 |
| Çeviri karşılıklı kabul (en / tr) | %97,8 / %93,3 | %99,2 / %95,2 |
| Kelime başına anlam | 1,52 | 1,42 |

- **İki model daha sık aynı şeyi söylüyor.** En büyük artış anlam listesinde: modeller kaç anlam olduğu konusunda artık daha sık hemfikir.
- **Kelime başına anlam azaldı** (1,52 → 1,42). Örnekler daha katı ayrım gösteriyor (Flasche, schnell, Hand: tek anlam).
- **CEFR ±1 uyuşması biraz düştü** (122 karşılaştırmada 4 fark).
- **Kalite henüz Claude ile incelenmedi.** Uyuşmanın artması doğruluğun arttığını tek başına göstermez.

`es` ve `fr` satırlarındaki 3/3 değerleri eski pilottan kalan çevirilerden geliyor.

## Kalite: kör Claude incelemesi (eski ve yeni prompt çıktısı)

- **Kurulum:**
  - Eski prompt'larla üretilmiş pilot çıktısı, DB'nin bir kopyasında yerel LLM önbelleğinden yeniden kuruldu: 1.347 çağrının tamamı önbellekten geldi, ağ kapalıydı, maliyet $0.
  - İki çıktı A ve B olarak karıştırıldı; inceleyiciler hangisinin hangisi olduğunu bilmedi.
  - Her partiye iki bağımsız inceleyici baktı, ilk inceleyicinin önerileri ayrıca doğrulayıcıdan geçti. Kurallar `tools/review/RULES_de.md`.
  - Pilot listesinde küçük harfle yazılmış 3 çok kelimeli kelime (heute abend, in den ruhestand gehen, unter wasser) iki çıktıda da aynıydı; karşılaştırmadan çıkarıldı.

| | Anlam | İnceleyici 1 / 2 | İkisinin de bulduğu | Birleşim | Hata |
|---|---|---|---|---|---|
| Eski prompt'lar | 132 | 8 / 13 | 7 | 14 (%10,6) | 7 (%5,3) |
| Yeni prompt'lar (karar 68) | 123 | 18 / 14 | 12 | 20 (%16,3) | 7 (%5,7) |

- **Hata oranı aynı** (7'ye 7).
  - Eski çıktıdaki hatalar: örnek cümlede sıfatın zarf olarak kullanılması (beträchtlich, bewusst), tanımda aynı kökten kelime (rückwärts → Rücken, Änderung → anders), CEFR (Änderung A1).
  - Yeni çıktıdaki hatalar: başka kelimeye ait iki anlam (Leben "biography", Verlängerung "telephone extension"), Gedächtnis A1, TDK yazımı (köpekbalığı → köpek balığı, yasadışı → yasa dışı), tanımda aynı kökten kelime (Änderung, Übergang).
- **İyileştirme önerisi yenide daha fazla** (13'e 7): çoğu doğal olmayan örnek cümle (völlig müde, ein wirkliches Skelett) ve TR çeviri tercihleri.
- **Örneklem küçük** (~125 anlam). Fark birkaç kayıttan ibaret, ama yeni prompt'ların lehine bir işaret yok.

**Sonuç:** Yeni prompt'lar kaliteyi iyileştirmedi. Hata oranı aynı kaldı; daha fazla "cila" önerisi çıktı. Tasarruf ~%17 ve her anlam zaten Claude incelemesinden geçiyor. Karar kullanıcıya bırakıldı.

## DE tam çalıştırması (2026-10-19)

- **Komut:** `--target de run --natives en,tr --yes`, 10:52 UTC (DeepSeek indirimli saatlerde).
- **Kesinti:** 10:54'te ikinci bir aynı çalıştırma başladı (bu oturumdan değil) ve iki süreç aynı kelimeleri paralel işledi.
  - Toplam maliyet $11,25 oldu; beklenti ~$11,6'ydı.
  - Önbellek oranları: OpenAI %89, DeepSeek %83.
  - Veri bütünlüğü sağlam: yinelenen anlam, tanım ya da çeviri yok; içeriği biten her anlamın EN ve TR çevirisi var.
  - Yarışı kaybeden süreç, biten işlerin durumunu "failed" olarak yazdı. 8.874 kelimenin içerik ve 90 kelimenin anlam etiketi, içerikleri doğrulandıktan sonra `done` olarak düzeltildi (yedek: `build/pipeline_de.backup_before_status_fix_2026-10-19.db`).
  - Önlem: `run` artık DB başına tek süreçle çalışıyor (`RunLock`).
- **Sonuç:** 9.003 kelime, 11.808 anlam. Kelime başına ortalama 1,31 anlam; dağılım {1: 6.638, 2: 1.989, 3: 312, 4: 64}.
  - Genel uyuşma %93,2.
  - İnceleme kuyruğu: içerik 69, cinsiyet 31, çeviri 48.
  - Aktif olmayan 9 eski çok kelimeli biçim (e mail, im grunde …) bekleyen durumda kaldı; bunlar export'a girmiyor.
- **50 anlamlık elle kontrol:** 49/50 doğru.
  - Tek hata: Vision → "eyesight". Almancada bu anlamda kullanılmıyor; İngilizce ile yalancı eş anlam.
  - Küçük not: präsent → tr "hazır" yerine "mevcut" daha iyi olurdu.
- **Çalışılmış örneklerin kopyalanması:**
  - Hedef kelime örnek kelimelerden biri olduğunda (Flasche, Schloss, schnell, aufräumen) örnek cevap aynen kullanıldı. Cevaplar doğru olduğu için bu zararsız.
  - Başka kelimelerde iki kopya var: stecken, Schloss örneğinin cümlesini aldı (cümle doğru); rasch, schnell'in tanımını aldı (iki eş anlamlı kelimeye aynı ipucu verilmiş oldu). İncelemede bakılacak.
