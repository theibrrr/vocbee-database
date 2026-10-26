# ES pilotu: çalışılmış örnekli prompt'lar (2026-10-26, karar 78)

DE'de izlenen yolun aynısı (karar 68; `docs/findings/de_pilot_worked_examples_2026-10-19.md`).

## Hazırlık (API yok)

**Yeniden ingest.** ES ingest'i 17 Ekim'de, çarkın 9 harfe çıkarılmasından (karar 70) önce yapılmıştı. Bu yüzden 8–9 harfli kelimeler oyuna uygun sayılmamıştı.
- `--target es ingest` yeniden çalıştırıldı.
- Çarka uygun uzunluk: 8 harf 1.623, 9 harf 1.258 kelime açıldı. Toplam 7.862 lexeme.
- Yedek: `build/pipeline_es.backup_before_reingest_2026-10-26.db`.

**Çalışılmış örnekler** (`languages/es.yaml → prompt.worked_examples`):
- senses_propose: muñeca, botella, rápido, mano, fui.
- senses_vote: muñeca, hoja, piso.
- content_generate: botella, rápido, ordenar, muñeca, llave.
- content_audit: botella, conductor, muñeca.
- translate: muñeca, ordenar, rápido, botella, suerte, excursión, nevera, acogedor.

Hiçbiri ES pilot listesinde yok (testli). İlk sürümde `content_generate`'in sistem mesajı önbellek eşiğinin altında kaldı (~1.070 token); llave örneği eklenince eşiği geçti.

**Config:** `prompts_es` = `prompts_de`. Sürümler: senses_propose.v7, senses_vote.v7, content_generate.v5, content_audit.v5, translate.v5.

## Pilot

Komut: `--target es run --pilot --redo --natives en,tr,de`. 90 kelime, 89'u anlam verdi, 144 anlam.

| | ES pilot (2026-10-26) | DE pilot (2026-10-19) |
|---|---|---|
| Maliyet | $0,183 (kelime başı $0,00203) | $0,111 |
| Genel uyuşma | %93,1 | %95,1 |
| İlk denetimde geçen tanım/örnek | %88,2 | – |
| CEFR ±1 | %97,7 | – |
| Çeviri karşılıklı kabul | en %97,9 · tr %91,7 · de %93,1 | – |
| OpenAI önbellek (yeni prompt'lar) | v5 %85,8 · v7 %91,6 | %87–96 |
| DeepSeek önbellek | %73 | – |

**Elle kontrol** (50 rastgele anlam, `reports/check_50_senses_es.csv`, Claude): 48/50 doğru.
- **honorar (pay_fee):** İspanyolcada "honorar" onurlandırmak demek; "ücret ödemek" anlamı Almanca *honorieren*'den gelmiş gibi duruyor. Anlam yanlış.
- **coger (take_grab):** İspanya'da doğru, ama Latin Amerika'da kaba bir anlamı var. Oyuna uygun işaretli; Claude incelemesinde bakılmalı.
- Küçük notlar: acuerdo DE birincil "Abkommen" (antlaşma), "Vereinbarung" daha genel olurdu; lucir (wear_show_off) DE birincil "tragen" fazla genel.

**Ölçek tahmini:** 8.903 kelime × $0,00203 ≈ **$18**, sadece ES hedef. `--estimate-only` $56 gösteriyor (yoğun saat, önbelleksiz). Bütçe sınırı $25.

## Tam çalıştırma ve sonuç (aynı gün)

| Adım | Kapsam | Maliyet |
|---|---|---|
| ES hedef, tam çalıştırma | 8.903 kelime → 13.384 anlam, uyuşma %93,8 | $14,95 |
| EN'ye ES ana dili | 13.567 anlam | $2,38 |
| TR'ye ES ana dili | 12.269 anlam | $2,31 |
| DE'ye ES ana dili | 11.595 anlam | $1,79 |
| **Toplam (pilot dahil)** | | **$21,61** |

- Kelime başına gerçek maliyet $0,00168. Pilotta $0,00203'tü; pilot kelimeleri daha çok anlamlı seçiliyor.
- Export 2.2.0-dev: 12 çift. EN, TR ve DE satırları eski dosyayla birebir aynı.
- ES bulmacaları 3.880 (karar 78).
- Çalıştırma günlükleri `build/` altında (git'te yok).
