# Codex görevi: anlam paketleriyle bariz hata taraması — 1.000 anlamlık ölçüm pilotu

Bu metni Codex'e yeni bir sohbette olduğu gibi yapıştır. (Hazırlayan: Claude, 2026-11-08.)

---

Merhaba. Bu repoda (`vocbee-database`) bir inceleme turu başlatıyoruz. Önce şunları oku: `CLAUDE.md`, `docs/handoff_2026-10-31.md`, `claude_to_codex.md` (§2 kurallar, §3 veri yapısı, §4 apply-fixes biçimi, §6 yayın) ve `docs/decisions.md`'nin son kararları (şu an 116). Kullanıcıyla Türkçe, kısa ve somut konuş.

## Amaç

Bütün veritabanını **anlam paketi** halinde, yalnız **bariz ve sırıtan hatalar** için taramak. Bu sohbette yalnız **1.000 anlamlık ölçüm pilotunu** yapacaksın: paketleri kendin okuyacaksın. Kullanıcı bu sırada kendi kullanım limitinin yüzde olarak ne kadar düştüğüne bakacak ve tam taramayı sana mı yoksa Azure API'ye (Luna tarar, Sol doğrular) mı yaptıracağına karar verecek. Bu yüzden her şeyi **API ile aynen sürdürülebilecek biçimde** kur: aynı paket dosyası, aynı kurallar, aynı çıktı şeması, aynı toplayıcı.

## 1. Kapsam: neyi arıyoruz, neyi aramıyoruz

Aranan (yalnız bunlar):
1. **Yanlış anlamlı karşılık**: karşılık bu anlamı vermiyor ya da başka bir anlamın karşılığı. Örnek (gerçek, veritabanında var): DE `geben` "vorhanden sein" anlamı, örnek *In der Stadt gibt es viele Geschäfte.*, EN karşılık **to be** — yanlış; doğrusu "there is" / "to exist". Aynı paketteki ES "haber", FR "y avoir", TR "bulunmak" doğru: dört karşılığı yan yana okumak bu tür hatayı gösterir.
2. **Tanım ya da hedef örnek seçili anlamı göstermiyor**, başka bir anlamı anlatıyor ya da anlamsız/yanlış bir önerme içeriyor (ör. "Kızım artık bire kadar sayabiliyor").
3. **Ana dil tanımı ya da ana dil örneği** (o dilin karşılığıyla yazılmış) yanlış anlamı veriyor, karşılığı başka bir anlamda kullanıyor, yanlış dilde yazılmış, ya da tanımda cevabın kendisi açıkça geçiyor.
4. **Paket içi tutarsızlık**: bir dildeki karşılık ile o dilin ana dil tanımı/örneği birbirine uymuyor (ör. TR karşılık "bulunmak" ama TR örnek başka bir fiil ya da başka bir anlam).

Aranmayan (asla raporlama, asla değiştirme):
- noktalama, büyük/küçük harf, boşluk, tırnak;
- cinsiyet ve artikel (der/die/das, le/la, el/la), sözcük türü etiketi, seviye (CEFR);
- yazım varyantları ve şapka (âdet/adet, TDK bitişik/ayrı yazım);
- üslup, "daha iyi bir eş anlamlı olur", daha zengin tanım isteği, eşit derecede doğru alternatiflerin sırası;
- boşluklu cümlede başka bir kelimenin de uyabilmesi (cevap tek olmak zorunda değil);
- küçük doğallık pürüzleri: cümle anlaşılır ve doğruysa dokunma.

İlke: **Emin olmadığın şeyi değiştirme.** Yanlış düzeltme, kaçırılan hata kadar zararlıdır. Bariz değilse hata değildir. Veritabanında hata oranı düşük (son %1 denetimde esas hata %0,34); 1.000 anlamda birkaç düzine bulgu beklenir, yüzlerce değil.

## 2. Bu kuralları model promptu olarak da kaydet

