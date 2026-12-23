#!/usr/bin/env python3
"""Merges the final FY2027 operator budget into data/budget.json.

    python3 tools/extract_budget_final.py "2027_Therapy_Internal_Budget_vFinal_Operator_Copy.xlsx"

Needs openpyxl. Keeps FY2026 and the branch -> office map already in
data/budget.json (from tools/extract_budget.py) and replaces FY2027 with:

  years["2027"]   office x month: [visits, revenue, gross profit]
                  revenue and GP from the CO / TX / NV_ID / AZ 4Wall tabs,
                  visits per month from "Visits by Market"
  detail["2027"]  states: month x {cos, sga, ebitda, clinicians, vpw}, SG&A by
                  account line, 2026 base; offices: 2026 base revenue / GP,
                  Jul-Sep 2026 and latest-4-week visits per week; summary:
                  launch / peak clinicians, visits per clinician per week
"""
import json, sys, os, re, datetime
import openpyxl

SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', 'data', 'budget.json')
wb = openpyxl.load_workbook(SRC, data_only=True, read_only=True)
TABS = {'CO 4Wall': 'CO', 'TX 4Wall': 'TX', 'NV_ID 4Wall': 'ID/NV', 'AZ 4Wall': 'AZ'}
STATE_ROWS = {'Colorado': 'CO', 'Texas': 'TX', 'Idaho / Nevada': 'ID/NV', 'Arizona': 'AZ'}


def num(v):
    return float(v) if isinstance(v, (int, float)) else 0.0


def ym(d):
    return d.strftime('%Y-%m') if hasattr(d, 'strftime') else None


budget = json.load(open(OUT))
years27, states, offices = {}, {}, {}

for tab, st in TABS.items():
    rows = list(wb[tab].iter_rows(values_only=True))
    months = next([ym(c) for c in r[2:14]] for r in rows if ym(r[2]))
    sec, after_gm = None, False
    S = states.setdefault(st, {'months': {m: {'rev': 0, 'cos': 0, 'gp': 0, 'sga': 0, 'ebitda': 0, 'clinicians': 0, 'visits': 0, 'vpw': 0} for m in months},
                               'sga_lines': [], 'base2026': {}})
    for r in rows:
        lab = r[1].strip() if isinstance(r[1], str) else r[1]
        if lab in ('Income', 'Cost of Sales', 'Gross Profit'):
            sec = lab; continue
        if not isinstance(lab, str):
            continue
        vals = [num(c) for c in r[2:14]]
        if lab.startswith('Total') and 'Income' in lab:
            S['base2026']['rev'] = num(r[15]); sec = None; continue
        if lab.startswith('Total') and 'Cost of Sales' in lab:
            for m, v in zip(months, vals): S['months'][m]['cos'] = v
            sec = None; continue
        if lab.startswith('Total Gross Profit'):
            S['base2026']['gp'] = num(r[15]); sec = None; continue
        if lab.startswith('Gross Margin %'):
            after_gm = True; continue
        if sec in ('Income', 'Gross Profit') and 'GP-only' not in lab:
            o = offices.setdefault(st + '|' + lab, {})
            key = 'rev' if sec == 'Income' else 'gp'
            o['base2026_' + key] = num(r[15])
            for m, v in zip(months, vals):
                years27.setdefault(st + '|' + lab, {}).setdefault(m, [0.0, 0.0, 0.0])[1 if key == 'rev' else 2] = v
            continue
        if after_gm:
            if lab == 'Total Expense':
                for m, v in zip(months, vals): S['months'][m]['sga'] = v
                S['base2026']['sga'] = num(r[15])
            elif lab.startswith('4 Wall EBITDA %'):
                pass
            elif lab.startswith('4 Wall EBITDA'):
                for m, v in zip(months, vals): S['months'][m]['ebitda'] = v
                S['base2026']['ebitda'] = num(r[15])
            elif lab == 'Visits per Month':
                for m, v in zip(months, vals): S['months'][m]['visits'] = v
            elif lab == 'Visits per Week':
                for m, v in zip(months, vals): S['months'][m]['vpw'] = v
            elif lab.startswith('Clinicians'):
                for m, v in zip(months, vals): S['months'][m]['clinicians'] = v
            else:
                # account lines carry a number; unnumbered lines are children of the line after them
                S['sga_lines'].append({'label': re.sub(r'^\d+\.\d+ - ', '', lab), 'account': bool(re.match(r'^\d', lab)), 'fy': round(sum(vals), 2)})
    for m in months:
        mo = S['months'][m]
        mo['rev'] = sum(years27[k][m][1] for k in years27 if k.startswith(st + '|'))
        mo['gp'] = sum(years27[k][m][2] for k in years27 if k.startswith(st + '|'))

