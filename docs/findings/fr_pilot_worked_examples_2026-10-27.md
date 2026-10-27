# FR: çalışılmış örnekli prompt'lar, pilot ve tam çalıştırma (2026-10-27, karar 80)

DE (karar 68) ve ES (karar 78) ile aynı yol.

## Hazırlık (API yok)

**Yeniden ingest.** FR ingest'i, çark 9 harfe çıkarılmadan (karar 70) önce yapılmıştı.
- `--target fr ingest` yeniden çalıştırıldı. Çarka uygun kelime sayısı 4.310'dan 6.710'a çıktı.
- Yedek: `build/pipeline_fr.backup_before_reingest_2026-10-27.db`.

**Çalışılmış örnekler** (`languages/fr.yaml → prompt.worked_examples`):
- senses_propose: carte (3 anlam), bouteille, rapide, main, suis (uygun değil).
- senses_vote: carte, feuille, verre.
- content_generate: bouteille, rapide, ranger, carte, clé.
- content_audit: bouteille (geçti), conducteur (tanım lemmayı içeriyor), carte (örnek anlamla uyuşmuyor, cinsiyet yanlış).
- translate: carte, ranger, rapide, bouteille, chance, excursion, réfrigérateur, douillet.

Hiçbiri FR pilot listesinde yok; testler DE, ES ve FR'yi birlikte kapsıyor.

**Config:** `prompts_fr` = `prompts_de`. Sürümler: senses_propose.v7, senses_vote.v7, content_generate.v5, content_audit.v5, translate.v5.

## Pilot ($0,18)

90 kelimeden 132 anlam çıktı. mol, parage ve rentraire anlam vermedi.

| | FR (2026-10-27) | ES (2026-10-26) |
|---|---|---|
| Maliyet | $0,184 | $0,183 |
| Genel uyuşma | %95,2 | %93,1 |
| OpenAI önbellek | %88–94 | %86–92 |
| Elle kontrol | 49/50 | 48/50 |

**Elle kontrol** (`reports/check_50_senses_fr.csv`):
- Hata: cher (dear_beloved) için DE karşılığı "Lieber"; doğrusu "lieb".
- Küçük notlar:
  - extraction: EN "removal" fazla dar.
  - procéder: TR "uygulamak" tam oturmuyor.

## Tam çalıştırma ($16,11)

- 8.709 kelime → anlamı olan 8.559 kelime, 12.569 anlam.
  - 72 kelime anlam vermedi (no_senses), 78'i oyuna uygun değil (unsuitable).
- Uyuşma %93,9. Çağrı hatası 0. FR DB'nin toplam maliyeti, önceki çağrılarla birlikte $16,54.
- İnceleme kuyruğu 200 kayıt: content 111, gender 32, translation 57.
  - İçeriği kuyrukta olan 158 anlam export'a girmedi.
- **Kesinti:** çalıştırma ~%99,7'de `database is locked` hatasıyla durdu.
  - Neden: `tools/progress.py --watch` 1,4 GB'lık DB'yi okurken commit'i bekletti; varsayılan bekleme süresi 5 sn'ydi.
  - Çözüm: `wabeely/db.py` artık 120 sn bekliyor.
  - Kalan 31 kelime aynı komutla tamamlandı ($0,02).

## Mevcut hedeflere FR ana dili (aşama 3b, $9,05)

| Hedef | FR karşılığı olan anlam | Maliyet | Anlaşmazlık |
|---|---|---|---|
| EN | 13.567 / 13.567 | $2,34 | 2.678 |
| TR | 12.269 / 12.269 | $2,37 | 2.228 |
| DE | 11.595 / 11.595 | $1,94 | 2.118 |
| ES | 13.300 / 13.384 | $2,40 | 2.624 |

- **EN, "your":** ilk denemede `alternatives` 3'ten fazla geldiği için reddedildi. Yeniden denemede tamamlandı ($0,0005).
- **ES'de eksik 84 anlam:** içeriği kuyrukta olanlar; export'a zaten girmiyorlar.
- Tahmin ~$26'ydı (`--estimate-only` yine 2,5–3 kat fazla).

## Export ve bulmacalar

- content.db 2.3.0-dev: 5 hedef dil, 20 çift.
- FR: 8.485 kelime, 12.411 anlam, 84.991 çeviri. Diğer hedeflere FR karşılığı olarak 84.641 çeviri eklendi.
- **Eski 2.2.0-dev ile satır satır karşılaştırma:**
  - Silinen ya da değişen satır yok.
  - Eklenen her satır ya FR kelimesi ya da FR ana dili satırı.
- integrity=ok, foreign_key_check=0, 45.718 yeni ID.
- **Bulmacalar** (`puzzles --lang fr` → `data/puzzles/fr.json`):
  - Seviyelere göre: A1 213, A2 794, B1 1.337, B2 1.150, C1 363; toplam 3.857.
  - Çark boyu: 5 harf 11, 6 harf 204, 7 harf 775, 8 harf 1.368, 9 harf 1.499.
  - Izgara en fazla 9×9; bulmaca başına 4–8 kelime, ortalama 6,3.
  - Diğer dillerin bulmacaları ve ID'leri korundu.
