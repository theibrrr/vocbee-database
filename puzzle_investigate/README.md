# puzzle_investigate — bulmaca prototipleri

Bulmaca aşaması henüz pipeline'a (`wabeely/puzzle/`) yazılmadı. Bu klasör o işin hazırlığı:

| Dosya | Ne |
|---|---|
| `generate_puzzles.py` | Grid motoru (çark → yazılabilen kelimeler → yerleşim, kalite puanı) ve v1 fizibilite. Bulmaca aşaması bu motoru taşıyacak. |
| `generate_puzzles_v2.py` | Seviye geneli kurallar, tekrar sınırı, açgözlü kapsama (set cover). |
| `plan_units.py` | Bulmaca + eşleştirme ünite planı (eski veriyle). |
| `estimate_from_content_db.py` | **Güncel:** son `dist/content.db` ve güncel kurallarla bulmaca + eşleştirme tahmini. |
| `blocklist_en.txt` | Oyuna girmemesi gereken kelimeler. |
| `report*.md` | 2026-09-27 fizibilite raporları (eski, lemma bazlı veri). |

Not: `generate_puzzles*.py` ve `plan_units.py` doğrudan çalıştırılınca eski `build/pipeline.db`'yi okur. Güncel veriyle çalışmak için `estimate_from_content_db.py` kullan. Çıktılar `out*/` altına yazılır ve git'e girmez.

Son sonuç ve açık konu: `docs/findings/puzzle_estimate_2026-10-14.md`.
