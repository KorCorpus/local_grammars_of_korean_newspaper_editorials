"""시기 비교용 균형 표본(2026-12-30). 시기마다 논설 100편, 본문 500~2,500자, 신문(1910년 이전)이나 사건(1920년 이후)별 균등 배분.
네 시기를 섞은 순서로 balanced/K*.txt에 쓰고 날짜와 신문을 숨긴다(문서번호 K001~K400, 대응표 balanced/key.csv). 난수 시드 20261230.
다시 판정한 결과가 시기 차이와 판정자 차이를 가르는 자료가 된다."""
import collections
import csv
import random
import re
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/census'
B = O / 'balanced'
assert not (B / 'key.csv').exists(), '이미 만듦'
for s in ('', 'both', 'resp'):
    (B / s).mkdir(parents=True, exist_ok=True)
random.seed(20261230)
with open(O / 'aggregate_docs.csv', encoding='utf-8-sig') as f:
    rows = [r for r in csv.DictReader(f)]
genre = {}
for p in (O / 'resp').glob('*.tsv'):
    for l in p.read_text().split('\n'):
        if l.startswith('D\t'):
            _, d, g = l.split('\t')
            genre[d] = g
strata = collections.defaultdict(lambda: collections.defaultdict(list))
for r in rows:
    if genre[r['doc']] == '논설' and 500 <= int(r['chars']) <= 2500 and '영문' not in r['paper'] and r['paper'] != '협성회회보':
        strata[r['period']][r['paper'] if r['period'].startswith('1896') else r['event']].append(r)
picked = []
for per, st in strata.items():
    pools = {k: random.sample(sorted(v, key=lambda r: r['doc']), len(v)) for k, v in st.items()}
    got = []
    while len(got) < 100:  # 층을 돌아가며 한 편씩: 작은 층이 바닥나면 나머지에 고르게 간다
        order = random.sample(sorted(pools), len(pools))
        assert any(pools.values()), per
        for k in order:
            if pools[k] and len(got) < 100:
                got.append((per, k, pools[k].pop()))
    picked += got
    print(per, '층', dict(collections.Counter(k for _, k, _ in got)), '평균 글자', sum(int(r['chars']) for *_, r in got) // 100)
random.shuffle(picked)
text = collections.defaultdict(list)
for p in O.glob('[ALMN][0-9]*.txt'):
    for l in p.read_text().split('\n'):
        if '\t' in l:
            i, t = l.split('\t', 1)
            text[i.rsplit('-', 1)[0]].append((i, t))
with open(B / 'key.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['id', 'doc', 'period', 'stratum', 'chars'])
    w.writerows([f'K{i:03d}', r['doc'], per, k, r['chars']] for i, (per, k, r) in enumerate(picked, 1))
for c in range(10):
    out = []
    for i in range(c * 40, c * 40 + 40):
        k = f'K{i + 1:03d}'
        out.append(f'### {k}\n' + ''.join(f'{k}-{old[-3:]}\t{t}\n' for old, t in text[picked[i][2]['doc']]))
    (B / f'KB{c + 1:02d}.txt').write_text(''.join(out))
    print(f'KB{c + 1:02d}', sum(map(len, out)), dict(collections.Counter(p[0] for p in picked[c * 40:c * 40 + 40])))
