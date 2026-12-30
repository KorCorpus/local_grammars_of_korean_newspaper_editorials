"""Share of each category (%) by period, with 95% bootstrap intervals over editorials. Writes results/period_shares.md. Run: python3 code/compute_period_shares.py
Share: the category's part of all annotated instances in the writer's voice. Occurrence: editorials with at least one instance."""
import random

from common import RESULTS, load, table

editorials, periods, groups, counts = load()
ROWS = {'Rhetorical question (G04)': ['G04'], 'Obligation and prohibition (G02)': ['G02'], 'Wish and request (G03)': ['G03'], 'Evaluative assertion (G01)': ['G01'], 'Redefinition (G10)': ['G10'],
        'Causation (G06)': ['G06'], 'Responsibility attribution': None, 'Direct description of the act (R1)': ['R1'], 'Characterisation or evaluation (R3)': ['R3']}
FORM = [f'G{i:02d}' for i in range(1, 13)]
n = {}
for i in editorials:
    c = n[i] = {'all': 0, None: 0}
    for (layer, code, _), k in counts[i].items():
        if layer == 'form' and code not in FORM:
            continue
        c[code] = c.get(code, 0) + k
        c['all'] += k
        c[None] += k if layer == 'responsibility' else 0
random.seed(20261230)
boot = {p: [random.choices(g, k=len(g)) for _ in range(1000)] for p, g in groups.items()}
get = lambda i, codes: n[i][None] if codes is None else sum(n[i].get(c, 0) for c in codes)
share = lambda ids, codes: 100 * sum(get(i, codes) for i in ids) / sum(n[i]['all'] for i in ids)
occurrence = lambda ids, codes: 100 * sum(get(i, codes) > 0 for i in ids) / len(ids)
md = ['# Shares by period', '', 'LLM annotation, before human review. Omissions are not corrected.', '']
for title, f in (('Share of all annotated instances (%)', share), ('Editorials with at least one instance (%)', occurrence)):
    rows = []
    for name, codes in ROWS.items():
        cells = [name]
        for p in periods:
            b = sorted(f(ids, codes) for ids in boot[p])
            cells.append(f'{f(groups[p], codes):.1f} [{b[25]:.1f}, {b[974]:.1f}]')
        rows.append(cells)
    md += [f'## {title}', '', *table(periods, rows), '']
RESULTS.mkdir(exist_ok=True)
(RESULTS / 'period_shares.md').write_text('\n'.join(md))
print('\n'.join(md))
