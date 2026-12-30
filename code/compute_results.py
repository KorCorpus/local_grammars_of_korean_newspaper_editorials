"""Check the tables in data/ and compute the results by period. Writes results/results.md. Run: python3 code/compute_results.py
Only the writer's voice in editorials and commentaries is counted. Intervals: 95% bootstrap over editorials."""
import collections
import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORMS = dict(zip([f'G{i:02d}' for i in range(1, 13)], [
    'Evaluative assertion', 'Obligation and prohibition', 'Wish and request', 'Rhetorical question', 'Inevitability of judgement', 'Causation',
    'Hypothesis and warning', 'Concession and turn', 'Correction, addition and restriction', 'Redefinition', 'Evidence and authority', 'Focusing the issue']))
TYPES = dict(zip([*(f'R{i}' for i in range(1, 13)), 'H'], [
    'Direct description of the act', 'Act in a causal clause', 'Characterisation or evaluation of the act', 'Attribution noun', 'Specifying the cause or locus',
    'Embedded in a noun phrase', 'Conditional or counterfactual', 'Self-inflicted outcome', 'Accusing question', 'Denial or reassignment', 'Metaphor',
    'Demand to bear responsibility', 'Self-reproach']))


def read(name):
    with open(ROOT / 'data' / name, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


editorials = {r['editorial_id']: r for r in read('editorials.csv')}
periods = sorted({r['period'] for r in editorials.values()})
assert len(editorials) == 12576 and all(sum(r['period'] == p for r in editorials.values()) == 3144 for p in periods)
n = {i: collections.Counter() for i in editorials}  # editorial -> code -> instances
for r in read('annotations.csv'):
    i, code, form = r['editorial_id'], r['category_code'], r['annotation_layer'] == 'form'
    assert r['sentence_id'].startswith(i + '-') and r['speaker'] in ('writer', 'quoted', 'reported'), r
    assert code in (FORMS if form else TYPES) or code.startswith('other:'), r
    assert r['marker_or_target_text'] or not form, r
    if r['speaker'] != 'writer' or form and code not in FORMS:
        continue
    n[i][code] += 1
    n[i]['all'] += 1
    n[i]['responsibility'] += not form
    n[i]['conjunction'] += r['is_sentence_initial_conjunction_only'] == '1'

groups = {p: sorted(i for i, r in editorials.items() if r['period'] == p and r['genre'] in ('editorial', 'commentary')) for p in periods}
random.seed(20261230)
boot = {p: [random.choices(g, k=len(g)) for _ in range(1000)] for p, g in groups.items()}
length = {i: int(r['character_count']) for i, r in editorials.items()}


def table(statistic):
    rows = [*((f'{c} {v}', c) for c, v in FORMS.items()), ('Responsibility attribution, all types', 'responsibility'), *((f'{c} {v}', c) for c, v in TYPES.items())]
    out = ['| | ' + ' | '.join(periods) + ' |', '|---' * (len(periods) + 1) + '|']
    for name, code in rows:
        f = statistic(code)
        cells = []
        for p in periods:
            b = sorted(map(f, boot[p]))
            cells.append(f'{f(groups[p]):.1f} [{b[25]:.1f}, {b[974]:.1f}]')
        out.append(f'| {name} | ' + ' | '.join(cells) + ' |')
    return out


def ratio(top, bottom, scale):
    return lambda ids: scale * sum(map(top.__getitem__, ids)) / sum(map(bottom.__getitem__, ids))


total = {i: c['all'] for i, c in n.items()}
share = lambda code: ratio({i: c[code] for i, c in n.items()}, total, 100)
occurrence = lambda code: ratio({i: c[code] > 0 for i, c in n.items()}, dict.fromkeys(n, 1), 100)
frequency = lambda code: ratio({i: c[code] - (c['conjunction'] if code == 'G08' else 0) for i, c in n.items()}, length, 1e4)
md = ['# Results by period', '', 'LLM annotation, before human review. Omissions are not corrected.', '',
      'Editorials analysed: ' + ', '.join(f'{len(groups[p]):,} ({p})' for p in periods), '',
      '## Share of all annotated instances (%)', '', *table(share), '',
      '## Editorials with at least one instance (%)', '', *table(occurrence), '',
      '## Instances per 10,000 characters', '', 'G08 instances that are only a sentence-initial conjunction are left out here.', '', *table(frequency), '']
(ROOT / 'results').mkdir(exist_ok=True)
(ROOT / 'results/results.md').write_text('\n'.join(md))
