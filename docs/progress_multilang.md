# İlerleme: 5 dilli son veritabanı (`docs/task_full_multilang_db.md`)

> Her oturumda güncellenir. Yeni oturum buradan devam eder. En üstte güncel durum, altta günlük.

## Güncel durum (2026-10-17)

- **Görev 1 (ticari kelime listeleri): tamam (2026-10-17).** Rapor: `docs/findings/commercial_wordlists_2026-10-17.md`; izin e-postaları: `docs/findings/permission_emails_2026-10-17.md` (kullanıcı gönderir).
- Çekirdek adaylar (Ngram + 2. tur düzeltmeler, son): TR 9.859, DE 9.133, ES 8.989, FR 8.712, EN C1 1.500 → `data/derived/candidates/<dil>.tsv`.
- Repo `git init` ile açıldı (kullanıcı isteği, 2026-10-17); ilk commit `a1d4f76`.
- Görev 2 (çok hedefli üretim): başlamadı. **Onaysız Görev 2'nin ücretli kısmına geçilmez.** Ücretli hiçbir komut çalışmadı.
- Karar 60 (kapsam A1–C1 tüm çiftler, ticari kaynaklar) `decisions.md`'ye yazıldı; `plan_a1_multilang.md` başına kapsam notu eklendi.

## Ortam notları

- `.venv` bu oturumda oluşturuldu (Python 3.14): `pip install -r requirements-multilang.txt` (simplemma 2.0, zeyrek).
- Windows konsolu: Türkçe çıktılı script'lerde `PYTHONIOENCODING=utf-8` gerekli (yoksa cp1252 hatası).

## Görev 1 — adımlar

| # | Adım | Durum |
|---|---|---|
| 1 | Önceki araştırmayı oku, elenen kaynakları yeniden kontrol et | ✅ |
| 2 | Yeni kaynak ara, lisansı birincil kaynaktan doğrula | ✅ |
| 3 | `tools/fetch_sources.py`: `commonvoice`, `wikidata`, `ngram` grupları eklendi | ✅ |
| 4 | İndir: Tatoeba (5 dil, 71 MB), Common Voice CC0 cümleleri (5 dil, 410 MB), Wikidata Lexemes (654 MB) | ✅ |
| 5 | `tools/reduce_wikidata_lexemes.py` (yeni), `tools/reduce_zemberek_lexicon.py` (yeni, TR) | ✅ |
| 6 | `tools/bridge_candidates.py` (de/es/fr/tr köprüsü; pipeline_v2.db salt okunur) | ✅ |
| 7 | `tools/build_freq_tatoeba.py`: Common Voice desteği, TR kesme işareti eki, `cap` sütunu | ✅ |
| 8 | `tools/build_candidates.py` (yeni): köprü + sıklık + sözlük → `data/derived/candidates/<dil>.tsv` | ✅ |
| 9 | Google Books Ngram (CC BY 3.0, ~19 GB akış; `tools/build_freq_ngram.py`) | ✅ |
| 10 | Rapor `docs/findings/commercial_wordlists_2026-10-17.md` + izin e-postası taslakları | ✅ |
| 11 | Kullanıcı kararları 1–4 | ✅ |
| 12 | CEFRLex etkisi ölçüldü (DEV ONLY, sadece karşılaştırma): ±1 uyum ES %78, FR %75 | ✅ |
| 13 | Örnek incelemesi (30/dil×seviye) + 5 düzeltme (cinsiyet, çekim, biçim, gürültü, TR çok kelimeli) | ✅ |
| 14 | Görev 1 onayı (kullanıcı: "5 düzeltmeyi yap … sonra Görev 2'ye geç") | ✅ |

## Kullanıcı kararları (2026-10-17, hepsi önerilen seçenek)

1. Common Voice Vikipedi cümleleri **dahil**.
2. Google Books Ngram **indirilsin** (en/de/es/fr; `tools/build_freq_ngram.py`, akış halinde, ham dosya saklanmaz; parçalar `data/derived/freq/ngram_parts/`, kesilirse kaldığı yerden devam eder).
3. C1 kotası **1.500/dil**.
4. Kuyruk **girmez**; çekirdekteki çok kelimeli ifadeler sadece eşleştirme için kalır.

## Açık sorular

5. CEFRLex / Leipzig izin e-postası (öneri: CEFRLex gönder; Leipzig sadece TR sıklığı için anlamlı). Kullanıcı etkisini sordu → rapor bölüm 3b.
6. ~~Görev 1 son onayı~~ → onaylandı; Görev 2'nin kod kısmı başladı.

## Sıradaki komut

Aday listeleri son ayarlarla üretildi (yeniden üretmek gerekirse; testler yeşil):

```bash
set PYTHONIOENCODING=utf-8
.venv\Scripts\python tools\build_candidates.py de es fr tr en --c1 1500
```

Görev 1 onaylanınca Görev 2'nin kod kısmı (API'siz): `--target`, `candidates` kaynak adaptörü, dil profilleri, morfoloji.

## Günlük

- **2026-10-17** — Görev 1 başladı. CEFRLex (FLELex/ELELex/DAFlex) hâlâ CC BY-NC-SA 4.0; Leipzig indirmeleri CC BY ama ticari kullanım yazılı izne bağlı; Kelly EN lisanssız; Lexique 4 NC; SUBTLEX-DE NC-ND; DeReWo NC-ND; FrequencyWords ve wordfreq verisi CC BY-SA; GerVLPro (2026, DE A1–C2) lisans belirtmemiş. Ticari uygun bulunanlar: Tatoeba (CC BY 2.0 FR), Common Voice cümleleri (CC0), Google Books Ngram (CC BY 3.0; TR yok), Wikidata Lexemes (CC0), Zemberek sözlüğü (Apache 2.0).
- **2026-10-17 (devam)** — Aday listeleri çıktı; rapor yazıldı; karar 60 eklendi. Testler yeşil. Wikidata DE/ES/FR isim cinsiyeti %99 kapsıyor (CC0) → Vikisözlük gerekmiyor. Wikidata tr (2k) ve fr (31k) zayıf; TR için Zemberek sözlüğü eklendi.
- **2026-10-17 (devam 2)** — Kullanıcı kararları 1–4 (önerilenler). Ngram indirildi/işlendi (~40 dk). Dönüşlü fiil eşlemesi (mudarse→mudar). CEFRLex karşılaştırması: kelime seçiminde %90 örtüşme; ±1 seviye uyumu %75–78 (uzman listeleri arası uyum düzeyinde). git init + ilk commit.
- **2026-10-17 (devam 3)** — Kullanıcı 30'ar örnek inceledi; 5 düzeltme uygulandı (rapor 3c). `tools/corpus_grammar.py` eklendi. Görev 1 kapandı, Görev 2 (API'siz kod) başlıyor.
