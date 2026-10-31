# V4 hariç veritabanı hazırlık turu — 31 Ekim 2026

Durum: **V4 hariç hazırlık turu tamamlandı.** Güncel dist/content.db:43540 kelime,66783 anlam,18651 bulmaca. Son bağımsız doğrulama geçti; aşağıdaki19 C1 sayı azalması açıkça korunmuştur.

Kapsam kullanıcı tarafından üç öncelikle belirlendi: anlam doğru olsun, bulmaca düzgün olsun, tanım ve örnek doğru ve doğal olsun. Kozmetik yazım veya yeterli öğrenici açıklamalarındaki teknik sözlük ayrımları tek başına düzeltme nedeni sayılmadı. Native v4 üretimi, ikinci bağımsız 500 pilotu ve full flex inceleme bu turun dışında tutuldu. Ücretli içerik API çağrısı yapılmadı.

## İçerik ve kuyruklar

- 53 kuyruk kaydı kapatıldı. Beş kaynak DB'de açık kuyruk ve content review sayısı sıfır.
- 331 düşük güvenli madde tek tek sonuçlandırıldı: 118 koruma,185 yeni anlam,3 mevcut anlamla kapsama,8 kapsama/onarım,10 onarımı doğrulama,7 silme. Kararların son kaynakla eşleştirmesi `low_decisions_final.jsonl` ve `low_reconciliation.json` içindedir.
- İlk183 eksik adaydan180 anlam doğrudan yazıldı; sayfiye/pawn/sustainable mevcut anlamlarla kapsandığı için mükerrer eklenmedi. Son uzlaştırmada yanlışlıkla kapsanmış sayılan5 kullanım daha yazıldı: EN obsess/populate/score/squad, DE einschlagen. Toplam185 yeni anlam: EN134,TR13,DE9,ES15,FR14.
- Her yeni anlamın hedef tanımı, doğal örneği, form_used ve diğer dört dilde karşılıkları doğrudan hazırlandı. İlgili isimlerde dilbilgisel cinsiyet yazıldı. İçerik gerçek dil/morfoloji/boşluk denetimlerinden geçirilip atomik, tekrar çalıştırılabilir importer ile pipeline'a işlendi; iki ücretli model tarafından denetlendiğine dair sahte işaret eklenmedi.
- Mevcut kayıtlarda174 alan düzeltmesi ve17 iç gloss düzeltmesi uygulandı.174 toplamına ilk hazırlık, kaynak takip, doğrulanmış pilot bulguları ve DE Öffentlichkeit onarımı dahildir. Gloss değişiklikleri concept ve candidate açıklamalarına da işlendi.
- V3 pilotundan kabul edilen65 alan değişikliği uygulandı.121 girişli dosyanın diğer56 alanı zaten aynı olan, birlikte kontrol edilmiş partner metinlerdi.16 reddedilen uyarı uygulanmadı; geviş için13 alanlık öneri de bunlar arasındadır. Pilot modelinin notları otomatik doğru kabul edilmedi.

## Eski düzeltmelerin rastgele denetimi

İlk150 kayıt dil başına dengeli ve risk odaklı ek örneklemdi. Bu örneklem tüm tarihsel düzeltmelerin %1'i değildi; son kontrolde yöntem açıkça düzeltildi. Beş yedek DB'deki uygulanmış manual_fixes satırlarının add_sense hariç toplamı26397'dir. Bu daha geniş tarihsel evrenden seed20261031 ile yerine koymadan, eşit olasılıklı264 kayıt seçildi; tamamı eski/yeni değer ve gerekçe ile okundu. Önceki150 ile3 çakışma vardır: toplam411 farklı eski düzeltme incelendi. Ayrıca50 yeni anlam örneklemi daha önce incelenmişti.

264 rastgele düzeltmede4 yanlış eski anlam silmesi bulundu (%1,52 gözlenen oran; bu tüm veritabanının hata oranı değildir). ES granito:pimple_skin ve TR karşıdaki:the_one_opposite, yufka:thin_fragile, yuvalamak:make_nest yeniden yazılıp eski sense_key'leriyle geri alındı. Yeni hedef tanım/örnek ve dört karşılıkları kontrol edildi. Böylece185 yeni anlama ek olarak4 eski anlam onarıldı. Poorly sağlık anlamı mevcut adjective unwell_ill kaydıyla zaten korunuyordu; mükerrer eklenmedi. Polity ve senkroni gerçek sözcüklerdir; eski uzmanlık kapsamı kararları, sözcük yanlışmış gibi yorumlanmadı.

