# Ana dilde tanım + örnek pilotu: Sol ve Luna (2026-10-29, karar 91–92)

## Kurulum

- 5 hedef dil × 100 rastgele kelime (seed 91), her kelimeden 1 anlam → 500 anlam × 4 ana dil = model başına **2.000 kayıt**, 25 çağrı (20 anlam/çağrı).
- Prompt `native_content.v1`, effort medium. Araç `tools/native_pilot.py`; çıktılar `native_work/pilot/` (git dışında), veritabanına yazılmadı.
- **Luna** (gpt-6-luna) flex. **Sol** (gpt-6.1-sol) standart katman: flex ~8 dakika `429 no_capacity` verdi; kullanıcı "standart çalıştırabiliriz" dedi (aynı model, aynı kalite, iki kat fiyat).
- Her yanıt `wabeely/native.py` kontrollerinden geçti; geçemeyen kayıtlar sorunlarıyla bir kez geri gönderildi.

## Sayılar

| | Luna medium (flex) | Sol medium (standart) |
|---|---|---|
| Maliyet | **$0,057** | **$1,486** (flex'te ~$0,74 olurdu) |
| Kayıt başına | $0,00003 | $0,00074 (flex ~$0,00037) |
| Çağrı (tekrar dahil) | 35 | 30 |
| İlk turda kontrol sorunu | 300 (80'i içerik filtresine takılan 1 parti) | 91 |
| Tekrardan sonra kontrol sorunu (v1 kontrolleri) | 23 | 3 |
| Aynı çıktılar, karar 92 kontrolleriyle | 9 | 1 |
| Model işareti | 5 (+2 doğrulanamaz) | 6 (+1 doğrulanamaz) |
| Düşünme token'ı / çağrı | ~2.500 | ~100–200 |

- Luna'nın bir EN partisi (abduct, assertion…) Azure içerik filtresine takıldı (`status incomplete: content_filter`); tekrar turunda küçük partilerle geçti.
- Sol standartta çağrı başına ~90 sn; Luna flex'te ~20–30 sn.

## Claude incelemesi

Okunan: her iki modelde işaretli ya da kontrolden geçemeyen her kayıt (35) + geri kalanın aynı rastgele %10'u (196) = 231 kayıt × 2 model = 462 çıktı. Kararlar `native_work/pilot/claude_verdicts.jsonl`.

| | Luna | Sol |
|---|---|---|
| Doğru | 222 | 224 |
| Küçük sorun (doğallık, belirsiz tanım) | 6 | 7 |
| **Anlam hatası** | **1** | **0** |
| Gereksiz işaret | 2 | 0 |
| Yararlı işaret (karşılık sorununu yakaladı) | 1 | 1 |

- **Luna'nın anlam hatası:** es `ocupar` (bir görevde bulunmak) → DE tanım "sich für eine berufliche Aufgabe entscheiden" (bir göreve karar vermek).
- **Luna küçük:** primarily → ES "con preferencia" (tercihen'e kayıyor), pensar → EN "to decide", 500 → "fifty tens", iki belirsiz tanım.
- **Sol küçük:** sızıntı kuralından kaçmak için yapay tanımlar (oje → "superficies duras de las puntas de los dedos", frapper → "girişteki yüzeye elle ses çıkaracak şekilde dokunmak"), bir devrik TR cümle, rüzgâr için "mırıldanıyordu".
- **Yararlı işaretler** (veritabanındaki karşılık sorunlarını gösteriyor, ana dil metnini değil):
  - Sol: es `detener` (gözaltı) → TR birincil "tutuklamak" mahkeme kararı demek; "gözaltına almak" olmalı.
  - Luna: fr `murmurer` (su/rüzgâr) → TR birincil "mırıldanmak" insan için; su için "şırıldamak".
- **Gereksiz işaretler (Luna):** dönüşlü fiiller (se heurter, s'obstiner) "grammar" diye işaretlendi.
- **Üslup farkı:** Luna hedef dildeki örneği çoğunlukla çeviriyor; Sol çoğunlukla yeni cümle yazıyor. İkisi de kabul edilebilir.
- **Ölçek:** 231 kayıtta fark istatistik olarak ayırt edilemiyor. Anlam hatası Luna %0,4 (üst sınır ~%2,4), Sol %0 (üst sınır ~%1,6).

## Kontrollerdeki yanlış alarmlar (karar 92'de düzeltildi)

1. **Alternatif karşılıklar da yasaktı:** frapper için "vurmak", dulden için "permitir". Modeller yapay tanımlara itildi. Artık yalnızca birincil karşılık ve ailesi yasak.
2. **Çok kelimeli karşılığın tek kelimesi:** "avec" (avec sérieux), "pas" (pas mûr), "après" (l'un après l'autre), "uñas" (esmalte de uñas). Artık ifadenin tamamı ya da bütün içerik kelimeleri geçerse sorun.
3. **Çekim tanıma:** aksan değişimi (conquis/conquérir, intègre/intégrer, tolère/tolérer) ve DE ayrılabilen fiil (wechseln … ab). `form_used` üzerinden kökle eşleşiyor.
4. **EN'de alıntı harfler:** éclair. Karşılığın kendi harfleri artık serbest.

Kalan gerçek sorunlar: Luftballon için "Luft", courbé için "courbes", aragonais için "Aragon", eighty için "eight", flung (düzensiz). Bunlar tekrar turunda ya da Claude'da çözülür.

## Prompt v2 ve v3

v3 (karar 93) = v2 + koalisyonun içerik prompt'undan: diğer anlamlar, örnek tanımı tekrar etmez, dil başına üslup kuralları, örnekte CEFR seviyesi. Config varsayılanı v3; v2 hiç çalışmadı.

v2:

`prompts/native_content.v2.md` (config'de varsayılan) = v1 + üç değişiklik:
- tanımda yalnızca birincil karşılık yasak, yapay tanım yerine doğal tanım;
- dönüşlü fiil işaretlenmez;
- birincil karşılık başka bir anlama aitse örnekte alternatif kullanılır ve "ambiguous" işaretlenir.

v2 henüz çalıştırılmadı. Luna ile aynı pilotta tahmin ~$0,07–0,08.

## Tam koşu tahmini

62.926 anlam × 4 = **251.704 kayıt**, ~3.150 çağrı. Bütçe: Azure'da kalan ~$149,8 ($200 − $48,60 − pilot $1,55).

| Seçenek | Tahmin |
|---|---|
| Luna medium, flex | **~$7** |
| Sol medium, flex | ~$94 (kapasite yoksa standart ~$187, bütçeyi aşar) |
| Luna + Luna'nın işaretli/sorunlu kayıtlarına Sol ikinci görüşü (~%1) | ~$8 |

Claude payı (karar: işaretliler + %2 rastgele, 20 dil çiftine eşit):
- işaretli + kontrolden geçemeyen ~%1 → ~2.500 kayıt;
- %2 rastgele → ~5.000 kayıt (çift başına ~250);
- toplam ~7.500 kayıt. ES/FR incelemelerindeki hızla (~4.000–5.500 kayıt/pencere) **~1,5–2 pencere**.

## Öneri

Luna, Sol'la neredeyse aynı kalitede (1 anlam hatası, 231'de 0'a karşı) ve ~25 kat ucuz. Flex'te kapasite sorunu da yaşamadı. Önerim:
1. **Luna v3 mini pilot:** aynı 500 anlam, ~$0,08. v2 değişikliklerini doğrular; Claude yalnız farklı çıkan ve işaretli kayıtlara bakar.
2. **Tam koşu:** Luna medium flex (~$7). İşaretli ve tekrar sonrası geçemeyen kayıtlara Sol ikinci görüşü.
3. **Claude son kontrolü:** işaretliler + %2 rastgele.
4. **Ayrıca:** Sol ve Luna'nın işaretleri karşılık hatası da buluyor (detener, murmurer). Bu işaretler tam veritabanı incelemesine girdi olur.

## Luna v3 (karar 94)

- Aynı 500 anlam, prompt v3, Luna medium flex: $0,054. Tekrardan sonra kontrol sorunu 16; karar 94 kontrolleriyle 12, hepsi gerçek.
- v1'de sorunlu bulunan 15 kaydın 13'ü düzeldi (anlam hatası ocupar dahil). 100 rastgele v3 kaydında anlam hatası 0.
- Yeni yararlı işaret: tesettür → EN "hijab". Yeni hata türü: tanımda birincil karşılık (verschweigen); kontrol yakalıyor.
- Sonuç: tam koşu için Luna + v3.


## Tam koşu (karar 95–96)

- 62.926 anlam × 4 = 251.704 kayıt, 3.149 çağrı.
- **Luna** medium, prompt v3, flex, 12 paralel: **$6,44**; flex beklemesi neredeyse yok. Tekrardan sonra kontrolden geçemeyen 1.206, işaretli 1.525.
- **Sol** ikinci görüş (2.719 kayıt, 105 çağrı): flex'te saatlerce 429 (kapasite yok) aldı; kullanıcı onayıyla standart tier'a geçildi. Maliyet **$3,88** (tahmin $10,9; Sol beklenenden az yazdı). Sol'da geçemeyen 139, işaretli 1.204.
- Toplam $10,33; Azure toplam ~$60,5 / $200.
- İçe aktarma: 251.552 kayıt yazıldı (işaretli 1.518); iki modelde de geçemeyen **152** kayıt yazılmadı. Yedekler: `build/pipeline_*.backup_before_native_import_2026-10-29.db`, `build/content_before_native_import_2026-10-29.db`.
- Export: 20 çiftte ana dil yazılan ~12.200–13.500; eksik toplam 152, eskimiş 0, işaretli toplam 1.518; bir kayıtta (en→tr) vurgu ve boşluklu cümle yok.
- **Kalan:**
  1. Claude son kontrolü: 1.518 işaretli + 152 eksik + %2 rastgele (çiftlere eşit) + vurgusuz 1 kayıt;
  2. `apply-fixes`, `export`: eksik / işaretli / boşluklu cümle yok = 0;
  3. uygulamada `nativeDefinition`, `nativeCloze` (o zamana kadar uygulama bu ipuçlarını atlar).
