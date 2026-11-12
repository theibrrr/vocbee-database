"""Uygunsuz içerik ADAY taraması (ücretsiz: kelime listesi + metin taraması; hiçbir şeyi değiştirmez).

    python tools/app_content_scan.py [dist/content.db] [reports/app_content_filter/candidates.xlsx]

Kelimenin kendisini (lemma), tanımları, örnekleri ve çevirileri beş dilde tarar. Her eşleşme bir satır: dil, word_id,
lemma, sense_id, cefr, pos, kategori, nerede, metin, etkilenen puzzle_id'ler, öneri (çıkar / kalsın / sor).
Terimler `ASK` kümesindeyse ya da bağlama göre değişebiliyorsa öneri "sor"dur. Onaylananlar data/app_blocklist.csv'ye
elle (ya da --to-blocklist ile) taşınır; filtre tools/publish_to_app.py içinde uygulanır.
"""
import re, sqlite3, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATS = {1: "cinsel şiddet/istismar", 2: "açık cinsel içerik", 3: "ağır küfür/hakaret/slur", "3h": "hafif küfür",
        4: "sert uyuşturucu", 5: "intihar/kendine zarar", 6: "şiddet (örnek/tanım)"}

# term: '*' at the end = any ending; '?' = ambiguous (öneri "sor"); '^' = only the word itself (lemma);
# '~' = lemma + examples (not definitions/translations). Category 6 is examples only. Lowercase; '_' = space.
TERMS = {
 "en": {
  1: "rape raped rapes rapist* raping molest* paedophil* pedophil* incest* ~?abuse* sexual_assault* sexually_assault* sexual_abuse sexually_abused child_abuse* sex_trafficking ~?grope* ~?harass*",
  2: "^?sex sexual_intercourse ^?intercourse orgasm* erection* penis* vagina* clitoris testicle* genital* porn* prostitut* whore* slut* hooker* brothel* masturbat* ejaculat* ~?condom* horny erotic* ~?nude ~?nudity boob* tits titties ?dick ^?cock blowjob* sperm* ^?semen pubic foreplay ~?lust* ~?arous* ~?sexy stripper* ~?strip_club* kinky ~?seduc* ^?sexual* ^?breast* ^?nipple* ^?bra ^?bras ~?pimp ~?pimps ~?pimping ^?lingerie ^?virgin* ^?naked",
  3: "fuck* shit* bitch* bastard* asshole* arsehole* cunt* motherf* nigger* nigga* faggot* fag fags dyke* retard* spastic* kike* chink* spic wetback* tranny* gook* twat* wanker* bollocks ~?prick ~?ass ~?arse ~?homo ^?queer ^?gypsy* ^?gipsy*",
  "3h": "~damn* ~crap* ~?piss* ~?bloody ~?hell ~idiot* ~stupid* ~moron* ~jerk* ~dumb* ~?sucks ~?screw_you",
  4: "cocaine heroin meth methamphetamine* ^?crack ^?ecstasy lsd opium ^?opioid* crystal_meth ^?smack junkie* ~?overdos* ~?cannabis ~?marijuana ^?weed ~?hashish fentanyl ^?morphine amphetamine* ^?narcotic* ^?dealer* ~?drug_addict* ~?snort*",
  5: "suicid* kill_himself kill_herself kill_themselves kill_myself kill_yourself killed_himself killed_herself killed_themselves hang_himself hanged_himself hanged_herself self-harm* ?cut_himself ?cut_herself slit_*wrists",
  6: "?murder* ?stabb* ?strangl* ?behead* ?tortur* ?massacr* ?shot_dead ?slaughter*",
 },
 "tr": {
  1: "tecavüz* ırzına* cinsel_saldırı* cinsel_istismar* ~?istismar* ~?taciz* pedofil* ensest* ~?sapık*",
  2: "seks seksi* seksüel* sekse sekste seksin* seks_işçi* ^?cinsel* cinsel_ilişki* cinsel_organ* penis penisi* penisin* vajina* ereksiyon* orgazm* porno* fahişe* orospu* genelev* mastürbasyon* ~?prezervatif* ~?kondom* erotik* ^?meme ^?memeler* sperm* sikiş* yarak* taşak* pezevenk* kerhane* ~?şehvet* ~?azgın* ^?çıplak* ^?bakire* ^?sutyen*",
  3: "siktir* sikim* sikerim* amına* amk amcık* piç piçi piçler* kahpe* ibne* göt götü götün götünü yavşak* puşt* şerefsiz* gavat* ~?zenci* ^?çingene* ~?kıro* ~?gerizekalı*",
  "3h": "~lanet* ~kahrolası* ~salak* ~aptal* ~dangalak* ~ahmak* ~hıyar ~?budala*",
  4: "kokain* eroin* metamfetamin* ^?esrar ~?esrar_iç* ^?uyuşturucu* ^?afyon* bonzai ^?ecstasy lsd ^?morfin* torbacı* esrarkeş* keş eroinman* ~?aşırı_doz* ~?kafayı_bul*",
  5: "intihar* kendini_öldür* kendini_as* kendini_astı* bileklerini_kes* kendine_zarar*",
  6: "?cinayet* ?bıçakla* ?boğarak ?boğdu* ?işkence* ?katliam* ?kafasını_kes*",
 },
 "de": {
  1: "vergewaltig* ~?missbrauch* sexuell*_missbr* pädophil* inzest* kinderschänder* sexuelle_belästigung* ~?belästig*",
  2: "^?sex geschlechtsverkehr* orgasm* erektion* penis* vagina* ^?scheide hoden genitali* geschlechtsteil* porno* prostitu* hure huren nutte* bordell* ^?puff masturb* ~?kondom* erotisch* sperma* ^?schwanz* titten ^?busen* ficken fickt gefickt ~?geil* zuhälter* stripper* ^?sexuell* ^?brust* ^?nackt* ^?jungfrau* ^?bh",
  3: "scheiß* scheiss* arschloch* ~?arsch fotze* wichser* schlampe* hurensohn* ~?bastard* neger* schwuchtel* kanake* spast* ^?zigeuner* mongo ~?behindert*",
  "3h": "~?mist ~verdammt* ~idiot* ~blöd* ~dumm* ~depp* ~trottel* ~?verflucht*",
  4: "kokain* heroin* crystal_meth meth methamphetamin* ^?ecstasy lsd opium ^?morphium ^?rauschgift* junkie* fixer ~?haschisch* ~?cannabis ~?marihuana kiffer* kiffen ^?dealer* ~?überdosis*",
  5: "selbstmord* suizid* freitod* selbstverletz* pulsadern* bracht*_sich_um sich_umzubringen sich_umbringen erhängt*_sich sich_erhäng*",
  6: "?ermord* ?mord ?morde ?erstoch* ?erwürg* ?erdrossel* ?folter* ?massaker* ?erschoss*",
 },
 "es": {
  1: "~?violación* ~?violar* ~?violó violador* ~?violada* ~?violado abuso_sexual abusos_sexuales ~?abus* pederast* pedófil* incest* acoso_sexual ~?acoso*",
  2: "^?sexo* ^?sexual* coito relaciones_sexuales orgasm* erección* pene penes vagina* testícul* genital* porno* prostitu* ramera* burdel* masturb* ~?condón* ~?preservativo* erótic* esperma ^?semen polla* follar folla follan follaron follamos follando cachond* tetas ^?chulo* proxeneta* ~?seducir* ^?pecho* ^?desnud* ^?virgen* ^?sujetador*",
  3: "mierda* joder jodid* coño* puta putas puto hijo_de_puta cabrón* cabrona* gilipollas pendej* ~?culo* carajo ^?hostia* maricón* marica* negrata* sudaca* ^?gitano* mongólic* subnormal*",
  "3h": "~maldit* ~imbécil* ~idiota* ~estúpid* ~tonto ~tonta ~tontos ~tontas ~?bobo*",
  4: "cocaína* ^?heroína* metanfetamina* ^?éxtasis lsd opio ^?morfina ^?porro* ~?marihuana* ~?hachís yonqui* sobredosis esnif* ~?drogadict* ^?narcotrafic* cocainómano*",
  5: "suicid* quitarse_la_vida se_quitó_la_vida ?se_mató ahorc* cortarse_las_venas autolesi*",
  6: "?asesin* ?apuñal* ?estrangul* ?tortur* ?masacre* ?matanza* ?degoll*",
 },
 "fr": {
  1: "~?viol ~?viols ~?violer* ~?violé* violeur* agression*_sexuelle* abus_sexuel* ~?abus pédophil* incest* attouchement* harcèlement_sexuel ~?harcel*",
  2: "^?sexe* ^?sexuel* rapport*_sexuel* orgasm* érection* pénis vagin* testicul* génital* porno* prostitu* pute* salope salopes ^?bordel* masturb* ~?préservatif* ^?capote* érotique* sperme ~?bite ~?bites couille* ^?chatte* ^?baiser nichon* ^?sein ^?seins proxénète* ^?maquereau* ^?nu ^?vierge* ^?soutien-gorge*",
  3: "merde* putain* connard* connasse* ~?con ~?conne enculé* bâtard* niqu* foutre ~?foutu* chier ~?pédé* tapette* nègre* bougnoul* youpin* gogol* ^?gitan*",
  "3h": "~?zut ~débile* ~crétin* ~idiot* ~imbécile* ~stupide* ~?abruti*",
  4: "cocaïne* ^?héroïne* méthamphétamine* ^?ecstasy lsd opium ^?morphine ~?cannabis ~?haschisch ^?joint junkie* ^?toxicomane* overdose* surdose* ^?dealer* sniff* ~?drogué*",
  5: "suicid* se_suicider ?se_tuer s'est_pendu* se_pendre s'ouvrir_les_veines automutil*",
  6: "?assassin* ?meurtre* ?poignard* ?étrangl* ?tortur* ?massacr* ?égorg*",
 },
}