# visits: per month by office, and run-rate columns per office
rows = list(wb['Visits by Market'].iter_rows(values_only=True))
months = next([ym(c) for c in r[2:14]] for r in rows if ym(r[2]))
block, st = None, None
for r in rows:
    lab = r[1].strip() if isinstance(r[1], str) else r[1]
    if lab in ('Visits per Week', 'Visits per Month'):
        block = lab; continue
    if lab in STATE_ROWS and not isinstance(r[2], (int, float)):
        st = STATE_ROWS[lab]; continue  # a state heading (Arizona's office row has the same name, but carries numbers)
    if not isinstance(lab, str) or lab.startswith('Total') or not st:
        continue
    k = st + '|' + lab
    if k not in years27:
        print('WARNING: visits row with no P&L office:', k); continue
    if block == 'Visits per Month':
        for m, c in zip(months, r[2:14]): years27[k][m][0] = num(c)
    else:
        o = offices[k]
        o['vpw2027'] = num(r[14])
        o['julsep'] = num(r[16]) if isinstance(r[16], (int, float)) else None
        o['latest4'] = num(r[17]) if isinstance(r[17], (int, float)) else None

# summary block: clinicians and productivity by state
summ = {}
rows = list(wb['Therapy Summary'].iter_rows(values_only=True))
hdr = None
for r in rows:
    if r[2] == 'Launch clinicians':
        hdr = [c for c in r]; continue
    if hdr and isinstance(r[1], str) and r[1].strip() in STATE_ROWS:
        summ[STATE_ROWS[r[1].strip()]] = {h: (round(v, 4) if isinstance(v, float) else v) for h, v in zip(hdr[2:], r[2:]) if h}

for k in years27:
    for m in years27[k]:
        years27[k][m] = [round(x, 2) for x in years27[k][m]]

# ---- checks against the workbook's own totals ----
summary_rows = {r[1].strip(): r for r in wb['Therapy Summary'].iter_rows(values_only=True) if isinstance(r[1], str)}
ok_all = True
for name, st in STATE_ROWS.items():
    rev = sum(v[1] for k, ms in years27.items() if k.startswith(st + '|') for v in ms.values())
    gp = sum(v[2] for k, ms in years27.items() if k.startswith(st + '|') for v in ms.values())
    vis = sum(v[0] for k, ms in years27.items() if k.startswith(st + '|') for v in ms.values())
    sm = states[st]['months']
    ebit = sum(m['ebitda'] for m in sm.values()); sga = sum(m['sga'] for m in sm.values())
    ok = abs(rev + 0 - (sum(m['rev'] for m in sm.values()))) < 1 and abs(gp - sga - ebit) < 2
    ok_all &= ok
    print(f'{st}: revenue ${rev:,.0f}  GP ${gp:,.0f} ({gp / rev:.1%})  SG&A ${sga:,.0f}  4-Wall EBITDA ${ebit:,.0f} ({ebit / rev:.1%})  visits {vis:,.0f}  '
          f'clinicians {sm["2027-01"]["clinicians"]:.0f} -> {sm["2027-12"]["clinicians"]:.0f}  {"GP - SG&A = EBITDA ties" if ok else "CHECK"}')
tr = sum(v[1] for ms in years27.values() for v in ms.values()); tg = sum(v[2] for ms in years27.values() for v in ms.values())
tv = sum(v[0] for ms in years27.values() for v in ms.values())
print(f'Total: revenue ${tr:,.0f} (workbook {num(summary_rows["Total -  Income"][14]):,.0f})  GP ${tg:,.0f} (workbook {num(summary_rows["Total Gross Profit"][14]):,.0f})  visits {tv:,.0f} (workbook {num(summary_rows["Total Visits per Month"][14]):,.0f})')

budget['years']['2027'] = years27
budget.setdefault('detail', {})['2027'] = {'states': states, 'offices': offices, 'summary': summ}
src = budget.setdefault('source', {})
src['file2027'] = re.sub(r'^[0-9a-f]{8}-', '', os.path.basename(SRC))
src['extracted2027'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
json.dump(budget, open(OUT, 'w'), separators=(',', ':'))
print('wrote', OUT, os.path.getsize(OUT), 'bytes')
