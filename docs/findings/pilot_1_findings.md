# Pilot 1 (100 lexeme) — bulgular, 2026-09-26

Prompt'lar: hepsi v1. Modeller: deepseek-flash / gpt-6-luna, hakem gpt-6-sol.

## Genel sonuçlar
- **Maliyet:** 1.555 çağrı, 0 hata, $0.32 (lexeme başına $0.0032). 10.000 lexeme için ~$32; tahminim ~$1.5 idi, yani 5 kat fazla tahmin etmişim.
- **Sense sayısı:** 96 lexeme'den 217 onaylı sense çıktı.
  - 3 lexeme uygunsuz bulundu (collins, douglas, orlando); nano'dan sense çıkmadı.
  - İnceleme kuyruğu 0.
- **Genel uyuşma %81.9, eşik %85'in altında.** Alt kalemler:

| Ölçüt | Uyuşma |
|---|---|
| keep | %90.3 |
| game_eligible | %98.6 |
| İlk denetimde geçen tanım/örnek | %92.6 |
| CEFR tam eşleşme | **%61.4** |
| TR çeviri birebir aynı | **%65.0** |

## Kök nedenler

### CEFR
- 220 oylamanın 219'unda iki model arası fark 0 ya da 1 seviye. DeepSeek sistematik olarak 1 seviye daha düşük veriyor (57'ye 27).
- Oy prompt'u kelimenin CEFR-J seviyesini çapa olarak almıyor.

### Çeviri
- Farkların çoğu eşanlamlı ya da özgüllük farkı: kıyı / nehir kıyısı, grup / müzik grubu, tavuk / tavuk eti.
- Birbirini kabul etme dahil edilince uyuşma %87.
- **Hatalı birincil seçimi:** couch → "kanape" seçildi (doğrusu "kanepe"). Sebebi "daha kısa olan birincil" kuralı.
- **Hakem sorunları:**
  - "banner reklam" gibi kötü birincil karşılık seçebiliyor.
  - Alternatif olarak açıklama yazıyor ("market alışverişinde alınan ürünler").

### Sense'ler
- 96 lexeme'nin 48'inde 3 sense var.
- Deyim/phrasal/bileşik anlamlar girmiş: bank on, match up against, food bank, of late.
- Yakın tekrar: right (noun) direction_opposite_left ile right_hand_side aynı anlam.
- Aşırı niş anlamlar: equity home_ownership, light flame_for_cigarette.

### Tanım ve örnek kalitesi
- Genel olarak iyi.

## Önerilen v2 değişiklikleri
- **senses_vote.v2:** Kelimenin kaynak CEFR seviyesi çapa olarak verilsin. Seviye tanımları ve örnek kelimeler eklensin.
- **senses_propose.v2:** Phrasal verb, deyim ve bileşik anlamlar hariç tutulsun. Yakın tekrarlar birleştirilsin. Çoğu kelime için 1–2 sense hedeflensin.
- **translate_check.v2:** Modeller hangi karşılığın daha iyi olduğunu da söylesin (`better`). "Daha kısa olan" kuralı kaldırılsın.
- **Hakem alternatifleri:** Deterministik filtre uygulansın (≤3 kelime, açıklama değil).
- **Rapor:** Tam eşleşmenin yanında "±1 seviye" ve "karşılıklı kabul" oranları da gösterilsin. Eşik ölçütü kullanıcıya soruldu.
- **Tahmin varsayımları** gerçek değerlere göre güncellensin.
