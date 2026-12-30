"""확대 균형 표본의 시기별 비율(%). 실행: python3 scripts/balanced_share.py → reports/balanced_share_v0.1.md
구성비: 필자 발화의 전체 주석 사례(형태 G01~G12와 책임 귀속)에서 차지하는 비율. 출현율: 그 형태가 한 번 이상 나타난 논설의 비율.
95% 구간은 글 단위 부트스트랩 1,000회. 검사를 통과한 묶음의 논설·해설만 쓴다."""
import collections
import csv
import random
from pathlib import Path

R = Path(__file__).resolve().parent.parent
B = R / 'data/pilot/census/balanced_full'
key = {r['id']: r for r in csv.DictReader(open(B / 'key.csv', encoding='utf-8-sig'))}
PER = sorted({r['period'] for r in key.values()})
n, genre, chunks = collections.defaultdict(collections.Counter), {}, 0
for p in sorted((B / 'resp').glob('P*.tsv')):
    chunks += 1
    for l in (B / 'both' / p.name).read_text().split('\n'):
        r = l.split('\t')
        if r[0] == 'D':
            genre[r[1]] = r[2]
        elif r[0] == 'G' and r[4] == '필자' and r[2].startswith('G'):
            n[r[1][:6]][r[2]] += 1
            n[r[1][:6]]['전체'] += 1
        elif r[0] == 'R' and r[4] == '필자':
            n[r[1][:6]]['귀속'] += 1
            n[r[1][:6]][r[2].removeprefix('N:')] += 1
            n[r[1][:6]]['전체'] += 1
G = {p: sorted(d for d, g in genre.items() if g in ('논설', '해설') and key[d]['period'] == p) for p in PER}
random.seed(20261230)
boot = {p: [random.choices(g, k=len(g)) for _ in range(1000)] for p, g in G.items()}
ROW = {'반문': ['G04'], '당위와 금지': ['G02'], '요망과 요청': ['G03'], '평가의 단정': ['G01'], '평가의 재규정': ['G10'], '인과': ['G06'], '책임 귀속': ['귀속'], '행위 직접 서술(R1)': ['R1'], '규정과 평가(R3)': ['R3']}
share = lambda ds, cs: 100 * sum(n[d][c] for d in ds for c in cs) / sum(n[d]['전체'] for d in ds)
pres = lambda ds, cs: 100 * sum(any(n[d][c] for c in cs) for d in ds) / len(ds)
assert abs(sum(share(G[PER[0]], [c]) for c in [f'G{i:02d}' for i in range(1, 13)] + ['귀속']) - 100) < 1e-6
md = ['# 확대 균형 표본의 시기별 비율 v0.1', '', f'끝난 묶음 {chunks}/348. 모형의 판정이며 사람의 검토 전이다. 누락률은 보정하지 않았다.', '']
for title, f in (('구성비: 전체 주석 사례에서 차지하는 비율(%)', share), ('출현율: 한 번 이상 나타난 논설의 비율(%)', pres)):
    md += [f'## {title}', '', '| 구분 | ' + ' | '.join(PER) + ' |', '|---' * 5 + '|']
    for k, cs in ROW.items():
        cell = []
        for p in PER:
            b = sorted(f(x, cs) for x in boot[p])
            cell.append(f'{f(G[p], cs):.1f} [{b[25]:.1f}, {b[974]:.1f}]')
        md.append(f'| {k} | ' + ' | '.join(cell) + ' |')
    md.append('')
(R / 'reports/balanced_share_v0.1.md').write_text('\n'.join(md))
print('\n'.join(md))