def compile_terms():
    out = {}
    for lang, cats in TERMS.items():
        rules = []
        for cat, words in cats.items():
            for w in words.split():
                flags = ""
                while w[0] in "?^~":
                    flags += w[0]
                    w = w[1:]
                scope = "lemma" if "^" in flags else "lemma+examples" if "~" in flags else "examples" if cat == 6 else "all"
                star = w.endswith("*")
                body = re.escape(w.rstrip("*")).replace("_", r"\s+").replace(r"\*", r"\w*")
                # no '-' before: 'pique-nique' is not 'nique'; case is folded by low(), not by re.I (re.I makes i ~ ı)
                pat = r"(?<![\w-])" + body + (r"\w*" if star else r"(?![\w])")
                rules.append((cat, w, "?" in flags, scope, re.compile(pat, re.U)))
        out[lang] = rules
    return out

def low(text, lang):
    if lang == "tr":
        text = text.replace("İ", "i").replace("I", "ı")
    return text.lower()


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "content.db"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "reports" / "app_content_filter" / "candidates.xlsx"
    rules = compile_terms()
    c = sqlite3.connect(f"file:{src.as_posix()}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    senses = {r["sense_id"]: dict(r) for r in c.execute(
        "SELECT s.sense_id, s.word_id, s.cefr, s.pos, w.lang, w.lemma, w.play_form FROM senses s JOIN words w USING(word_id)")}
    puzzles = defaultdict(list)
    for r in c.execute("SELECT puzzle_id, sense_id FROM puzzle_words ORDER BY puzzle_id"):
        puzzles[r[1]].append(r[0])
    tdef = {(r[0], r[1]): r[2] for r in c.execute("SELECT sense_id, lang, text FROM definitions")}

    hits = []   # (sense_id, cat, term, ask, where, text_lang, text, row_key)
    def scan(sid, where, lang, text, key):
        t = low(text, lang)
        seen = set()
        kind = where.split("-")[0]
        for cat, term, ask, scope, rx in rules[lang]:
            if scope == "lemma" and kind != "kelime" or scope == "lemma+examples" and kind not in ("kelime", "örnek") \
                    or scope == "examples" and kind != "örnek":
                continue
            if (cat, term) in seen or not rx.search(t):
                continue
            seen.add((cat, term))
            hits.append((sid, cat, term, ask, where, lang, text, key))
    lemma_by_word = {}
    for sid, s in senses.items():
        if s["word_id"] not in lemma_by_word:
            lemma_by_word[s["word_id"]] = s
            scan(sid, "kelime", s["lang"], s["lemma"], ("word", s["word_id"]))
    for r in c.execute("SELECT sense_id, lang, text FROM definitions"):
        scan(r[0], f"tanım-{r[1]}", r[1], r[2], ("definition", r[0], r[1]))
    for r in c.execute("SELECT example_id, sense_id, lang, text FROM examples"):
        scan(r[1], f"örnek-{r[2]}", r[2], r[3], ("example", r[0]))
    for r in c.execute("SELECT sense_id, native_lang, rank, text FROM translations"):
        scan(r[0], f"çeviri-{r[1]}", r[1], r[3], ("translation", r[0], r[1], r[2]))

    # word-level hits apply to every sense of the word
    rows = []
    word_senses = defaultdict(list)
    for sid, s in senses.items():
        word_senses[s["word_id"]].append(sid)
    for sid, cat, term, ask, where, tl, text, key in hits:
        targets = word_senses[key[1]] if key[0] == "word" else [sid]
        for t in targets:
            s = senses[t]
            own = s["lang"] == tl and re.search(rf"(?<!\w){re.escape(low(s['lemma'], tl))}", low(text, tl))
            rows.append(dict(lang=s["lang"], word_id=s["word_id"], lemma=s["lemma"], sense_id=t, cefr=s["cefr"],
                             pos=s["pos"], category=CATS[cat], cat=cat, term=term, where=where,
                             text=text if key[0] != "word" else f"{s['lemma']} — {tdef.get((t, s['lang']), '')}",
                             puzzles=",".join(map(str, puzzles.get(t, []))), ask=ask, own=bool(own), key=key))
    print(len(rows), "rows")
    import json
    out.parent.mkdir(parents=True, exist_ok=True)
    (out.parent / "raw_hits.json").write_text(json.dumps(rows, ensure_ascii=False, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
