# Claude incelemesi: TR hedef (A1–C1) + EN 1.1.0 sonrası anlamlar — 2026-10-18

Karar 66. Yöntem: `docs/pipeline_guide.md` §8, Claude Code alt ajanlarıyla. Ayrıntılı talimatlar `tools/review/AGENT_REVIEW.md`, `AGENT_VERIFY.md` ve `AGENT_QUEUE.md` dosyalarında; kurallar `RULES_tr.md` ve `RULES.md` dosyalarında.

## Kapsam

| Hedef | Ne | Anlam | Parti |
|---|---|---|---|
| TR (ana dil EN) | A1–C1'in tamamı | 12.502 | 84 |
| TR inceleme kuyruğu | içerik/çeviri/anlam, modeller + hakem çözemedi | 232 | 2 |
| EN (ana dil TR) | 1.1.0'da olmayan her anlam (1.479 C1 + yeni kelimelerin 1.015 A1–B2 anlamı) | 2.494 | 17 |
| EN inceleme kuyruğu | | 4 | elle |

Her partide iki ajan çalıştı:
1. İnceleyici partinin tamamını okudu.
2. Şüpheci doğrulayıcı aynı partiyi baştan sona yeniden okuyup her öneriye accept, amend ya da reject dedi.

Her düzeltme `check_fix` ile kontrol edildi ve `apply-fixes` ile uygulandı.

## Sonuç

| | Önerilen | Kabul | Düzeltilerek | Red | Uygulanan |
|---|---|---|---|---|---|
| TR | 1.651 | 1.577 | 50 | 23 | 1.626 (+1 elle) |
| EN | 265 | 249 | 12 | 4 | 261 |

Bir öneri doğrulanmadığı için dışarıda kaldı.

Uygulanan düzeltmelerin alana göre dağılımı:

| Alan | TR | EN |
|---|---|---|
| Örnek | 478 | 61 |
| Anlam silme | 407 | 42 |
| Tanım | 386 | 24 |
| Çeviri | 293 | 133 |
| CEFR | 60 | 1 |
| game_eligible | 3 | – |

Ciddiyet: TR'de 827 hata + 800 iyileştirme, EN'de 75 hata + 186 iyileştirme.

**Düzeltme oranı:** TR'de anlamların yaklaşık %13'ü, EN'de yaklaşık %10'u düzeltildi. Bunlar 1.0 EN incelemesindeki %11'e yakın oranlar. TR'de anlam silme oranı daha yüksek, çünkü aday listesi sıklıktan geliyor.

**TR'de sık görülen hatalar:**
- Başka kelimeye ait anlam: ajanda = gündem, bomba = pompa, zımba = zımba teli, kurs = kur.
- Türkçe harfleri düşmüş madde başı: afis, akis, kopek, yasamak, sinir (sınır anlamında), sure.
- Sözlükte madde başı olmayan çekimli biçim: afallamış, mevkii, yarısı, şeyler.
- İngilizce kelime: moment, stop, toy, step, ring.
- Yanlış yazım: akordiyon (doğrusu akordeon).
- Örnek cümle kelimenin başka bir anlamını gösteriyor.
- Tanımda aynı kelime ailesinden bir sözcük geçiyor.

**Kuyruk** (export'a girmeyen 232 TR kaydı): 135 kabul, 35 düzeltme, 60 silme, 2 red. EN kuyruğunda 4 kayıt elle çözüldü: founder ve serving anlamları silindi, slack için örnek yeniden yazıldı, fling kabul edildi.

## İnceleme sırasında düzeltilen kod (testli)

- `morph/tr.py`:
  - Türemiş fiillerde zeyrek kökü geri verdiği için çekimli biçim tanınmıyordu (adlandırdı → ad, adlanmak). Artık analizdeki her kök lemmanın gövdesinin öneki olduğunda kabul ediliyor.
  - Bu kontrol önce gövdelerden en kısasını seçiyordu (`min(..., key=len)`). Eşit uzunlukta gövdelerde (ihtiyaç / ihtiyac) sonuç küme sırasına, yani hash tohumuna bağlıydı; artık tüm gövdeler deneniyor.
  - zeyrek thread-safe değil: analizöre kilit eklendi ve başarısız analizler artık önbelleğe yazılmıyor.
- `checks.tokens`: `"İ".lower()`, harfin üstüne ayrı bir nokta işareti ekliyor; bu yüzden cümle başında büyük İ ile yazılan kelimeler (İsabet) eşleşmiyordu.
- `fixes.check_fix`:
  - Örnek cümle uzunluğu hedef dilden alınıyor (TR 4–10).
  - Analizörün kaçırdığı biçimler için form_used'a geri dönülüyor (kaşıkla, evladını, ihtiyacım olacak).
  - Bağlaçlarda kelimenin iki kez geçmesine izin veriliyor (ha … ha).
- `hints.word_spans`: çok kelimeli lemmalarda form_used geri dönüşü eklendi (aynı fikirde olmadık, uygun olur).
- `llm/schemas.py`: senses_vote onarımında yanlış yazılmış anahtar düzeltiliyor (cef → cefr).

## Maliyet ve süre

- Pipeline API maliyeti değişmedi; inceleme Claude kullanım limitinden harcandı.
- Yaklaşık 205 ajan çalıştırması yapıldı; her biri ~85 bin token.
- Bir 5 saatlik limit penceresine 17–40 ajan sığdı; iş toplam 4 pencere sürdü.
- Her limit kesintisinde sonuç dosyaları eksiksiz kaldı. `merge_agent_results.py` eksik incelemeleri ve doğrulamaları listeliyor.

## Export sonrası (content.db 2.0.0-dev)

| Hedef | Kelime | Anlam | A1 | A2 | B1 | B2 | C1 | Bulmaca |
|---|---|---|---|---|---|---|---|---|
| EN | 8.182 | 13.567 | 1.101 | 2.171 | 4.036 | 4.811 | 1.448 | 1.227 |
| TR | 9.209 | 12.263 | 1.298 | 3.044 | 3.588 | 3.320 | 1.013 | 1.614 |

**Bulmacalar:**
- EN: dondurulmuş A1–B2'nin 1.175'i yazıldı, 7'si kelimesi düştüğü için atlandı. Üstüne 52 yeni C1 bulmacası eklendi.
- TR: A1 134, A2 426, B1 606, B2 399, C1 49.
- Her iki dilde de C1 bulmacası az. C1 kelimeleri uzun ve çarka daha az uyuyor.
