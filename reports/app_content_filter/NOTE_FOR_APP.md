# content.db 2.3.1-dev: uygulama için not (2026-11-12, karar 120)

Yanıt: `vocbee-app/docs/content_cleanup_request.md`. Yeni ham dosya `vocbee-app/assets/db/content.db` içinde.
Yapılacaklar uygulama tarafında: `dart run tool/pack_content_db.dart`, ardından `flutter test test/data/content_schema_test.dart` ve diğer testler.

## Şema değişikliği (yalnız uygulama kopyası)

- `examples.highlight_start` ve `examples.highlight_end` atıldı. Vurgu `examples.highlights`'tan okunuyor.
- `puzzle_words.level_role` atıldı. İstekte `examples.level_role` yazıyordu ama bu sütun aslında `puzzle_words` tablosunda.
- `idx_examples_sense` ve `idx_puzzle_words_sense` indeksleri atıldı. EXPLAIN QUERY PLAN ile kontrol edildi: ilgili sorgular `sqlite_autoindex_examples_1` ve `sqlite_autoindex_puzzle_words_1` indekslerini kullanıyor.
- Kalan indeksler: `idx_senses_word`, `idx_senses_level`, `idx_puzzles_level`.
- Başka tablo ya da sütun değişmedi.

## Filtre

`vocbee-database/data/app_blocklist.csv` her yayında yalnız uygulama kopyasına uygulanıyor; ana veritabanı değişmiyor. Bu sürümde çıkanlar:

- **54 anlam.** Tecavüz/istismar, açık cinsel kelimeler (sex anlamları, porno, fuhuş, erotik, orgazm, cinsel organlar, kaba "baiser"), eroin/kokain/ecstasy ve kaba sözler (bok, Arsch, culo, cagar). Bu anlamların tanım, örnek ve çevirileri de çıktı.
- **35 kelime.** Bütün anlamları çıkan kelimeler `words` tablosundan da silindi, bonus satırları da. Bu yüzden çarkta artık geçerli kelime ya da bonus sayılmıyorlar.
  - Diğer anlamı kalan kelimeler yerinde duruyor. Örnek: "violar" ihlal anlamıyla, "baiser" öpücük anlamıyla, "sexo" cinsiyet anlamıyla.
- **1 bulmaca:** FR B2 `puzzle_id` 5041157. Izgarasında kaba "baiser" vardı; bulmaca bütünüyle çıktı.
- **"jerk" kelimesi:** Fransızca karşılıklarından "connard" ve "salaud", Fransızca örneğinden "connard" cümlesi çıktı. Karşılıkların rank'ları yeniden sıralandı; rank 1 artık "abruti".
- **Boşalan çift ya da seviye yok.**

Kalan bütün ID'ler aynı. Kullanıcının `user.db`'sinde çıkan bir `sense_id` ya da 5041157 numaralı bulmaca kayıtlıysa uygulamada karşılığı olmayacak. Bu anlamlardan yalnız biri bir bulmacada vardı; diğerleri yalnız eşleştirme havuzunda ve kelime listelerinde görünebiliyordu.

## Sürüm

- `meta.content_version` = 2.3.1-dev; `built_at` yayın zamanı.
- Yeni meta anahtarları: `source_content_version` (2.3.0-dev), `source_built_at`, `app_blocklist` (satır sayısı ve hash), `app_source`.
- `meta.counts` ve `meta.pairs` filtre sonrası sayılarla güncellendi.

## Boyut

| | Ham | gzip -9 |
|---|---:|---:|
| Önceki uygulama kopyası (2.3.0-dev) | 109,6 MB | 45,7 MB |
| Yeni (2.3.1-dev) | 102,7 MB | 43,3 MB |
