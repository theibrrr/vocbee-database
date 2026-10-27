"""Workflow sonucu (review fixes + verify decisions) -> deterministik kontrolden geçmiş fixes JSONL.
Kullanım (repo kökünden): python tools/collect_review.py results.json review/entries.json fixes_ok.jsonl fixes_bad.jsonl [hedef ana_dil]
(varsayılan en tr; TR hedefi için: ... tr en)"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely.config import load_config
from wabeely.lang import load_language
from wabeely.fixes import check_fix

results = json.load(open(sys.argv[1], encoding='utf-8'))
entries = json.load(open(sys.argv[2], encoding='utf-8'))
out_ok, out_bad = sys.argv[3], sys.argv[4]
cfg = load_config(ROOT / 'config.yaml', root=ROOT)
tcode, ncode = (sys.argv[5], sys.argv[6]) if len(sys.argv) > 6 else ("en", "tr")
target = load_language(tcode); native = load_language(ncode); levels = list(cfg.cefr_levels)
ok, bad, stats = [], [], {"proposed": 0, "accept": 0, "amend": 0, "reject": 0, "unmatched": 0, "det_fail": 0}
for r in results:
    proposed = {(f["key"], f["field"]): f for f in r.get("fixes", [])}
    stats["proposed"] += len(proposed)
    seen = set()
    for d in r.get("decisions", []):
        k = (d["key"], d["field"])
        p = proposed.get(k)
        if p is None:
            stats["unmatched"] += 1; continue
        seen.add(k)
        stats[d["verdict"]] += 1
        if d["verdict"] == "reject":
            continue
        fix = dict(p)
        if d["verdict"] == "amend" or d.get("new_value"):
            fix["new_value"] = d.get("new_value", p["new_value"])
            if d.get("form_used"): fix["form_used"] = d["form_used"]
            if d.get("alternatives") is not None and (d["verdict"] == "amend" or "alternatives" in d): fix["alternatives"] = d.get("alternatives", p.get("alternatives"))
        fix["verdict"] = d["verdict"]; fix["verify_reason"] = d.get("reason", "")
        fix["source"] = "claude_review"; fix["batch"] = r["batch"]
        e = entries.get(fix["key"])
        if e is None:
            fix["problems"] = ["key not in content.db"]; bad.append(fix); stats["det_fail"] += 1; continue
        probs = check_fix(fix, {"pos": e["pos"], "grammar": None}, e["lemma"], target, native, levels)
        if probs:
            fix["problems"] = probs; bad.append(fix); stats["det_fail"] += 1
        else:
            ok.append(fix)
    for k, p in proposed.items():
        if k not in seen:
            stats["unmatched"] += 1
with open(out_ok, "w", encoding="utf-8") as f:
    for x in ok: f.write(json.dumps(x, ensure_ascii=False) + "\n")
with open(out_bad, "w", encoding="utf-8") as f:
    for x in bad: f.write(json.dumps(x, ensure_ascii=False) + "\n")
print(stats, "ok:", len(ok), "bad:", len(bad))
