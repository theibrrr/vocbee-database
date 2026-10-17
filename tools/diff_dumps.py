"""İki dump_content.py çıktısını karşılaştırır: eklenen/silinen anlamlar ve alan bazında değişiklikler."""
import json, sys
a, b = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
print("sadece eski:", len(set(a) - set(b)), "| sadece yeni:", len(set(b) - set(a)))
for k in sorted(set(a) - set(b)): print("  -", k, a[k]["tr"][:1], "|", a[k]["d"])
for k in sorted(set(b) - set(a)): print("  +", k, b[k]["tr"][:1], "|", b[k]["d"])
from collections import Counter
cnt = Counter()
for k in sorted(set(a) & set(b)):
    for f in ("cefr", "game", "d", "e", "tr", "ga"):
        if a[k][f] != b[k][f]:
            cnt[f] += 1
            print(f"  ~ {k} [{f}] {a[k][f]!r} → {b[k][f]!r}")
print("alan değişiklikleri:", dict(cnt))
