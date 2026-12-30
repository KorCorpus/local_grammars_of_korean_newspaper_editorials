"""Instances per 10,000 characters by period, with 95% bootstrap intervals over editorials. Writes results/period_frequencies.md. Run: python3 code/compute_period_frequencies.py
Only the writer's voice is counted. G08 instances that consist of a sentence-initial conjunction alone are left out."""
import random

from common import FORMS, RESPONSIBILITY, RESULTS, load, table

editorials, periods, groups, counts = load()
random.seed(20261230)
boot = {p: [random.choices(g, k=len(g)) for _ in range(1000)] for p, g in groups.items()}


def row(name, match):
    n = {i: sum(k for key, k in counts[i].items() if match(*key)) for g in groups.values() for i in g}
    f = lambda ids: sum(n[i] for i in ids) / sum(int(editorials[i]['character_count']) for i in ids) * 1e4
    cells = [name]
    for p in periods:
        b = sorted(map(f, boot[p]))
        cells.append(f'{f(groups[p]):.1f} [{b[25]:.1f}, {b[974]:.1f}]')
    return cells


md = ['# Frequencies by period', '', 'Instances per 10,000 characters. LLM annotation, before human review. Omissions are not corrected.', '', '## Forms', '',
      *table(periods, [['Editorials', *(f'{len(groups[p]):,}' for p in periods)],
                       *(row(f'{c} {v}', lambda layer, code, conj, c=c: layer == 'form' and code == c and conj == '0') for c, v in FORMS.items()),
                       row('Responsibility attribution, all types', lambda layer, code, conj: layer == 'responsibility')]), '',
      '## Types of responsibility attribution', '',
      *table(periods, [row(f'{c} {v}', lambda layer, code, conj, c=c: layer == 'responsibility' and code == c) for c, v in RESPONSIBILITY.items()]), '']
RESULTS.mkdir(exist_ok=True)
(RESULTS / 'period_frequencies.md').write_text('\n'.join(md))
print('\n'.join(md))
