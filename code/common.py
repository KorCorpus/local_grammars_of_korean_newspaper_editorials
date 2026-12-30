"""Shared paths, labels and loading functions."""
import collections
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA, RESULTS = ROOT / 'data', ROOT / 'results'
FORMS = dict(zip([f'G{i:02d}' for i in range(1, 13)], [
    'Evaluative assertion', 'Obligation and prohibition', 'Wish and request', 'Rhetorical question', 'Inevitability of judgement', 'Causation',
    'Hypothesis and warning', 'Concession and turn', 'Correction, addition and restriction', 'Redefinition', 'Evidence and authority', 'Focusing the issue']))
RESPONSIBILITY = dict(zip([f'R{i}' for i in range(1, 13)], [
    'Direct description of the act', 'Act in a causal clause', 'Characterisation or evaluation of the act', 'Attribution noun (fault, blame, credit)',
    'Specifying the cause or locus', 'Embedded in a noun phrase', 'Conditional or counterfactual', 'Self-inflicted outcome', 'Accusing question',
    'Denial or reassignment', 'Metaphor', 'Demand to bear responsibility'])) | {'H': 'Self-reproach'}
ARGUMENTATIVE = {'editorial', 'commentary'}  # other genres are excluded from the results


def read(name):
    """Rows of a table in data/."""
    with open(DATA / name, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def load():
    """Editorials by id, period labels, and the writer's own instances counted per editorial."""
    editorials = {r['editorial_id']: r for r in read('editorials.csv')}
    counts = collections.defaultdict(collections.Counter)
    for r in read('annotations.csv'):
        if r['speaker'] == 'writer':
            counts[r['editorial_id']][r['annotation_layer'], r['category_code'], r['is_sentence_initial_conjunction_only']] += 1
    periods = sorted({r['period'] for r in editorials.values()})
    groups = {p: sorted(i for i, r in editorials.items() if r['period'] == p and r['genre'] in ARGUMENTATIVE) for p in periods}
    return editorials, periods, groups, counts


def table(periods, rows):
    return ['| | ' + ' | '.join(periods) + ' |', '|---' * (len(periods) + 1) + '|'] + ['| ' + ' | '.join(r) + ' |' for r in rows]
