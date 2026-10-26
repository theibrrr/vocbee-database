# Codex'in Almanca karşılık düzeltmelerinin Claude kontrolü (2026-10-26, karar 79)

Kullanıcı: "103 düzeltmeyi kontrol et". Codex 2026-10-23'te kalan EN-DE ve TR-DE karşılıklarını inceledi (karar 77). 103 düzeltmesi uygulanmıştı. Claude hepsini tek tek kontrol etti.

| | Kaldı | Geri alındı | Düzeltildi | Toplam |
|---|---|---|---|---|
| EN-DE | 25 | 21 | 6 | 52 |
| TR-DE | 24 | 18 | 9 | 51 |
| **Toplam** | **49** | **39** | **15** | **103** |

## Codex'in tipik hataları

- **Birleşik kelime ön eki kuralı.** Codex, `Küsten-`, `Bundes-`, `Lieblings-`, `Zwillings-` gibi karşılıkları "sözlük kelimesi değil" diye değiştirdi.
  - Oysa veritabanında Claude incelemesinden geçmiş 85 tane bu biçimde birincil karşılık var (cardiac `Herz-`, lunar `Mond-`). Kontroller de bu biçimi kabul ediyor.
  - Yerine yazdıkları çoğu zaman doğal değil (`küstenbezogen`, `stammesbezogen`, `paarig`, `schiebbar`) ya da anlamı kaydırıyor:
    - `sportlich` "atletik" demek, sports değil;
    - `maritim` "denizcilikle ilgili" demek, naval değil;
    - `vorübergehend` "geçici" demek, transitional değil;
    - `bevorzugt` "tercih edilen" demek, favorite değil.
- **Yanlış dil bilgisi:**
  - `Stadium` "sahte arkadaş" sayıldı; oysa Almancada evre demek, stadyum `Stadion`.
  - Almanca `Typhus` zaten typhoid demek.
  - `öde` Türkçe emir kipi sanıldı; Almanca bir sıfat (sıkıcı, ıssız).
  - `pathogen` yalnızca isim sanıldı; Almancada sıfat olarak da kullanılıyor.
- **Örnek cümleye aykırı değişiklikler:**
  - direk → `Mast` silindi, oysa örnekte bayrak direği var.
  - umursamak → `sich kümmern` yerine `etwas wichtig nehmen`.
  - çalıştırmak (bilgisayar) → `betreiben`.
  - vekil → `Vertretung` silindi; yedek öğretmen Almancada tam olarak `Vertretung`.
  - tire → gloss uzun çizgiyi (Gedankenstrich) anlatıyor, Codex `Bindestrich` yaptı.
- **Doğru buldukları:** drill `Bohrmaschine`, doorkeeper `Pförtner`, celestial, wonder (sich wundern çıkarıldı), enfeksiyon (Entzündung çıkarıldı), keramisch, eksik tireli eski değerler (`Grundschul`).

## Uygulama

- Dosyalar: `reports/claude_fixes_en_trans_de_full_recheck.jsonl` (27) ve `reports/claude_fixes_tr_trans_de_full_recheck.jsonl` (27). Hepsi kontrollerden geçti.
- Yedekler: `build/pipeline_{v2,tr}.backup_before_codex_recheck_2026-10-26.db`.
- Export: yalnızca 54 anlamın Almanca karşılıkları ve Almanca ipuçları değişti. Başka dil, tanım, örnek ya da bulmaca değişmedi; atlanan 0.

## Codex'in incelediği kapsam (gözden kaçmış olabilecekler)

- **EN-DE:** `review_work_en_de_full/` altında 30 parti, 8.945 anlam. Anahtarlar `review_work_en_de_full/keys.txt` dosyasında.
- **TR-DE:** `review_work_tr_de_full/` altında 30 parti, 8.932 anlam. Anahtarlar `review_work_tr_de_full/keys.txt` dosyasında.
- Bunlar karar 71'deki seçici incelemenin dışında kalan, iki modelin anlaştığı Almanca karşılıklar.
- Codex bu 17.877 karşılıkta yalnızca 104 öneri yaptı (%0,6). Claude'un seçici incelemesinde oran %5–13'tü. Bu kapsamda kaçırılmış hata olması muhtemel; 5 dilli DeepSeek raporunda (plan adımı 6) ya da ayrı bir Claude incelemesinde yeniden bakılmalı.
- **ES:** Codex `review_work_es` partilerinin 1–31'ini (a… – dis…, 4.784 anlam) inceledi. Veriye hiçbir şey uygulanmadı. Klasörler `build/codex_es_review_archive_2026-10-26/` altına taşındı. ES tam incelemesi Claude ile yapılacak.

