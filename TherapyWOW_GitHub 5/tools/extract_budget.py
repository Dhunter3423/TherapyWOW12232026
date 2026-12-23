#!/usr/bin/env python3
"""Builds data/budget.json from the Therapy budget workbook.

    python3 tools/extract_budget.py "2027_Therapy_Budget_Workbook_15.xlsx"

Needs openpyxl (pip install openpyxl). Reads cached values, so the workbook
must have been saved by Excel (formulas with their last calculated values).

What it takes, all at office grain (the NetSuite department), by month:
  FY2027  revenue and gross profit from the CO / TX / NV_ID / AZ 4Wall tabs;
          visits from the Regional Distribution Budget (visits per week by
          office by month) x that month's working days / 5
  FY2026  visits, revenue and gross profit from the "Data 2026 Budget" tab
          (Texas budget lines are billing locations, summed to their office)
  Map     billing location (the SLDR Client Team) -> state, office

A later workbook for another year can be added the same way: each year sits
under its own key in "years".
"""
import json, sys, datetime, os, re
import openpyxl

SRC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', 'data', 'budget.json')
wb = openpyxl.load_workbook(SRC, data_only=True, read_only=True)

STATE_TABS = {'CO 4Wall': 'CO', 'TX 4Wall': 'TX', 'NV_ID 4Wall': 'ID/NV', 'AZ 4Wall': 'AZ'}
# Map gaps: SLDR billing locations missing from the workbook's Map tab
EXTRA_MAP = {'TXTH - League City N': ('TX', 'League City')}


def num(v):
    return float(v) if isinstance(v, (int, float)) else 0.0


def ym(d):
    return d.strftime('%Y-%m') if isinstance(d, (datetime.datetime, datetime.date)) else None


# ---- map ----
bmap = {}
for r in wb['Map'].iter_rows(min_row=5, max_col=3, values_only=True):
    if r[0] and r[2]:
        bmap[r[0].strip()] = [r[1].strip(), r[2].strip()]
for k, v in EXTRA_MAP.items():
    bmap.setdefault(k, list(v))

years = {}


def put(year, office, month, field, value):
    o = years.setdefault(year, {}).setdefault(office, {})
    m = o.setdefault(month, {'v': 0.0, 'r': 0.0, 'gp': 0.0})
    m[field] += value


# ---- FY2027 revenue and GP by office from the 4Wall tabs ----
for tab, st in STATE_TABS.items():
    rows = list(wb[tab].iter_rows(values_only=True))
    months = None
    section = None
    for r in rows:
        if r[2] is not None and ym(r[2]) and months is None:
            months = [ym(c) for c in r[2:14]]
            continue
        lab = r[1]
        if not isinstance(lab, str):
            continue
        lab = lab.strip()
        if lab in ('Income', 'Cost of Sales', 'Gross Profit'):
            section = lab
            continue
        if lab.startswith('Total') or 'GP-only' in lab or lab.startswith('Gross Margin'):
            if lab.startswith('Total Gross Profit'):
                section = None
            continue
        if section in ('Income', 'Gross Profit') and months:
            field = 'r' if section == 'Income' else 'gp'
            for m, c in zip(months, r[2:14]):
                put('2027', st + '|' + lab, m, field, num(c))

# ---- FY2027 visits: Regional Distribution Budget, visits/week by office x working days / 5 ----
rdb = list(wb['Regional Distribution Budget'].iter_rows(values_only=True))
wdays = [num(c) for c in rdb[0][19:31]]
STATE_BOX = {'Colorado': 'CO', 'Texas': 'TX', 'Idaho / Nevada': 'ID/NV', 'Arizona': 'AZ'}
cur = None
for r in rdb:
    if isinstance(r[0], str) and r[0].strip() in STATE_BOX:
        cur = STATE_BOX[r[0].strip()]
        months = [ym(c) for c in r[19:31]]
        continue
    if cur and isinstance(r[4], str):
        off = r[4].strip()
        if off == 'Total':
            cur = None
            continue
        for m, c, wd in zip(months, r[19:31], wdays):
            put('2027', cur + '|' + off, m, 'v', num(c) * wd / 5.0)

# ---- FY2026 from "Data 2026 Budget" ----
FIELD = {'Visits': 'v', 'Revenue': 'r', 'Gross Profit': 'gp'}
rows = list(wb['Data 2026 Budget'].iter_rows(values_only=True))
months = None
for r in rows:
    if r[0] == 'State':
        months = [ym(c) for c in r[4:16]]
        continue
    if not months or not r[0] or r[3] not in FIELD:
        continue
    office = str(r[2] or '').strip()
    if not office or 'total' in office.lower():
        continue
    for m, c in zip(months, r[4:16]):
        put('2026', r[0].strip() + '|' + office, m, FIELD[r[3]], num(c))

# ---- tidy, check against the workbook's own totals ----
for y in years:
    for off in years[y]:
        for m in years[y][off]:
            years[y][off][m] = [round(years[y][off][m][k], 2) for k in ('v', 'r', 'gp')]

def total(y, st, i):
    return sum(v[i] for off, ms in years[y].items() if off.startswith(st + '|') for v in ms.values())

checks = {
    '2026': {'CO': (428100.77, 62928019.03, 22942376.55), 'TX': (269073, 29867081, 11653028), 'ID/NV': (16383, 2129768, 696152), 'AZ': (46914, 5582811, 1416810)},
}
for y, sts in checks.items():
    for st, exp in sts.items():
        got = tuple(round(total(y, st, i)) for i in range(3))
        ok = all(abs(g - e) <= max(2, e * 1e-6) for g, e in zip(got, exp))
        print(f'{y} {st}: visits {got[0]:,} revenue ${got[1]:,} GP ${got[2]:,}  {"ties" if ok else "DOES NOT TIE to " + str(exp)}')
for st in ('CO', 'TX', 'ID/NV', 'AZ'):
    v, r, gp = (round(total('2027', st, i)) for i in range(3))
    print(f'2027 {st}: visits {v:,} revenue ${r:,} GP ${gp:,} ({gp / r:.1%} GM)')

out = {
    'v': 1,
    'source': {'file': re.sub(r'^[0-9a-f]{8}-', '', os.path.basename(SRC)), 'extracted': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
               'note': 'Office grain, by month. FY2027 from the 4Wall tabs and the Regional Distribution Budget; FY2026 from Data 2026 Budget.'},
    'map': bmap,
    'years': years,
}
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('wrote', OUT, os.path.getsize(OUT), 'bytes;', sum(len(v) for v in years.values()), 'office-years')
