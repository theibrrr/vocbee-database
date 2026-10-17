# 500 kelime, içerik v3 doğrulaması — 2026-10-11

Kurulum:
- `run --limit 500 --redo`. Anlam aşaması önbellekten geldi.
- İçerik ve çeviri yeniden üretildi:
  - İçerik: `content_generate`, `content_audit`, `content_arbiter` v3.
  - Çeviri: `translate.v3`.
- Ayrıca: model kaymalarını onarma, kardeş anlam farklılaştırması kapalı, a/an/the atlanıyor.

## v2 → v3

| Ölçüt | v2 (ölçek testi) | v3 |
|---|---|---|
| Genel uyuşma | %90,3 | %92,1 |
| Tanım/örnek ilk denetimde | %81,6 | %91,7 |
| İçerikte hakem kararı | %8 (73) | %2 (23) |
| İnceleme kuyruğu | 11 | 2 (ikisi de "would") |
| Başarısız kelime | 2 (inspector, master) | 0 |
| Tanımı tekrar eden örnek (kelime örtüşmesi ≥ 0,4) | 27 | 7 (kalanlar doğal cümleler) |
| İki boşluklu cümle | 2 | 0 |
| content.db | 535 kelime / 939 anlam | 536 kelime / 947 anlam |
| Maliyet (bu çalıştırma) | $0,72 | $0,32 (anlam aşaması önbellekte) |

Önceki sorunlu kayıtlar:
- dress: "She wore a beautiful red dress to the party."
- grandfather: "My grandfather tells me stories about his childhood."
- corn (nasır): "These tight shoes gave me a painful corn on my toe."
- monk, Christianity, revelation (vahiy), conversion (din değiştirme / ihtida), bookshop ("printed works"), Victorian, undo ("undid"): hepsi düzgün tamamlandı.
- inspector (müfettiş / denetçi) ve master (sahip, yüksek lisans) geldi.

Çeviri:
- 947 birincil karşılığın 123'ü değişti; çoğu export farklılaştırmasının kapanmasından.
  - Kötüleşmiş olanlar düzeldi: family aile, devil şeytan, wrong yanlış, place yer.
  - Yeni iyileşmeler: never → hiçbir zaman, incur → masrafa girmek, nest → yuva, novelty → biblo.
- Küçük gerilemeler: late "dönem sonu" → "geç".
- B1–C1'den rastgele 60 anlam okundu; açık hata yok.

İnceleme kuyruğu:
- "would" (geçmiş alışkanlık / kibar rica) için "…-erdi" gibi ek gösterimleri.
- Diğer dilbilgisi kelimeleri (at "-de", via, toward, both, its, those) kabul edilebilir.

## Karar

v3 kabul edildi → tam çalıştırma: `run --redo` (karar 52).
