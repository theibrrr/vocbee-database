# Görev: 5 dilli son veritabanı (TR, EN, DE, ES, FR × A1–C1) — 2026-10-17

> **Güncel devir (2026-10-31):** Üretim, 5.899 zorunlu native incelemesi ve DB'ye uygulama tamamlandı. Sonraki kalite/yayın planı için önce `docs/handoff_2026-10-31.md` ve `docs/plan_native_final_review_2026-10-31.md` okunur. Aşağıdaki eski hazırlık ve okuma listeleri tarihsel bağlamdır; bütün geçmişi yeniden inceleme.


> Bu dosya Claude Code için ana görev tanımıdır. Her oturumun başında oku. İlerlemeyi `docs/progress_multilang.md`'ye yaz (yoksa oluştur): yapılan adımlar, açık sorular, sıradaki komut. Oturum limiti ya da yeni sohbet olursa oradan devam edilir.

## Hedef

Uygulamaya (`../vocbee-app`) konacak **tek, son `dist/content.db`**:

- **20 dil çifti:** EN, TR, DE, ES, FR her biri hem ana dil hem hedef dil. Her çiftte **A1–C1**.
- **TR → EN:** mevcut A1–B2 verisi korunur (content.db 1.1.0-en-tr: incelenmiş, 1.220 düzeltme uygulanmış, 1.182 bulmaca); üzerine C1 eklenir. Mevcut EN anlam, kelime ve bulmaca ID'leri değişmez.
- **Kelime listeleri ticari kullanıma uygun kaynaklardan.** Uygulamaya giden seçimi belirleyen kaynakta ticari kullanım serbest olmalı ve share-alike yükümlülüğü olmamalı. Karar 1 ve 54'teki Openjam C1 sorunu da bu yüzden çözülmeli.
- **Bulmacalar dahil**; uygulamanın veri sözleşmesine birebir uyar.

Kapsam değişikliği: karar 57'de "diğer çiftler sadece A1" demiştik. Kullanıcı artık tüm çiftlerde A1–C1 istiyor. Bunu `docs/decisions.md`'ye **karar 60** olarak yaz (59 bulmaca kararı, dolu); `docs/plan_a1_multilang.md`'yi bu kapsama göre güncelle (adı kalabilir).

## Önce oku

1. `CLAUDE.md`, `docs/decisions.md` (özellikle 54–59), `docs/pipeline_guide.md`, `docs/plan_a1_multilang.md`.
2. `docs/findings/multilang_sources_2026-10-15.md`: önceki lisans araştırması (CEFRLex, Goethe, Leipzig ticari değil; Tatoeba CC BY; UniMorph/Vikisözlük sadece kontrol amaçlı).
3. `docs/findings/cost_model_multilang.md`, `docs/findings/puzzle_estimate_2026-10-14.md`.
4. **Uygulamanın veri sözleşmesi** (kullanıcı `../vocbee-app` klasörünü de ekleyecek; ekli değilse iste):
   - `../vocbee-app/docs/content_db.md` (§3 şema, §8 çok dilli);
   - `../vocbee-app/docs/puzzle_data_contract.md`;
   - `../vocbee-app/CLAUDE.md`.
   - Uygulama ajanının notları:
     - tek content.db, 5 dilin hepsinde `is_target = is_native = 1`;
     - `play_form` karar 58'e göre;
     - DE/ES/FR isimlerinde `grammar.gender`;
     - her ana dil için rank 1 çeviri ve `translation` ipucu;
     - hedef dilde `definition` ve `cloze` ipuçları;
     - her hedef dil için bulmacalar; kalıcı ID önekleri tr = 2, de = 3, es = 4, fr = 5;
     - yeni kaynaklar `attributions` tablosuna;
     - örnek cümlede vurgulanacak aralığı veritabanı versin (Türkçe gibi eklemeli dillerde uygulama kökten bulamıyor) — sözleşmeye bunu ekleyin.

## Ana görev 1 — Ticari kullanıma uygun kelime listeleri (A1–C1, 5 hedef dil)

Ücretli API yok. Sonuç bir rapor ve kullanıcı kararı.

1. **Araştır** (web): her hedef dil için CEFR seviyeli ya da sıklık listesi. Lisansı birincil kaynaktan doğrula: ticari kullanım, atıf, share-alike, veritabanı hakkı.
   - Önceki araştırmada elenenleri tekrar kontrol et; lisans değişmiş olabilir.
   - Ticari izin istenebilecek kaynaklar (CEFRLex/UCLouvain, Leipzig) için kısa bir izin e-postası taslağı hazırla. Kullanıcı gönderir; sen gönderme.
2. **Açık kaynak bulunamayan dil/seviye için yöntem** (önerimiz):
   - **Kavram köprüsü:** EN anlamlarının (CEFR-J A1–B2 + yeni C1) diğer dillerdeki karşılıkları; `tools/bridge_candidates.py`, `pipeline_v2.db` parmak izleri.
   - **Sıklık:** ticari uygun sıklık listesiyle eksikler eklenir ve sıralanır (Tatoeba CC BY → `tools/build_freq_tatoeba.py`; daha iyisi varsa öner).
   - **Seviye:** köprüden miras + sıklık kovası; anlam aşamasında iki modelin oyu karar verir.
   - **C1:** CEFR-J'de C1 yok, Octanove C1/C2 CC BY-SA olduğu için kullanılmıyor. EN C1 için de aynı yöntem: lisans uygun sıklık listesi + seviye oyu. Openjam yerine geçer.
