"""Permanent ID registry — data/id_registry.tsv (kind, key, id).

content.db uses these IDs, and the app's user.db (progress) refers to them, so
an ID is assigned once and never changes or gets reused, even when the
pipeline database is rebuilt. The file is plain text so it can be committed and
diffed.

Natural keys:
  word     <lang>:<lemma>                      en:bank
  sense    <lang>:<lemma>:<sense_key>          en:bank:money_institution
  concept  <concept_key>                       en.bank.money_institution
  example  <lang>:<lemma>:<sense_key>#<rank>   en:bank:money_institution#1

Caveat before the first public release: a sense's ID follows its sense_key. If
a --redo produces different sense_keys, the new senses get new IDs and the old
ones simply stop being exported. After release, published senses are retired,
never deleted (to be handled when the release process is written)."""

from __future__ import annotations

import os
from pathlib import Path

KINDS = ("word", "sense", "concept", "example")
HEADER = "kind\tkey\tid"


class IdRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.ids: dict[tuple[str, str], int] = {}
        self.next: dict[str, int] = {k: 1 for k in KINDS}
        self.new = 0
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines()[1:]:
                if not line.strip():
                    continue
                kind, key, sid = line.split("\t")
                i = int(sid)
                self.ids[(kind, key)] = i
                self.next[kind] = max(self.next.get(kind, 1), i + 1)

    def get(self, kind: str, key: str) -> int:
        if kind not in KINDS:
            raise ValueError(f"unknown id kind {kind!r}")
        k = (kind, key)
        if k not in self.ids:
            self.ids[k] = self.next[kind]
            self.next[kind] += 1
            self.new += 1
        return self.ids[k]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rows = sorted(self.ids.items(), key=lambda kv: (KINDS.index(kv[0][0]), kv[1]))
        tmp = self.path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(HEADER + "\n")
            for (kind, key), i in rows:
                f.write(f"{kind}\t{key}\t{i}\n")
        os.replace(tmp, self.path)
