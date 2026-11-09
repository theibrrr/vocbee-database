"""Decision workbook: every flagged sense with decision + every field change."""
import json, importlib.util
from pathlib import Path
from collections import defaultdict, Counter
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(r'C:/Users/ibrahim/Desktop/projects/msi_git/vocbee/vocbee-database')
R = ROOT/'reports/api_sense_review_2026-11-08'
spec = importlib.util.spec_from_file_location('fl', Path(__file__).parent/'flaglist.py'); fl = importlib.util.module_from_spec(spec); spec.loader.exec_module(fl)
LANGS = ['en', 'de', 'tr', 'es', 'fr']
SRC = {'S': 'Sol', 'L': 'Luna', 'G': 'Almanca tarama'}
FIELD_TR = {'definition': 'hedef tanım', 'example': 'hedef örnek'}
def fname(f):
    if f in FIELD_TR: return FIELD_TR[f]
    kind, lang = f.rsplit('_', 1)
    return {'translation': 'karşılık', 'definition': 'tanım', 'example': 'örnek', 'native_ok': 'onay'}[kind] + ' ' + lang

wb = Workbook(); ws0 = wb.active; ws0.title = 'Özet'
ws0.append(['Hedef dil', 'Taranan anlam', 'İşaretli anlam', 'Düzeltilen anlam', 'Değişmeyen (yanlış alarm / kapsam dışı)', 'Değişen alan', 'Oran (düzeltilen / taranan)'])
head = Font(bold=True); fillfix = PatternFill('solid', fgColor='FCE4D6'); fillno = PatternFill('solid', fgColor='E2EFDA')
allrows = []
totals = Counter()
for t in LANGS:
    e = json.load(open(fl.W/t/'entries.json', encoding='utf-8'))
    flags = fl.flags(t); keys = [k for k in e if k in flags]
    dec = defaultdict(list)
    for line in open(R/'decisions'/f'{t}.txt', encoding='utf-8'):
        if line.strip():
            p = line.rstrip('\n').split('|'); dec[keys[int(p[0])]].append(p)
    rows = [json.loads(l) for l in open(R/f'claude_api_review_{t}.jsonl', encoding='utf-8')]
    changes = defaultdict(list)
    for r in rows:
        if r['field'].startswith('native_ok_'): continue
        changes[r['key']].append(r)
    ws = wb.create_sheet(f'{t.upper()} işaretler')
    ws.append(['#', 'Anlam', 'Tür', 'CEFR', 'Hedef tanım', 'Hedef örnek', 'İşaretleyen', 'Model gerekçesi', 'Karar', 'Claude gerekçesi', 'Değişen alanlar'])
    fixed = 0; nfields = 0
    for i, k in enumerate(keys):
        v = e[k]; fls = flags[k]
        who = ', '.join(sorted({SRC[x[0]] for x in fls}))
        why = '\n'.join(f'[{SRC[x[0]]}] {x[1]}: {x[3]}' for x in fls)
        ch = changes.get(k, [])
        decision = 'Düzeltildi' if ch else 'Değişmedi'
        reasons = '; '.join(sorted({p[-1] for p in dec[k]}))
        ws.append([i, k, v['pos'], v['cefr'], v['definition'], v['example'], who, why, decision, reasons,
                   ', '.join(fname(c['field']) for c in ch)])
        ws.cell(ws.max_row, 9).fill = fillfix if ch else fillno
        if ch: fixed += 1; nfields += len(ch)
        for c in ch:
            alts = (' / ' + ' / '.join(c['alternatives'])) if c['alternatives'] else ''
            allrows.append([t, k, fname(c['field']), c['old_value'], c['new_value'] + alts, c['reason']])
    scanned = sum(b['senses'] for b in json.load(open(fl.W/t/'index.json', encoding='utf-8')))
    ws0.append([t.upper(), scanned, len(keys), fixed, len(keys) - fixed, nfields, f'{100*fixed/scanned:.2f}%'])
    totals.update(scanned=scanned, flagged=len(keys), fixed=fixed, fields=nfields)
one = [json.loads(l) for l in open(R/'claude_1pct_followup.jsonl', encoding='utf-8') if '"je:ever_at_any_time"' not in l]
one_keys = {(r['target'], r['key']) for r in one}
for r in one:
    if not r['field'].startswith('native_ok_'):
        allrows.append([r['target'], r['key'], fname(r['field']), r['old_value'], r['new_value'], r['reason'] + ' (karar 116 %1 incelemesinden)'])
ws0.append(['TOPLAM', totals['scanned'], totals['flagged'], totals['fixed'], totals['flagged'] - totals['fixed'], totals['fields'],
            f"{100*totals['fixed']/totals['scanned']:.2f}%"])
ws0.append([])
ws0.append(['Ek: karar 116 %1 incelemesinden kalan öneriler', '', '', len(one_keys), '', sum(1 for r in one if not r['field'].startswith('native_ok_'))])
ws0.append([])
ws0.append(['Not: "Değişmedi" satırları yanlış alarm, zevk meselesi ya da kapsam dışı (türetilmiş biçim, açıklama karşılık, sözcük türü) olanlardır. Gerekçe her satırda yazılı.'])
ws0.append(['Veritabanına henüz hiçbir şey yazılmadı. Bütün düzeltmeler kopya veritabanında doğrulamadan geçti (666 anlam hazır, 0 red).'])
wsC = wb.create_sheet('Değişiklikler', 1)
wsC.append(['Hedef', 'Anlam', 'Alan', 'Eski', 'Yeni', 'Gerekçe'])
for r in allrows: wsC.append(r)
for ws in wb.worksheets:
    for c in ws[1]: c.font = head
    ws.freeze_panes = 'A2'
    for col in ws.columns:
        L = get_column_letter(col[0].column)
        width = min(60, max(10, max(len(str(c.value or '')) for c in col[:200]) + 2))
        ws.column_dimensions[L].width = width
        for c in col[1:]:
            c.alignment = Alignment(wrap_text=True, vertical='top')
out = R/'karar_tablosu_api_inceleme.xlsx'
wb.save(out)
print(out, dict(totals), 'changes', len(allrows))
