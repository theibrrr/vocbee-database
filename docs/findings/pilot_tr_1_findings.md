# TR hedef pilot 1 — 2026-10-17

`python -m wabeely --target tr run --pilot --yes` (kullanıcı onayı). 90 kelime: `data/pilot/pilot_words_tr.txt`, seviye başına 18 (karar 63). Prompt'lar: `senses_propose.v6`, `senses_vote.v5`, `content_*.v4`, `translate.v4`, `translate_check.v5` (karar 62). Ana diller en/de/es/fr.

Öncesinde `smoke` çalıştı. Komut `translate.v2`'den beri eksik olan `example` / `other_senses` değişkenleri yüzünden çağrı yapmadan durdu; düzeltildi. Maliyet $0,00024.

## Sonuç

| Ölçü | Değer |
|---|---|
| Maliyet | **$0,2154** (DeepSeek $0,073, OpenAI $0,123, hakem $0,019). Tahmin $0,66 idi. Kelime başına $0,0024 → 10.000 kelimede ~$24 |
| Çağrı / hata | 2.086 / 0 |
| Anlam | 138 onaylı anlam, 89 kelime (1 kelime uygunsuz). Kelime başına 1,55 (EN pilot 3: 2,28) |
| Genel uyuşma | **%92,6** (eşik %85, GEÇTİ) |
| CEFR ±1 / game / keep | %94,1 / %96,6 / %81,3 |
| İçerik ilk denetim | %81,2 (EN v3 ölçek testi: %91,7) |
| Çeviri karşılıklı kabul | en %97,1 · de %96,4 · es %97,1 · fr %100 |
| Çeviri karar kaynağı | uyuşma %83, çapraz kontrol %12, hakem %5 |
| İnceleme kuyruğu | 3 (content 2, translation 1) |

İlk denetim oranı EN'den düşük. Bunun sebebi bir arıza değil; denetim gerçek sorunları yakalıyor:
- 20 doğallık / dilbilgisi (baharın → baharda, "dazlak kafasına");
- 9 kelime ailesi (dolgun ~ dolmak, elektrik ~ elektronik);
- 6 yanlış anlamı tanımlayan tanım.

Deterministik geri bildirimin en sık sebepleri:
- kelime örnekte yok;
- fiil tanımı -mak/-mek ile bitmiyor;
- kelime örnekte iki kez geçiyor.

## Elle kontrol (50 rastgele anlam, `reports/check_50_senses_tr.csv`)

**45/50 doğru (%90)**. EN pilot 5'te 47/50 idi. Hatalar:

| # | Kelime | Sorun | Kaynak |
|---|---|---|---|
| 10 | birgün | lemma yanlış yazılmış, doğrusu "bir gün" (denetim de söyledi) | aday listesi |
| 13 | empoze | TDK'de "empoze etmek"; tek başına sıfat değil | aday listesi |
| 31 | görüş | "randevu/buluşma" anlamı "görüşme"ye ait; örnek doğal değil | anlam oylaması |
| 36 | gelmek | "uymak" anlamının örneği yanlış: "sana çok iyi geliyor" sağlık anlamında | içerik denetimi kaçırdı |
| 48 | yoz | "soysuzlaşmış, bozulmuş" yerine "kaba/görgüsüz" verilmiş | anlam gloss'u |

Küçük notlar (doğru sayıldı):
- nefes almak: EN birincil "to inhale" yerine "to breathe" daha iyi.
- bağışlamak: FR "donner" yerine "faire un don" daha iyi.
- buzlanmak: FR "verglacer" nadir.
- Birkaç tanım ve örnekte küçük üslup sorunu.

Türkçe morfoloji beklendiği gibi çalıştı:
- yüzümü, geldim, yardım ettim örnekte bulundu;
- fiil tanımları -mak/-mek ile bitiyor;
- vurgu aralıkları kayıtlı.

## Öneriler (kullanıcı kararı)

1. **Aday listesi (API yok):**
   - TR'de bitişik yazılmış ama Tatoeba'da ayrı yazılan ifadeler ayrı yazımla alınsın (birgün → bir gün).
   - Derlemde ≥ %80 "etmek/olmak" ile geçen kelimeler bileşik fiil olarak alınsın (empoze → empoze etmek). ES'teki -se kuralına benzer.
2. **`senses_vote.v6` (yeni prompt sürümü):** "anlam, kelimeden türemiş başka bir kelimeye aitse tutma (görüş ~ görüşme)" kuralı ve TR örneği. Pilot listesinde olmayan bir kelime seçilmeli.
3. **Geri kalanlar** (gelmek örneği, yoz gloss'u): tam çalıştırmadan sonraki Claude incelemesinde düzeltilir (EN'deki gibi).
4. Bu değişikliklerden sonra TR pilot 2 (`run --target tr --pilot --redo`, ~$0,2), sonra DE/ES/FR pilotları (~$0,2 × 3).