3. **İndir ve hazırla:** `python tools/fetch_sources.py …`, `data/raw/<kaynak>/SOURCE.json` (url, tarih, sha256, lisans). Lisansı uygun olmayan (DEV ONLY) hiçbir kaynak son seçimi belirlememeli.
4. **Aday listeleri:** her hedef dil × seviye için aday kelime sayıları. Kabaca beklenen: hedef başına 5.000–8.000 kelime.
   - Örnek kelimeler göster; özel isim, kısaltma ve çekimli biçim temizliğini kontrol et.
5. **Rapor:** `docs/findings/commercial_wordlists_<tarih>.md` (kaynak tablosu, lisans, yöntem, sayılar, riskler). **Kullanıcıya özetle ve onay al.** Onay olmadan Görev 2'nin ücretli kısmına geçme.

## Ana görev 2 — Çok hedefli üretim sistemi (kod + ücretli çalıştırma)

Kod kısmı API'siz. Ücretli komutları kullanıcı çalıştırır ya da onay verir.

1. **Kod** (`docs/plan_a1_multilang.md` D1–D4; A1 yerine A1–C1):
   - `--target <dil>` ve hedef başına çalışma DB'si (`build/pipeline_<dil>.db`). EN için mevcut `pipeline_v2.db` aynen kalır, önbellek korunur.
   - Kaynak adaptörleri: hedef dillerin listeleri.
   - Dil profilleri: `languages/*.yaml`, karar 58 (play_form, Türkçe fiil kökü, artikel).
   - Morfoloji: DE/ES/FR için UniMorph/simplemma, TR için zeyrek.
     - Cloze ve kelime ailesi kontrolü;
     - **örnek cümlede vurgu aralığı** (yeni alan; şemayı uygulama sözleşmesiyle birlikte güncelle).
   - Yeni prompt sürümleri (eskiler değişmez):
     - `senses_propose.v6`: parmak izi dilleri parametre;
     - `content_*.v4`: dile özgü tanım kuralları;
     - `translate*`: ana dile özgü hata örnekleri.
   - Export: birden çok çalışma DB'sini tek content.db'de birleştirir; `meta.pairs` yazar; kalıcı ID'ler `data/id_registry.tsv` (dil önekli; mevcut EN ID'leri değişmez).
   - **Bulmaca aşaması:** EN için hazır (karar 59: `python -m wabeely puzzles`, `data/puzzles/en.json`, `config.yaml → puzzle`). Aynı üreteç hedef diller üzerinden döner; kurallar karar 59'daki gibi (2 bulmaca : 1 eşleştirme, çark 5–7 harf, bulmaca başına 4–8 kelime, ızgara ≤ 9×9, her kelime ≥ 3 kez esnek hedef).
     - Harfler her zaman `play_form` (karar 58); Türkçe fiil kökü, DE Ä Ö Ü, ES Ñ.
     - Kalıcı bulmaca ID'si: `dil_no × 1.000.000 + seviye_no × 10.000 + sıra` (tr = 2, de = 3, es = 4, fr = 5); her dil `data/puzzles/<dil>.json`'da dondurulur. EN bulmacaları yeniden üretilmez; sadece C1 eklenir.
     - Her dil için `languages/<dil>_game_blocklist.txt` ve dilbilgisi kelimesi listesi. Türkçe listeyi gözden geçir (ekler, zamirler, edatlar).
     - Dil başına bulmaca sayısını seviye bazında raporla. Sayılar karar 59'dakinden çok saparsa kullanıcıya sor.
   - Testler: her dil için morfoloji ve uçtan uca test; `python -m unittest discover -s tests` hep yeşil.
2. **Ücretli çalıştırma sırası.** Her adımdan önce `--estimate-only` ile maliyeti göster, onay al. DeepSeek indirimli saatleri hatırlat.
   1. `smoke`
   2. Hedef dil başına pilot (~50–90 kelime) → `report` + 50 anlamlık kontrol → bulgular `docs/findings/` altına → gerekirse yeni prompt sürümü.
   3. Hedef dil başına 500 kelimelik ölçek testi.
   4. Tam çalıştırma, hedef dil başına A1–C1, 4 ana dile çeviri; TR→EN için C1 ve EN hedefine DE/ES/FR ana dil çevirileri.
   - Tahmini toplam maliyet ≈ $85–110 (indirimli saatte alt sınır) + pilotlar; önerilen bütçe ≈ $150. Kesin rakamı tahmin komutuyla ver.
3. **Claude incelemesi** (`pipeline_guide.md` bölüm 8; `tools/review/`): her hedef × ana dil için `RULES.md` uyarlanır (TDK yerine Duden/RAE/Académie vb.). Paralel ajanlar kullanım limitini tüketir: kalan iş yüzdesini söyle, onay al. → `apply-fixes` → `export`.
4. **Son doğrulama ve teslim:**
   - Bütünlük kontrolü; eksik içerik 0; inceleme kuyruğu 0.
   - Uygulama sözleşmesine karşı denetim: 20 çift × seviye sayıları, her çiftte ipucu ve çeviri tam, `play_form` kuralları, bulmaca kuralları.
   - `dist/content_summary.txt`; `python tools/publish_to_app.py`; `docs/decisions.md` ve `docs/findings/` güncel.
   - Kullanıcıya kısa özet.

## Çalışma kuralları

- Türkçe, kısa, somut. Soruları toplu sor; kullanıcının vereceği her kararı seçenekli ve önerili sun.
- `.env` okunmaz. Ücretli komut onaysız çalışmaz. `build/pipeline_v2.db` silinmez.
- Her anlamlı adım bir commit (push'u kullanıcı ister).
- İlerleme `docs/progress_multilang.md`'de: yeni oturum oradan devam eder.
