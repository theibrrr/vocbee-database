"""Hızlı SQL: python tools/sql.py dist/content.db "SELECT ..." """
import sqlite3, sys
db = sys.argv[1]; sql = sys.argv[2]
c = sqlite3.connect(db)
cur = c.execute(sql)
cols = [d[0] for d in cur.description] if cur.description else []
print(" | ".join(cols))
for r in cur.fetchall():
    print(" | ".join("" if v is None else str(v) for v in r))