Yukarıdaki kapsamı, ileride Luna/Sol'a gönderilebilecek İngilizce bir model promptu olarak `prompts/sense_packet_review.v1.md` dosyasına yaz (biçim: diğer prompt dosyaları gibi `# system` … `# user` + `{{batch}}`; tek sabit sistem mesajı, önbellek için). Çözümlü örnek olarak `geben` (hatalı) ve hatasız bir paket koy; pilot örneklemindeki diğer kelimeleri örnek yapma. Sen de pilotu **bu promptun kurallarıyla** oku. Prompt dosyaları sonradan değiştirilmez; düzeltme gerekirse v2 açılır (CLAUDE.md kural 4).

## 3. Paket dosyaları (API ile ortak biçim)

`tools/review/build_sense_packets.py` yaz (salt okunur, ücretsiz). Kaynak `dist/content.db` (tam kopya; `sense_key` orada var) — önce pipeline DB'leriyle güncel olduğunu doğrula (son export 2026-10-31T22:53:31Z, o tarihten beri pipeline değişmedi). Çıktı `review_work_packets/<work>/<hedef>/`:
- `batches/batch_NNN.txt` (parti başına ~20 anlam; bir kelimenin anlamları bölünmez, kardeş anlamlar aynı partide `## WORD:` altında görünür);
- `entries.json` (anahtar → paket), `index.json`.
Bu düzen `tools/review/azure_review.py --prompt sense_packet_review.v1` ile doğrudan çalışabilmeli (WORK/batches + entries.json).

Paket biçimi (her anlam):
```
## WORD: geben
[geben:exist_there_is] verb · A1
  target definition: vorhanden sein oder an einem Ort zu finden sein
  target example: In der Stadt gibt es viele kleine Geschäfte.
  en: to be | def: <EN ana dil tanımı> | ex: <EN ana dil örneği>
  tr: bulunmak | def: … | ex: …
  es: haber | def: … | ex: …
  fr: y avoir | def: … | ex: …
```
(Karşılıkta birincil + alternatifler; ana dil metinleri `definitions` / `examples` rank 1, `lang` = ana dil.)

## 4. Pilot örneklemi: 1.000 anlam

- Sıra: **EN → DE → TR → ES → FR**, her hedef dilden **200 anlam**. Sabit tohum (ör. 20261108), CEFR'e orantılı tabakalı rastgele. Seçimi okumadan önce dondur (`selection.json`).
- Ayrıca **tohum** olarak bilinen hatalar ekle ve ayrı etiketle: `geben` (DE, "vorhanden sein" anlamı) ve `reports/native_full_v8_2026-10-31/random_1pct_2026-10-31/` içindeki 9 esas hatanın anlamları. Bunlar 1.000'e sayılmaz; yalnız "bilinen hataların kaçını yakaladım" ölçümü için. Hata oranı tohumsuz 1.000'den hesaplanır.

## 5. Okuma ve limit ölçümü

- Dil sırasıyla oku. **Her 250 anlamda bir dur** ve kullanıcıya tek satır yaz: kaç anlam okundu, kaç bulgu, kaç dakika sürdü. Kullanıcı o anda kendi limit yüzdesini not edecek. 1.000'de dur; devam etme.
- Her bulgu için kayıt (`findings.jsonl`), API çıktısıyla aynı alanlar:
  `{"key": "geben:exist_there_is", "target": "de", "field": "translation_en", "old_value": "to be", "new_value": "to exist", "alternatives": ["there is"], "form_used": "", "severity": "error", "confidence": "high|low", "reason": "<kısa İngilizce gerekçe>", "source": "codex_sense_review"}`
- `field` değerleri `apply-fixes` ile aynı: `translation_<xx>`, `definition`, `example`, `definition_<xx>`, `example_<xx>`, `native_ok_<xx>`. `drop_sense` ve `headword` bu turda **yok**.
- **Bağımlılık kuralı:** bir karşılığı değiştirirsen, o dilin ana dil tanımı ve örneği o karşılığa göre yazılmıştır ve eskimiş sayılır. Aynı bulguda `definition_<xx>` ve `example_<xx>` için yeni metin ver (yeni karşılık + uygun `form_used`), ya da metinler yeni karşılığa da uyuyorsa `native_ok_<xx>`. Hedef tanım/örnek değişirse o anlamın dört ana dil metnini de kontrol et.

