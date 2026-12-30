"""균형 표본 400편의 두 판정(KB, KC) 일치도. 실행: python3 scripts/reliability_check.py
줄 단위 유무의 F1과 카파, 글 단위 1만 자당 빈도의 시기별 값과 두 판정의 차이를 낸다. 짝이 모두 있는 묶음만 쓴다. 필자 발화만 센다."""
import collections
import csv
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/census'
B = O / 'balanced'
CODES = [f'G{i:02d}' for i in range(1, 13)]
with open(B / 'key.csv', encoding='utf-8-sig') as f:
    key = {r['id']: r for r in csv.DictReader(f)}
PER = sorted({r['period'] for r in key.values()})


def load(b):
    form, resp = {}, collections.defaultdict(list)
    for l in (B / f'{b}.tsv').read_text().split('\n'):
        if l:
            i, c, who = l.split('\t')
            form[i] = [] if c in '-X' or who != '필자' else c.split(',')
    for l in (B / 'resp' / f'{b}.tsv').read_text().split('\n'):
        r = l.split('\t')
        if r[0] == 'R' and r[4] == '필자':
            resp[r[1]].append(r[2].removeprefix('N:'))
    return form, resp


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    pa, pb = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')


assert abs(kappa([(1, 1), (0, 0), (1, 0), (0, 1)])) < 1e-9 and kappa([(1, 1), (0, 0)]) == 1
A, C, RA, RC = {}, {}, {}, {}
done = [n for n in (f'{i:02d}' for i in range(1, 11)) if all((B / 'resp' / f'{x}{n}.tsv').exists() for x in ('KB', 'KC'))]
for n in done:
    f, r = load('KB' + n); A.update(f); RA.update(r)
    f, r = load('KC' + n); C.update(f); RC.update(r)
assert A.keys() == C.keys()
chars = collections.Counter()
for i in A:
    chars[key[i[:4]]['period']] += 0
docs = {i[:4] for i in A}
for d in docs:
    chars[key[d]['period']] += int(key[d]['chars'])
print('짝이 있는 묶음', done, '문서', len(docs), '줄', len(A))
print('형태 | F1 | 카파 | ' + ' | '.join(PER) + ' (1만 자당 KB/KC)')
for c in CODES + ['귀속']:
    a = {i: (len(RA.get(i, [])) if c == '귀속' else A[i].count(c)) for i in A}
    b = {i: (len(RC.get(i, [])) if c == '귀속' else C[i].count(c)) for i in A}
    tp = sum(bool(a[i]) and bool(b[i]) for i in A)
    f1 = 2 * tp / max(1, sum(map(bool, a.values())) + sum(map(bool, b.values())))
    cells = []
    for p in PER:
        ids = [i for i in A if key[i[:4]]['period'] == p]
        cells.append('/'.join(f'{sum(x[i] for i in ids) / max(1, chars[p]) * 1e4:.1f}' for x in (a, b)))
    print(c, f'{f1:.2f}', f'{kappa([(bool(a[i]), bool(b[i])) for i in A]):.2f}', *cells, sep=' | ')
print('귀속 유형 구성(KB/KC 건수)', {t: (sum(v.count(t) for v in RA.values()), sum(v.count(t) for v in RC.values()))
                         for t in ['R%d' % i for i in range(1, 13)] + ['H']})
both = [(set(RA[i]), set(RC[i])) for i in A if RA.get(i) and RC.get(i)]
print('둘 다 귀속으로 본 줄', len(both), '유형이 하나라도 같은 비율 %.2f' % (sum(bool(x & y) for x, y in both) / max(1, len(both))))

# 시기별 1만 자당 빈도(두 판정의 평균)와 글 단위 부트스트랩 95% 구간
import random
random.seed(20261230)
per_doc = collections.defaultdict(collections.Counter)
for i in A:
    for x, r in ((A, RA), (C, RC)):
        for c in x[i]:
            per_doc[i[:4]][c] += .5
        per_doc[i[:4]]['귀속'] += len(r.get(i, [])) / 2
        for k in r.get(i, []):
            per_doc[i[:4]]['유형 ' + k] += .5
groups = {p: sorted(d for d in docs if key[d]['period'] == p) for p in PER}
boot = {p: [random.choices(g, k=len(g)) for _ in range(1000)] for p, g in groups.items()}
print('\n시기별 편수', {p: len(g) for p, g in groups.items()})
print('형태 | ' + ' | '.join(PER))
for c in CODES + ['귀속'] + [f'유형 R{i}' for i in range(1, 13)]:
    f = lambda ds: sum(per_doc[d][c] for d in ds) / sum(int(key[d]['chars']) for d in ds) * 1e4
    cells = []
    for p in PER:
        b = sorted(map(f, boot[p]))
        cells.append(f'{f(groups[p]):.1f} [{b[25]:.1f}, {b[974]:.1f}]')
    print(c, *cells, sep=' | ')
