"""How many instances the first reading missed, by period, from a second reading of 28 batches. Writes results/second_reading_ratios.md. Run: python3 code/compute_second_reading_ratios.py
Ratio: instances after the second reading divided by instances in the first reading (all speakers)."""
import collections

from common import FORMS, RESULTS, read, table

period = {r['editorial_id']: r['period'] for r in read('editorials.csv')}
periods = sorted(set(period.values()))
scope = {(r['editorial_id'], c) for r in read('second_reading_scope.csv') for c in r['categories_reread'].split()}
label = lambda r: 'responsibility' if r['annotation_layer'] == 'responsibility' else r['category_code']
n = collections.Counter()
for r in read('annotations.csv'):
    if (r['editorial_id'], label(r)) in scope:
        n[period[r['editorial_id']], label(r), 'first'] += 1
for r in read('second_reading_changes.csv'):
    n[period[r['editorial_id']], label(r), r['change']] += 1
rows = []
for c in sorted({k[1] for k in n}):
    cells = [f'{c} {FORMS[c]}' if c in FORMS else 'Responsibility attribution']
    for p in periods:
        a, b, d = (n[p, c, k] for k in ('first', 'added', 'removed'))
        cells.append(f'{a} + {b} − {d} (×{(a + b - d) / max(1, a):.2f})')
    rows.append(cells)
md = ['# Second reading', '', f"First reading + added − removed (ratio). {len({i for i, _ in scope})} editorials. Both readings are by the LLM.", '', *table(periods, rows), '']
RESULTS.mkdir(exist_ok=True)
(RESULTS / 'second_reading_ratios.md').write_text('\n'.join(md))
print('\n'.join(md))
