# vocbee-database

VocBee'nin offline içerik veritabanını (`dist/content.db`, SQLite) üreten Python pipeline'ı. Flutter uygulaması ayrı repoda: **vocbee-app**.

- Öğrenme birimi **anlam** (sense): her anlamın kendi CEFR'i, tanımı, örnek cümlesi, çevirisi ve ipuçları var.
- İçerik iki LLM'le (DeepSeek + OpenAI) çift doğrulanır, uyuşmazlıkta hakem karar verir, sonra deterministik kontrollerden ve Claude incelemesinden geçer.
- İlk sürüm: ana dil Türkçe, hedef dil İngilizce, A1–B2. Altyapı çok dilli.

## Kurulum (Windows)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # sonra .env içine OPENAI_API_KEY ve DEEPSEEK_API_KEY yaz
python -m unittest discover -s tests
```

## Komutlar

| Komut | Ne yapar | API |
|---|---|---|
| `python -m vocbee ingest` | Kelime kaynaklarını okur → `build/pipeline_v2.db` | yok |
| `python -m vocbee smoke` | Anahtar/model kontrolü (rol başına 1 küçük çağrı) | < $0.01 |
| `python -m vocbee run --pilot \| --limit N \| --redo [--estimate-only]` | Anlam + içerik + çeviri üretimi | ücretli |
| `python -m vocbee report` | Uyuşma, karar kaynakları, maliyet → `reports/` | yok |
| `python -m vocbee review [--import file.csv]` | İnceleme kuyruğu CSV'si | yok |
| `python -m vocbee apply-fixes reports/claude_fixes.jsonl` | İncelenmiş düzeltmeleri uygular | yok |
| `python -m vocbee export` | `dist/content.db` + `dist/content_summary.txt` | yok |

Ayrıntılı rehber: [`docs/pipeline_guide.md`](docs/pipeline_guide.md). Kararlar: [`docs/decisions.md`](docs/decisions.md).

## Klasörler

```
config.yaml        ayarlar (modeller, fiyatlar, prompt sürümleri, export)
vocbee/            pipeline kodu (stages/, llm/, morph/, puzzle/, sources/)
prompts/           değişmez prompt sürümleri
languages/         dil kuralları (en.yaml, tr.yaml)
data/              kaynak kelime listeleri (raw/), pilot listesi, kalıcı ID kaydı (id_registry.tsv)
tests/             birim + uçtan uca testler (sahte provider, API yok)
tools/             analiz ve Claude inceleme yardımcıları
puzzle_investigate/ bulmaca fizibilite prototipleri + son tahmin scripti
reports/           Claude düzeltme kayıtları (claude_fixes*.jsonl) ve inceleme kuyruğu kararları
docs/              kararlar, rehber, bulgular, ilk brief
```

Git'e girmeyenler (yerelde kalır): `.env`, `build/` (LLM önbelleği, **yedekle**), `dist/`, `review/`.

## Durum

| Aşama | Durum |
|---|---|
| ingest, senses, content, translate, report, review, apply-fixes, export | ✅ TR→EN A1–B2 tamam (content.db 1.0.0-en-tr) |
| Claude incelemesi | ✅ 11.310 anlam okundu, 1.220 düzeltme |
| Bulmaca + müfredat | ⏳ bulmaca/eşleştirme dengesi kararı bekleniyor |
| Yeni dil çiftleri | ⏳ |

Kaynaklar ve lisanslar: [`ATTRIBUTIONS.md`](ATTRIBUTIONS.md).
