# 612 eksik anadil çıktısının doğrudan tamamlanması

Kullanıcı, 5 saatlik kalan kullanımını **%79** bildirerek önce 612 eksik çiftin tamamlanmasını, ardından ayrı ölçülebilmesi için 500 zorunlu kaydın incelemesini istedi. Bu aşamada yalnız 612 eksik çift ele alındı; 500'lük inceleme ve temiz havuzun %10 denetimi başlatılmadı.

## Sonuç

- **153 kaynak anlam için 612 anadil tanımı ve 612 örnek hazırlandı ve onaylandı.**
- **243 çiftin metinleri Codex tarafından doğrudan yazıldı veya düzeltildi.**
- **369 çiftin eski export'taki kullanılabilir metinleri**, güncel kaynak tanımı, örneği, gloss ve komşu anlamlarla tek tek karşılaştırılarak korundu. Tamamen yeni 612 üretim yapıldığı iddia edilmiyor.
- Ücretli API çağrısı **0**. Mevcut Azure bütçesine bu aşamada yeni API harcaması eklenmedi.
- **612/612** mevcut deterministik kontrollerden geçti, **612/612** örnekte boşluk üretildi.
- Güncel pipeline kaynak parmak izleri **612/612** girişle eşleşiyor.
- Mevcut ücretsiz test paketi **204/204** geçti.
- İki Türkçe bağlaç için gramer işaretleri bağlamda okunup editör onayıyla kapatıldı; gerekçeler ayrı kaydedildi.
- Ham API çıktıları ve `dist/content.db` değiştirilmedi. Sonuçlar onaylı düzeltme katmanında hazır; tüm native inceleme sonrasındaki aktarım aşamasında kullanılacak.

Onaylı eski export metinleri **hedef dil + lemma + sense_key** ile eşleştirildi. Aktarım için ayrıca mevcut kaynak parmak izleri kontrol edildi.

## Kalan iş ve kullanım ölçümü

Başlangıç zorunlu kuyruk 5.899 çift içeriyordu ve bu 612 eksik çift onun içindeydi. Bu aşama sonrasında **5.287 dolu zorunlu inceleme kaydı** kalıyor; 612 yeniden sayılmamalı. Önerilen temiz %10 denetimi hâlâ 26.123 çift; örneklem seçilmedi.

Başlangıç 5h kalan **%79**, kullanıcı tarafından bildirilen bitiş **%67**: tüketim **12 yüzde puanı**. Bu aşama eksik içerik tamamlama ve eski metin incelemesini karıştırdığı için sonraki 500 dolu zorunlu kaydın ölçümü ayrı tutuldu.

## Kanıtlar

- `reports/native_full_v8_2026-10-31/manual_missing/approved_overrides.json`: kabul edilmiş 612 çift, ham API sonuçlarının üzerine uygulanacak kayıtlar.
- `validation.json`: kapsam, alan ve boşluk kontrolleri, kaynak eşleşmesi, yöntem adetleri.
- `reviewed.json`, `drafts.json`, `edits_*.json`: başlangıç metinleri ve küçük partilerde editör değişiklikleri.
- `editorial_flag_approvals.json`: iki gramer işaretinin kapatılma gerekçesi.
- `progress.json`: tamamlanma ve kullanım ölçümünün beklenmesi.