## 103 kaydın tamamı

Sütunlar: Codex öncesi (2026-10-23 yedeği) → Codex'in yazdığı → şimdiki değer. Birincil karşılık önce.

### EN-DE

| Anahtar | Codex öncesi | Codex | Şimdi | Sonuç |
|---|---|---|---|---|
| `blonde:person_with_light_hair` | Blondine · Blonde | Blonde · Blondine | Blonde · Blondine | kaldı |
| `blush:facial_redness` | Erröten · Röte | Röte · Erröten | Röte · Erröten | kaldı |
| `bleed:color_run` | ausbluten · abfärben | abfärben · ausbluten | abfärben · ausbluten | kaldı |
| `brass:brass_instruments` | Blechbläser · Blechblasinstrumente | Blechblasinstrumente · Blechbläser | Blechblasinstrumente · Blechbläser | kaldı |
| `celebrity:famous_person` | Prominente · Berühmtheit · Star | Berühmtheit · Star · Prominente | Berühmtheit · Star · Prominente | kaldı |
| `celestial:of_the_sky` | himmlisch | kosmisch · astronomisch | kosmisch · astronomisch | kaldı |
| `cereal:breakfast_food` | Müsli | Frühstücksflocken · Müsli | Frühstücksflocken · Müsli | kaldı |
| `clerical:office_work` | Büro | administrativ · bürotechnisch | administrativ · bürotechnisch | kaldı |
| `civic:public_duty` | bürgerlich · staatsbürgerlich | staatsbürgerlich · bürgerlich | staatsbürgerlich · bürgerlich | kaldı |
| `coastal:relating_to_coast` | Küsten- · küstennah | küstennah · küstenbezogen | Küsten- · küstennah | geri alındı |
| `coastline:coastline` | Küste · Küstenlinie | Küstenlinie · Küste | Küstenlinie · Küste | kaldı |
| `constituent:constituent_voter` | Wähler | Wahlkreisbewohner · Wähler | Wähler | geri alındı |
| `designer:branded_expensive` | Designer- · Marken- | Designerware · Markenware | Designer- · Marken- | geri alındı |
| `doorkeeper:entrance_guard` | Türsteher · Pförtner | Pförtner · Portier | Pförtner · Portier | kaldı |
| `drill:tool_for_holes` | Bohrer · Bohrmaschine | Bohrmaschine · Bohrer | Bohrmaschine · Bohrer | kaldı |
| `escalate:refer_higher` | weiterleiten · eskalieren | eskalieren · weiterleiten | eskalieren · weiterleiten | kaldı |
| `favorite:preferred` | Lieblings- · liebste | bevorzugt · favorisiert | Lieblings- · liebste | geri alındı |
| `federal:national_government` | Bundes- | föderal · bundesstaatlich | föderal · bundesstaatlich | kaldı |
| `firefighter:person_extinguishing_fires` | Feuerwehrmann · Feuerwehrfrau | Feuerwehrkraft · Feuerwehrmann · Feuerwehrfrau | Feuerwehrmann · Feuerwehrfrau | geri alındı |
| `foster:foster_family` | Pflege | Pflegefamilie | Pflege- | düzeltildi |
| `gravitational:relating_to_gravity` | gravitativ · Gravitations- | gravitativ | gravitativ | kaldı |
| `inner:inside_part` | innere · innen liegend | inner · innenliegend | innere · innen liegend | geri alındı |
| `insane:mentally_ill` | geisteskrank | psychisch krank | psychisch krank | kaldı |
| `last:final_or_most_recent` | letzte | letzt | letzte | geri alındı |
| `mark:visible_mark_or_symbol` | Fleck | Markierung · Fleck · Zeichen | Fleck · Zeichen · Markierung | düzeltildi |
| `mass:involving_many_people` | Massen | massenhaft · groß angelegt | Massen- | geri alındı |
| `minimum:lowest_allowed` | Mindest- · minimal | minimal | Mindest- · minimal | geri alındı |
| `naval:relating_to_navy` | Marine- | maritim | Marine- | geri alındı |
| `only:sole_single` | einzige | einzig | einzig | kaldı |
| `pool:small_collection` | Pfütze · Lache | Pfütze · Lache · Lichtfleck | Pfütze · Lache · Lichtfleck | kaldı |
| `primary:most_important` | wichtigste · hauptsächlich · vorrangig | primär · vorrangig | primär · vorrangig | kaldı |
| `primary:elementary_school` | Grundschul · Primar | Grundschule · Primarschule | Grundschule · Primarschule | kaldı |
| `principal:main_most_important` | Haupt- · wichtigste | hauptsächlich · wesentlich | Haupt- · wichtigste | geri alındı |
| `rear:rear_position` | hintere · rückwärtige | rückwärtig | hintere · rückwärtige | geri alındı |
| `rental:available_for_rent` | Miet | zu vermieten | Miet- · zu vermieten | düzeltildi |
| `residential:housing_area` | Wohn- | Wohngebiet · Wohngegend | Wohn- | düzeltildi |
| `service:public_utility` | Verkehrsverbindung | öffentliche Versorgung · Verkehrsverbindung | Verkehrsverbindung | geri alındı |
| `singular:grammatical_singular` | Singular- | Singular | Singular | kaldı |
| `skilled:requiring_skill` | anspruchsvoll · fachkundig | qualifiziert · fachkundig | qualifiziert · fachkundig | kaldı |
| `sorry:expressing_sympathy` | leidtun · bedauern | leid | leidtun · bedauern | geri alındı |
| `spare:extra_available` | Ersatz · zusätzlich · reserve | zusätzlich · vorrätig | Ersatz- · zusätzlich | düzeltildi |
| `sports:related_to_sport` | Sport | sportlich | Sport- | düzeltildi |
| `spreadsheet:spreadsheet_document` | Tabelle · Tabellenkalkulation | Tabellenkalkulation · Tabellendokument | Tabelle · Tabellenkalkulation | geri alındı |
| `stage:period_or_phase` | Phase · Stadium | Phase | Phase · Stadium | geri alındı |
| `theology:study_of_religion` | Theologie · Religionswissenschaft | Theologie | Theologie | kaldı |
| `transitional:in_between_stage` | Übergangs- · vorübergehend | vorübergehend | Übergangs- · vorübergehend | geri alındı |
| `traffic:illegal_trade` | Handel | illegaler Handel · Schmuggel | illegaler Handel · Schmuggel | kaldı |
| `tribal:of_a_tribe` | Stammes- | stammesbezogen · tribal | Stammes- | geri alındı |
| `typhoid:disease` | Typhus | Bauchtyphus · Typhus abdominalis | Typhus | geri alındı |
| `underwater:below_water_surface` | Unterwasser- | unter Wasser | Unterwasser- | geri alındı |
| `wonder:ask_oneself` | sich fragen · sich wundern | sich fragen | sich fragen | kaldı |
| `western:genre_film` | Western- | im Westernstil | Western- | geri alındı |