Kanıt: `uniform_audit_manifest.json`, `uniform_audit_sample.json`, `uniform_audit_verdicts.jsonl`, `audit_restoration_results.json`, `manual_content_verification.json`.

## Bulmacalar ve kalıcı kimlikler

Başlangıçtaki317 atlanan bulmaca sayısına ek olarak kaynak anlam/seviye/oyun uygunluğu, işlev sözcükleri, grid geometrisi ve tekrar bütçeleri kontrol edildi. Böylece toplam988 geçersiz grid emekliye ayrıldı ve969 yeni grid üretildi.17682 eski grid kimliği korundu;669'unda yalnız hatalı bonus bağlantıları temizlendi. Yeni grid kimlikleri tüm tarihsel kimliklerin üstünden tahsis edildi; emekli kimlikler tekrar kullanılmadı. Sağlam gridlerin cevapları, koordinatları ve kimlikleri korunur.

Aynı geometri ve tekrar/komşu seviye kotalarıyla8 deterministik denemeye rağmen C1'de19 ikame üretilemedi: TR4,DE7,ES1,FR7. Kurallar gevşetilmedi; geçersiz gridler tutulmadı. Son toplam18651: EN4162,TR3987,DE2882,ES3841,FR3779. Bu açık bir kapasite/sayı azalmasıdır;19 bulmaca onarıldı diye sayılmamıştır.

Son ek denetimde bonus listelerinin yalnız geçerliliği değil, çarktaki tüm uygun sözcükleri kapsaması da kontrol edildi. TR28 bulmacaya32 eksik geçerli bonus bağlantısı eklendi; grid kimlikleri ve cevapları korunarak donmuş dosyalar mevcut export içine aktarıldı. Beş dilde eksik bonus listesi0; `bonus_refresh.json` kanıttır.

Kanıt: `puzzle_applied_summary.json`, `puzzle_proposal_audit.json`, `bonus_refresh.json`, `final_verification.json`. İlk kaynak yedekleri `build/readiness_backup_2026-10-30/`; ilk bulmaca yedekleri `build/puzzle_repair_final_proposal/*.json.before`; son bonus ekleme yedeği ayrı tutulur.

## Son doğrulama ve sonraki iş

201 test geçti. Bunlar importer atomikliği, tekrar çalıştırma, dört dil/gender zorunluluğu, eski silme kanıtıyla kimlik geri alma, sağlam gridlerin bütçeleri ve kimlikleri, bonus temizliği ve açık sayı azalması davranışını kapsar. Test çıktısındaki maliyet satırları mock test verileridir; bu turda ücretli üretim çalıştırılmadı.

Son bağımsız doğrulama SQLite bütünlüğü/yabancı anahtarlar, hedef tanım/örnek ve dört birincil karşılık kapsamı, boşluk/vurgu aralıkları, eski kimliklerin korunması, kaynak-donmuş-export bulmaca eşleşmesi, geometriler, tekrar bütçeleri ve bonus tamlığını ölçer. Sonuç: integrity=ok, FK ihlali0, eksik hedef metin/dört birincil karşılık0, hatalı vurgu aralığı0, eski kimlik değişikliği/kaybı0, sağlam grid payload değişikliği0, eksik bonus listesi0, atlanan bulmaca0. Final kaynak export sonrası yalnız donmuş bulmaca tabloları standart puzzles komutuyla güncellendi; yeni seviye/grid üretimi yapılmadı. Kaynak export ve son bulmaca aktarımı ayrı loglarda tutulur. final_verification.json kesin kanıttır.

Bu tur tam veri üzerinde yeni bir semantik API incelemesinin yerine geçmez; hatasızlık garantisi verilmez. Native v4 metinlerinin eksik/eskimiş kısmı bilinçli olarak tamamlanmadı. Yeni bağımsız500 pilotu ve ardından native v4/full flex sıralaması kullanıcıyla sonraki adımdır. Uygulama deposuna kopyalama, uygulama kodu değişikliği ve push yapılmadı.

Bu rapordaki JSON/JSONL kanıt dosyalarının kökü `reports/readiness_round_2026-10-30/` dizinidir.
