"""Estimate how many instances one reading misses, from the second reading of 28 batches (995 editorials). Run: python3 code/compute_omissions.py WORK
WORK also holds recall/P*_A.tsv (G01 G02 G03 G05 G07), P*_B.tsv (G06 G09 G10 G11 G12) and P*_R.tsv (responsibility): rows to add (+) or remove (-)."""
import collections
import csv
import sys
from pathlib import Path

WORK = Path(sys.argv[1])
SCOPE = {'A': {'G01', 'G02', 'G03', 'G05', 'G07'}, 'B': {'G06', 'G09', 'G10', 'G11', 'G12'}}
lines = lambda p: [l for l in p.read_text().split('\n') if l]
with open(WORK / 'key.csv', encoding='utf-8-sig') as f:
    period = {r['id']: r['period'] for r in csv.DictReader(f)}
n = collections.Counter()


def count(row, change):
    r = row.split('\t')
    n[period[r[1][:6]], 'Responsibility' if r[0] == 'R' else r[2], change] += 1


for p in sorted((WORK / 'recall').glob('*.tsv')):
    batch, part = p.stem.split('_')
    for row in lines(WORK / f'both/{batch}.tsv'):
        r = row.split('\t')
        if r[0] == 'R' and part == 'R' or r[0] == 'G' and part != 'R' and r[2] in SCOPE[part]:
            count(row, 'first')
    for edit in lines(p):
        change, _, row = edit.partition('\t')
        count(row, change)
periods = sorted(set(period.values()))
print('| First reading + added - removed (ratio) | ' + ' | '.join(periods) + ' |')
print('|---' * (len(periods) + 1) + '|')
for c in sorted({k[1] for k in n}):
    cells = []
    for p in periods:
        a, b, d = (n[p, c, k] for k in ('first', '+', '-'))
        cells.append(f'{a} + {b} - {d} (×{(a + b - d) / a:.2f})')
    print(f'| {c} | ' + ' | '.join(cells) + ' |')
