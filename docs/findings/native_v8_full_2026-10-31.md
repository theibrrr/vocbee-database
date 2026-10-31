# V8 tam üretim sonucu ve inceleme kapsamı — 31 Ekim 2026

Üretim worker'ı ve inceleme raporu başarıyla sonlandı (iki çıkış kodu da 0). Bitiş 18:53 UTC / 19:53 Berlin. Sonuç anahtarları, dondurulmuş 66.783 anlam × dört anadil = 267.132 beklenen kayıtla birebir eşleşiyor. Bu, bütün çıktılar geçerli veya içerik dolu demek değildir: 612 kayıtta model çıktısı yok. Ham yanıtlar korunuyor; pipeline aktarımı ve son tam veritabanı review'i henüz yapılmadı.

| Kapsam | Çift sayısı |
|---|---:|
| Beklenen toplam | 267.132 |
| Modelin işaretledikleri | 3.493 |
| Otomatik kontrolden kalanlar | 2.489 |
| İkisinde de bulunanlar | 83 |
| Birleşik zorunlu kuyruk | **5.899** |
| Kuyrukta çıktısı bulunanlar | 5.287 |
| Kuyrukta çıktısı hiç oluşmayanlar | 612 |
| İşaretsiz ve otomatik kontrolleri geçenler | **261.233** |
| Bu temiz havuzun yuvarlanmış %10'u | **26.123** |
| Zorunlu kuyruk + %10 denetim | **32.022** |

Bir çift, bir anlamın tek anadildeki tanımı ve örneğidir. 32.022 çift, 64.044 metin alanı demektir; 32.022 farklı kaynak anlam değildir. Zorunlu kuyruk 4.322 farklı kaynak anlamla ilişkilidir. 612 çiftin 1.224 metin alanı tamamlanmalıdır; kalan 31.410 dolu çift okunur ve gerektiğinde düzeltilir.

## Hedef dile göre zorunlu kuyruk

| Hedef dil | Çift | Kuyruk | Temiz havuz |
|---|---:|---:|---:|
| EN | 58.596 | 1.628 | 56.968 |
| TR | 50.980 | 1.072 | 49.908 |
| DE | 48.808 | 933 | 47.875 |
| ES | 55.916 | 1.281 | 54.635 |
| FR | 52.832 | 985 | 51.847 |

## İşaretler ve otomatik sonuçlar

Model işaretleri: 1.950 ambiguous, 955 pipeline unverifiable, 284 source, 159 grammar, 145 quality_* (91 equivalent, 29 language, 17 grammar, 6 cloze, 2 naturalness). Bunlar doğrulanmış hata sayıları değildir. Alternatif karşılık veya gramer yapısı notları da kuyruğa girer.

Otomatik sorunlar arasında 612 eksik çıktı, 661 karşılık eşleştirme, 527 cevap/kök sızıntısı ve 394 fiil tanımı şablonu kontrolü var. Bir kayıtta birden fazla kontrol sorunu bulunabilir; kategori adetleri toplanarak kayıt sayısı çıkarılmaz. Eşleştirici ve şablon yanlış retleri, gerçek hatalardan ayrılmalı; kontroller topluca gevşetilmemeli.

## %10 denetim önerisi

Temiz havuzdan toplam 26.123 çiftin, 20 hedef–anadil yönü ve A1–C1 seviyeleri arasında orantılı rastgele seçilmesi önerilir. İşaretli kuyrukla çakışmamalı; sabit seed ve kayıt anahtarları değerlendirmeden önce dondurulmalı. Henüz bu örneklem seçilmedi ve içerik incelemesi başlamadı. Pilotların gösterdiği işaretsiz hata riski nedeniyle örneklem faydalıdır; sonraki tüm kayıtları kapsayan API review'inin yerine geçmez.

Bu kapsam zorunlu kuyruğun yaklaşık 5,4 katı ve toplam çiftlerin yaklaşık %12'sidir. Zaman/kullanım tahmini gerçek inceleme hızı ölçülmeden kesinleştirilemez. İlk 500–1.000 kayıtla hız ve gerçek düzeltme oranı ölçülüp kalan iş tahmini güncellenmeli; küçük alan düzeltmesi, eksik içerik üretimi ve kaynak karşılık kararı aynı iş yükü sayılmamalıdır.

## Azure bütçesi

- Bu tam V8 koşusu: **$8,361128855**; 7.470 başarılı kayıtlı çağrı, 2 kayıtlı başarısız çağrı. Filtrelenmiş/ayrıştırılamamış bazı yanıtlar başarılı çağrı tablosuna girmediğinden gerçek faturalama farklı olabilir.
- Yerel `build/azure_review.db` token/fiyat kayıtlarının tüm geçmiş toplamı: **$122,87359838**.
- $200'dan aritmetik kalan: **$77,12640162**.

Bu hesap Azure portalından okunmuş kredi bakiyesi değildir. Proje dışında harcama, kayıtlanmamış/filtrelenmiş yanıtlar veya faturalama farklılıkları varsa portal bakiyesi değişebilir. Codex uygulaması kredileri bu Azure hesabına dahil değildir.

Makine kanıtı: `reports/native_full_v8_2026-10-31/workload_and_budget.json`, `azure_cost_breakdown.json`, `worker_result.json`; ham çıktı `native_work/full_v8_2026-10-31/results_luna_medium_v8/records.json`. Ham sonuç SHA256: `337840967307ab2572bb6e9b7c0317610cefe604709b3e9efa529fdc921d7157`.
