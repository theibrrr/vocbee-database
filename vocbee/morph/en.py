"""English inflected forms of a lemma (for deterministic checks only):
does the example contain the lemma in some form, and does the definition
avoid it. Regular rules + a table of common irregulars."""

from __future__ import annotations

VOWELS = set("aeiou")

# base: past, past participle (space-separated alternatives with '|')
_IRREGULAR_VERBS = """
arise arose arisen; awake awoke awoken; be was|were been|am|is|are; bear bore born|borne; beat beat beaten;
become became become; begin began begun; bend bent bent; bet bet bet; bind bound bound; bite bit bitten;
bleed bled bled; blow blew blown; break broke broken; breed bred bred; bring brought brought;
build built built; burn burnt|burned burnt|burned; burst burst burst; buy bought bought; catch caught caught;
choose chose chosen; cling clung clung; come came come; cost cost cost; creep crept crept; cut cut cut;
deal dealt dealt; dig dug dug; do did done|does; draw drew drawn; dream dreamt|dreamed dreamt|dreamed;
drink drank drunk; drive drove driven; eat ate eaten; fall fell fallen; feed fed fed; feel felt felt;
fight fought fought; find found found; flee fled fled; fly flew flown|flies; forbid forbade forbidden;
forget forgot forgotten; forgive forgave forgiven; freeze froze frozen; get got got|gotten; give gave given;
go went gone|goes; grind ground ground; grow grew grown; hang hung|hanged hung|hanged; have had had|has;
hear heard heard; hide hid hidden; hit hit hit; hold held held; hurt hurt hurt; keep kept kept;
kneel knelt knelt; know knew known; lay laid laid; lead led led; lean leant|leaned leant|leaned;
leap leapt|leaped leapt|leaped; learn learnt|learned learnt|learned; leave left left; lend lent lent;
let let let; lie lay|lied lain|lied|lying; light lit|lighted lit|lighted; lose lost lost; make made made;
mean meant meant; meet met met; pay paid paid; prove proved proven|proved; put put put; quit quit quit;
read read read; ride rode ridden; ring rang rung; rise rose risen; run ran run; say said said|says;
see saw seen; seek sought sought; sell sold sold; send sent sent; set set set; sew sewed sewn;
shake shook shaken; shine shone shone; shoot shot shot; show showed shown; shrink shrank shrunk;
shut shut shut; sing sang sung; sink sank sunk; sit sat sat; sleep slept slept; slide slid slid;
speak spoke spoken; speed sped sped; spell spelt|spelled spelt|spelled; spend spent spent; spill spilt|spilled spilt|spilled;
spin spun spun; spit spat spat; split split split; spoil spoilt|spoiled spoilt|spoiled; spread spread spread;
spring sprang sprung; stand stood stood; steal stole stolen; stick stuck stuck; sting stung stung;
stink stank stunk; strike struck struck; swear swore sworn; sweep swept swept; swell swelled swollen;
swim swam swum; swing swung swung; take took taken; teach taught taught; tear tore torn; tell told told;
think thought thought; throw threw thrown; tread trod trodden; understand understood understood;
wake woke woken; wear wore worn; weave wove woven; weep wept wept; win won won; wind wound wound;
withdraw withdrew withdrawn; write wrote written
"""

_IRREGULAR_OTHER = {
    # nouns
    "man": {"men"}, "woman": {"women"}, "child": {"children"}, "person": {"people"}, "foot": {"feet"},
    "tooth": {"teeth"}, "mouse": {"mice"}, "goose": {"geese"}, "ox": {"oxen"}, "leaf": {"leaves"},
    "knife": {"knives"}, "wife": {"wives"}, "life": {"lives"}, "wolf": {"wolves"}, "half": {"halves"},
    "shelf": {"shelves"}, "thief": {"thieves"}, "loaf": {"loaves"}, "calf": {"calves"}, "self": {"selves"},
    "crisis": {"crises"}, "analysis": {"analyses"}, "criterion": {"criteria"}, "phenomenon": {"phenomena"},
    "datum": {"data"}, "medium": {"media"}, "cactus": {"cacti"}, "fungus": {"fungi"}, "radius": {"radii"},
    # adjectives / adverbs
    "good": {"better", "best"}, "well": {"better", "best"}, "bad": {"worse", "worst"},
    "badly": {"worse", "worst"}, "far": {"farther", "farthest", "further", "furthest"},
    "little": {"less", "least"}, "many": {"more", "most"}, "much": {"more", "most"},
}


