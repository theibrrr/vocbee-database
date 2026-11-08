# API anlam paketi incelemesi — pilot (2026-11-08, karar 118)

Aynı 1.000 rastgele anlam + 10 tohum (`review_work_packets/pilot_2026-11-08/`, düzeltme öncesi
dondurulmuş paketler) Azure'da standart tier ile tarandı. Cevap anahtarı Codex'in okuması
(`reports/sense_packet_review_pilot_2026-11-08/normalized_findings.jsonl`): 11 hatalı rastgele anlam, 10 tohum.

## Kullanıcı kararı (pilot sırasında)

API yalnız **sorunlu satırları bulur**; düzeltmeyi ve son kararı Claude verir, Excel'e yazılır.
Hedef: tüm veri setinin ~%1–2'sini işaretleyip Claude'un yalnız onları okuması. Bu yüzden ölçüt
öneri isabeti değil, **duyarlılık + işaret oranı**. Sol doğrulama aşaması (planlanan P2) gereksiz kaldı.

## Sonuçlar

İşaret oranı: işaretlenen anlam / taranan ~1.050 anlam (rastgele + tohum partileri).

| Hat | Prompt | Rastgele (11) | Tohum (10) | İşaretli anlam | Oran | Pilot maliyeti (standart) |
|---|---|---:|---:|---:|---:|---:|
| Luna medium | v1 | 4 | 1 | 13 | %1,2 | $0,04 |
| Luna high | v1 | 4 | 4 | 12 | %1,1 | $0,04 |
| Luna medium | v2 | 5 | 2 | 18 | %1,7 | $0,07 |
| Sol medium | v2 | 7 | 6 | 99 | %9,4 | $1,80 |
| Luna high | v3 | 4 | 3 | 21 | %2,0 | $0,08 |
| Sol medium | v3 | 7 | 6 | 138 | %13 | ~$1,25 |
| Sol medium | **v5** | 5 | 4 | 17 | %1,6 | $0,65 |
| Luna high | **v5** | 6 | 2 | 16 | %1,5 | $0,07 |
| Luna medium | v5 | 4 | 4 | 20 | %1,9 | $0,04 |
| **Sol medium v5 ∪ Luna high v5** | v5 | **7** | **4** | 26 | **%2,5** | $0,72 |
| üçü birden (∪ Luna medium v5) | v5 | 8 | 6 | 37 | %3,5 | $0,76 |

- Luna'nın tek başına tavanı düşük (4–6/11); düşünmesi parti başına ~400–900 token, paketi hızlı geçiyor.
- Sol v2/v3 duyarlı (7/11) ama işaretlerin %75'i "kök/karşılık tanımda geçiyor" türü: v2'de 73/86 fazlalık
  kök (Jahr → jährlich), v3'te 169/174 fazlalık alan tanımda alternatif ya da sıradan kelime (evento, Topf).
  Kullanıcının ölçütü "cevabın kendisi açıkça geçiyor"; v5 bunu birincil karşılığın kelime olarak
  tekrarına daralttı, oran %13 → %1,6.
- Kaçan rastgele hatalar çoğunlukla ince tanım kapsamı: public (izleyici + hizmet kullanıcısı), brute
  (kişi "ya da hayvan"), erscheinen (yayımlamak / yayımlanmak), faire semblant TR örneği. Bunlar Codex'in de
  "bariz" sınırında saydığı hatalar.
- Yanlış alarmlar (v5 birleşiminde 15 fazlalık): Raute, etik, bon gibi zevk meselesi tanımlar, birkaç
  hayal ürünü ("TR örnek Almanca"), birkaç küçük ama gerçek tutarsızlık (sivil → Zivilisten, who → "der").
  Claude her işareti okuyacağı için oran %2–3'te kaldıkça kabul edilebilir.
- Zorunlu dil başına kontrol listesi (v2) Sol çıktısının ~%80'iydi (200 anlamda ~20k token); v3+ yalnız anahtar
  listesi, v4+ yalnız işaret (düzeltme metni yok): Sol çıktısı parti başına ~380 token.

## Promptlar (hepsi immutable)

- `sense_packet_review.v2`: okuma prosedürü + dil başına kontrol listesi + hata türü örnekleri (geben yerine Bank/ayuda).
- `v3`: kök kuralı kaldırıldı, örnekte alternatif serbest, sabit ifade için hedef metne dokunulmaz, kontrol listesi = anahtar listesi.
- `v4`: yalnız işaret (`flags`: key, fields, problem, confidence); düzeltme yok. İlk 12 partide durduruldu (v3'ün geniş sızıntı cümlesi duruyordu).
- `v5`: v4 + dar sızıntı kuralı. **Tam koşu promptu.**
- `sense_packet_verify.v1`: Luna notlarını Sol'a yargılatan ikinci aşama; araç desteği ve test var ama kullanıcının
  "yalnız tespit" kararıyla kullanılmadı.
- `azure_review.py`: prompt adına göre şema (v2 checks, v3 checked, v4+ flags, verify notes); `checked` eksiği uyarısı.

## Tam koşu tahmini (flex)

Gerçek pilot birim maliyetinden (estimate-only, parti başına 4.000 düşünme token'ı varsaydığı için Sol'u ~5 kat
fazla gösteriyor: toplam ~$101): Sol medium v5 ≈ $0,0106/çağrı standart → 3.421 parti ≈ $36 standart ≈ **$18–21 flex**;
Luna high v5 ≈ **$2 flex**. %15 tekrar payıyla **~$23–26**. Beklenen işaret: ~%2,5 ≈ 1.650 anlam (Claude okur).

Pilotun toplam API maliyeti $4,22 (kayıtlı toplam $122,87 → $127,09 / $200).
