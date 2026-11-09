"""Replace/add decision lines keyed by (N, field). usage: patchdec.py T < lines"""
import sys
from pathlib import Path
P = Path(r'C:/Users/ibrahim/Desktop/projects/msi_git/vocbee/vocbee-database/reports/api_sense_review_2026-11-08/decisions')/f'{sys.argv[1]}.txt'
lines = P.read_text(encoding='utf-8').splitlines()
def ident(l):
    p = l.split('|'); return (p[0], p[2] if p[1] == 'fix' else '')
for new in sys.stdin.read().splitlines():
    if not new.strip(): continue
    if new.startswith('DEL '):
        n, f = new[4:].split('|'); lines = [l for l in lines if ident(l) != (n, f)]; continue
    idx = [i for i, l in enumerate(lines) if ident(l) == ident(new)]
    if idx: lines[idx[0]] = new
    else:
        n = new.split('|')[0]; pos = max((i for i, l in enumerate(lines) if l.split('|')[0] == n), default=len(lines) - 1)
        lines.insert(pos + 1, new)
P.write_text('\n'.join(lines) + '\n', encoding='utf-8')