## 6. Uygulama ve Excel

- Önce yedek: beş pipeline DB + `dist/content.db` (`build/*_before_sense_review_pilot_<tarih>.db`). Disk %94 dolu; gerekirse eski yedeklerden hangilerinin silinebileceğini kullanıcıya sor, kendin silme.
- Yalnız `confidence: high` olanları ve ücretsiz kontrollerden geçenleri uygula: hedef dil başına `python -m wabeely --target <t> apply-fixes <dosya>.jsonl` (`--target` alt komuttan önce). Eski değer `manual_fixes`'e yazılır, geri alınabilir. Kontrolden geçemeyen ve `low` olanlar uygulanmaz, Excel'de "bekliyor" olur.
- Sonra `export` (`.venv` ile); özet temiz olmalı (eksik/eskimiş/işaretli 0, atlanan bulmaca 0, yeni ID 0 ya da açıklanmış). Testler: `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -m unittest discover -s tests`.
- **Excel** (`openpyxl` .venv'de yok; `pip install openpyxl` ile kur ve `requirements.txt`'e ekle): `reports/sense_packet_review_pilot_<tarih>/changes.xlsx`
  - her hedef dil için bir sayfa + "Özet" sayfası;
  - sütunlar: hedef → ana dil, kelime, anlam anahtarı, alan, **önceki**, **yeni**, gerekçe, güven, durum (uygulandı / bekliyor / kontrolden geçemedi), tohum mu;
  - Excel'i uygulamadan sonra `manual_fixes`'ten üret ki "önceki" gerçekten veritabanındaki eski değer olsun.
- Toplayıcıyı `tools/review/collect_sense_review.py` olarak yaz: girdi `findings.jsonl` (ya da ileride azure_review sonuçları), çıktı hedef başına apply dosyası + Excel. API aşamasında aynı toplayıcı kullanılacak.

## 7. Rapor (pilot sonu)

`docs/findings/sense_packet_review_pilot_<tarih>.md` ve `docs/decisions.md` → karar 117 (CLAUDE.md'deki "şu an N"yi güncelle). İçerik:
- okunan anlam sayısı (dil başına), süre, 250'lik duraklardaki bulgu sayıları;
- bulgu sayısı ve oranı (tohumsuz), türlere göre (karşılık / tanım / örnek / ana dil / tutarsızlık);
- tohumların kaçı yakalandı;
- uygulanan / bekleyen / kontrolden geçemeyen;
- tam tarama için iki seçeneğin tahmini: (a) Codex okursa 66.783 anlam için gereken süre (pilot hızından), (b) API: `azure_review.py --estimate-only` ile Luna (tarama) ve Sol (yalnız işaretlileri doğrulama) tahmini. Azure bütçesi: harcanan ~$123 / $200 (`python tools/review/azure_review.py --costs` ile doğrula). Flex varsayılan; kapasite yoksa bekler, kullanıcı söylemeden standarda geçme. Tier değiştirirken biten partileri yeniden gönderme (önbellek anahtarı tier'ı içerir).

## 8. Yapma

- API çağrısı yapma (bu pilot ücretsiz; API aşaması ayrı onayla).
- `publish_to_app.py` çalıştırma ve uygulama reposuna dokunma; kullanıcı ayrıca isteyecek.
- `--force` ile bulmaca üretme, `.env`'i okuma, prompt dosyalarını sonradan değiştirme.
- Push etme; anlamlı adımlarla commit et, push'u kullanıcı ister. Bitince çalışma alanı temiz olsun (geçmişte iki kez bütün iş commit'siz kaldı).
- 1.000'den sonra devam etme; kullanıcı kararı bekle.