def _parse_verbs() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for entry in _IRREGULAR_VERBS.replace("\n", " ").split(";"):
        parts = entry.split()
        if not parts:
            continue
        base, rest = parts[0], parts[1:]
        forms: set[str] = set()
        for p in rest:
            forms.update(p.split("|"))
        out[base] = forms
    return out


IRREGULAR_VERBS = _parse_verbs()


def _cvc(w: str) -> bool:
    """Short consonant-vowel-consonant ending that doubles (stop -> stopped)."""
    return (len(w) >= 3 and w[-1] not in VOWELS | {"w", "x", "y"} and w[-2] in VOWELS
            and w[-3] not in VOWELS and sum(ch in VOWELS for ch in w) == 1)


def plural_or_3sg(w: str) -> set[str]:
    if w.endswith(("s", "x", "z", "ch", "sh", "o")):
        return {w + "es", w + "s"}
    if w.endswith("y") and len(w) > 1 and w[-2] not in VOWELS:
        return {w[:-1] + "ies"}
    if w.endswith("f"):
        return {w + "s", w[:-1] + "ves"}
    if w.endswith("fe"):
        return {w + "s", w[:-2] + "ves"}
    return {w + "s"}


def verb_forms(w: str) -> set[str]:
    forms = set(plural_or_3sg(w))
    if w.endswith("ie"):
        forms |= {w[:-2] + "ying", w + "d"}
    elif w.endswith("ee") or w.endswith("ye") or w.endswith("oe"):
        forms |= {w + "ing", w + "d"}
    elif w.endswith("e"):
        forms |= {w[:-1] + "ing", w + "d"}
    elif w.endswith("y") and len(w) > 1 and w[-2] not in VOWELS:
        forms |= {w + "ing", w[:-1] + "ied"}
    elif w.endswith("c"):
        forms |= {w + "king", w + "ked", w + "ing", w + "ed"}
    else:
        forms |= {w + "ing", w + "ed"}
        if _cvc(w) or (len(w) > 3 and w[-1] == "l" and w[-2] in VOWELS and w[-3] not in VOWELS):
            forms |= {w + w[-1] + "ing", w + w[-1] + "ed"}
    forms |= IRREGULAR_VERBS.get(w, set())
    # prefixed irregulars (scale test: "undid" was not recognised as a form of "undo")
    for p in _VERB_PREFIXES:
        rest = w[len(p):]
        if w.startswith(p) and len(rest) >= 2 and rest in IRREGULAR_VERBS:
            forms |= {p + f for f in IRREGULAR_VERBS[rest]}
    return forms


_VERB_PREFIXES = ("under", "over", "with", "out", "mis", "fore", "un", "re", "be", "up")


def adjective_forms(w: str) -> set[str]:
    if w.endswith("e"):
        forms = {w + "r", w + "st"}
    elif w.endswith("y") and len(w) > 1 and w[-2] not in VOWELS:
        forms = {w[:-1] + "ier", w[:-1] + "iest"}
    else:
        forms = {w + "er", w + "est"}
        if _cvc(w):
            forms |= {w + w[-1] + "er", w + w[-1] + "est"}
    return forms


def forms(lemma: str, pos: str | None = None) -> set[str]:
    """All forms we accept for `lemma` (lower-case), including the lemma itself.
    POS narrows the rules; unknown POS gets the union (lenient for examples)."""
    w = lemma.lower()
    out = {w} | _IRREGULAR_OTHER.get(w, set())
    if pos in (None, "noun", "numeral"):
        out |= plural_or_3sg(w)
        out |= {w + "'s", w + "s'"}
    if pos in (None, "verb"):
        out |= verb_forms(w)
    if pos in (None, "adjective", "adverb"):
        out |= adjective_forms(w)
    return out
