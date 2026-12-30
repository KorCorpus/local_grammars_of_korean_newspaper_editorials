"""시기별 형태 출현율(해당 형태가 한 번 이상 있는 논설의 비율). 실행: python3 scripts/lg_period_stats.py"""
import json, re, collections
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/close'
docs = collections.defaultdict(set); hit = collections.defaultdict(set); ex = collections.defaultdict(list); new = collections.Counter()
for b in 'ABCDE':
    src = dict(l.split('\t', 1) for l in (O / f'p{b}.txt').read_text().split('\n') if '\t' in l)
    rows = [l.split('\t') for l in (O / f'p{b}.tsv').read_text().split('\n') if l]
    assert [r[0] for r in rows] == list(src), b
    for r in rows:
        d = r[0].split('-')[0]; docs[b].add(d)
        for c in re.findall(r'G\d\d', r[1]):
            hit[b, c].add(d)
            span = r[2].split(' / ')[0].replace('<NEWLINE>', ' ').strip() if len(r) > 2 else ''
            if len(r) > 3 and r[3] == '필자' and 8 <= len(span) <= 60: ex[b, c].append((d, span))
        if 'N:' in r[1]: new[b] += 1
names = {l.split('|')[1].strip(): l.split('|')[4].strip() for l in (O / 'CODEBOOK.md').read_text().split('\n') if l.startswith('| G')}
print('docs', {b: len(v) for b, v in docs.items()}, 'new', dict(new))
for c, n in names.items():
    print(c, n, ' '.join(f"{b}:{100*len(hit[b,c])/len(docs[b]):.0f}" for b in 'ABCDE'))
print()
for c in names:
    for b in 'ABCDE':
        xs = sorted(ex[b, c], key=lambda x: abs(len(x[1]) - 25))[:3]
        print(c, b, ' // '.join(f'{d} {s}' for d, s in xs))