### TR-DE

| Anahtar | Codex öncesi | Codex | Şimdi | Sonuç |
|---|---|---|---|---|
| `acil:emergency` | Notfall | notfallbezogen · für Notfälle | Notfall- | düzeltildi |
| `ait:belonging_to` | gehören | zugehörig · gehörend | gehören | geri alındı |
| `ana:main_principal` | Haupt | primär · hauptsächlich | Haupt- · hauptsächlich | düzeltildi |
| `antivirüs:antivirus_software` | Antiviren- | virenbekämpfend | Antiviren- | geri alındı |
| `asıl:main_principal` | eigentlich · hauptsächlich · wesentlich | hauptsächlich · wesentlich | eigentlich · hauptsächlich · wesentlich | geri alındı |
| `böcek:insect_bug` | Insekt · Käfer | Insekt | Insekt | kaldı |
| `can sıkıcı:boring` | langweilig · öde | langweilig | langweilig · öde | geri alındı |
| `denizaşırı:overseas` | überseeisch · Übersee- | überseeisch | überseeisch | kaldı |
| `direk:upright_pole` | Mast · Pfosten | Pfosten · Stange | Mast · Pfosten | geri alındı |
| `disk:flat_round_object` | Scheibe · Diskus | Scheibe | Scheibe | kaldı |
| `dul:widowed_person` | Witwe | verwitwete Person · Witwe · Witwer | Witwe | düzeltildi |
| `dış:foreign_external` | Außen | ausländisch · extern | Außen- · ausländisch | düzeltildi |
| `edat:grammar_preposition` | Präposition | Postposition | Postposition | kaldı |
| `enfeksiyon:infection_disease` | Infektion · Entzündung | Infektion | Infektion | kaldı |
| `esas:main_principal` | Haupt · wesentlich | hauptsächlich · primär | Haupt- · wesentlich | düzeltildi |
| `favori:preferred_favourite` | Lieblings- | bevorzugt | Lieblings- | geri alındı |
| `geçen:last_previous` | letzte · vergangene | letzt · vergangen | letzte · vergangene | geri alındı |
| `göçmen:migratory_animal` | Zug · ziehend | ziehend | Zug- · ziehend | düzeltildi |
| `gözde:favourite` | Lieblings- · bevorzugt | bevorzugt | Lieblings- · bevorzugt | geri alındı |
| `gıpta:envious_admiration` | Neid · Bewunderung | Neid | Neid · Bewunderung | geri alındı |
| `hassas:careful_precise` | präzise · genau · sorgfältig | präzise · genau | präzise · genau | kaldı |
| `has:specific_to` | eigen · typisch | eigen | eigen | kaldı |
| `ikiz:twin_double` | Zwillings- | paarig | Zwillings- | geri alındı |
| `kadın:female_attributive` | Damen · Frauen | weiblich | Damen- · Frauen- | düzeltildi |
| `kafes:grillwork` | Gitter · Gitterrost | Gitter | Gitter | kaldı |
| `kalibre:quality_level` | Kaliber · Format · Niveau | Kaliber · Niveau | Kaliber · Format · Niveau | geri alındı |
| `kirli:dishonest` | unfair · schmutzig | unredlich · schmutzig | schmutzig · unredlich | düzeltildi |
| `kimlik:identity` | Identität · Persönlichkeit | Identität | Identität | kaldı |
| `köle:slave_person` | Sklave · Leibeigener | Sklave | Sklave | kaldı |
| `nefret:hatred` | Hass · Abneigung | Hass | Hass | kaldı |
| `paragöz:greedy_for_money` | geldgierig · habgierig · geizig | geldgierig · geldgierig · habgierig | geldgierig · habgierig | kaldı |
| `paranoyak:paranoid_suspicious` | paranoid · misstrauisch | paranoid | paranoid | kaldı |
| `patojen:disease_causing_agent` | krankheitserregend · pathogen | krankheitserregend | krankheitserregend · pathogen | geri alındı |
| `perakende:retail_sale` | Einzelhandels · im Einzelhandel | im Einzelhandel | im Einzelhandel | kaldı |
| `polimer:polymer_chemical` | Polymer- | polymerisch | Polymer- | geri alındı |
| `pratisyen:practitioner_general` | praktizierend | praktischer Arzt | praktischer Arzt | kaldı |
| `pil:battery_power` | Batterie · Akku | Batterie | Batterie | kaldı |
| `servis yapmak:serve_ball_sports` | aufschlagen · servieren | aufschlagen | aufschlagen | kaldı |
| `seramik:made_of_ceramic` | Keramik · keramisch | keramisch | keramisch | kaldı |
| `sürgülü:sliding` | Schiebe- | schiebbar | Schiebe- | geri alındı |
| `tire:dash_punctuation` | Gedankenstrich | Bindestrich | Gedankenstrich | geri alındı |
| `tünaydın:good_afternoon_greeting` | guten Tag · guten Nachmittag | guten Tag | guten Tag | kaldı |
| `tepsi:baking_pan` | Backblech · Backform | Backblech | Backblech | kaldı |
| `umursamak:care_about` | sich kümmern | etwas wichtig nehmen | sich kümmern | geri alındı |
| `vekil:substitute_stand_in` | Vertretung · Stellvertreter · Ersatz | Stellvertreter | Vertretung · Stellvertreter · Ersatz | geri alındı |
| `uğur:good_luck` | Glück · Glücksbringer | Glück | Glück | kaldı |
| `yabancı:stranger_outsider` | fremd · unbekannt | Fremder · Unbekannter | Fremder · Unbekannter | kaldı |
| `yargılamak:judge_court` | verurteilen · aburteilen · richten | richten | vor Gericht stellen · richten | düzeltildi |
| `yedeklemek:back_up_copy` | sichern · backupen | sichern | sichern | kaldı |
| `çalıştırmak:operate_machine` | einschalten | betreiben · in Betrieb setzen | einschalten · starten | geri alındı |
| `ırk:animal_breed` | Rasse · Zucht | Rasse | Rasse | kaldı |

