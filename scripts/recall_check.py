"""누락률 측정 파일의 형식 검사와 시기별 집계.
실행: python3 scripts/recall_check.py P041_A   (검사) / python3 scripts/recall_check.py   (집계)"""
import collections
import csv
import sys
from pathlib import Path

B = Path(__file__).resolve().parent.parent / 'data/pilot/census/balanced_full'
SCOPE = {'A': {'G01', 'G02', 'G03', 'G05', 'G07'}, 'B': {'G06', 'G09', 'G10', 'G11', 'G12'}}


def problems(text, both, edits, part):
    out = []
    left = collections.Counter(both)
    for e in edits:
        sign, _, row = e.partition('\t')
        r = row.split('\t')
        if sign not in '+-' or len(r) != 5 or r[0] != ('R' if part == 'R' else 'G') or r[1] not in text:
            out.append(f'형식: {e}')
        elif part != 'R' and r[2] not in SCOPE[part]:
            out.append(f'배정 밖의 코드: {e}')
        elif sign == '-':
            left[row] -= 1
            if left[row] < 0:
                out.append(f'원래 판정에 없는 행: {e}')
        elif not (r[3] in text[r[1]] or (part == 'R' and r[3] == '-')):
            out.append(f'그 줄에 없는 문자열: {e}')
        elif r[4] not in ('필자', '인용', '전언'):
            out.append(f'화자: {e}')
    return out


def load(name):
    c, part = name.split('_')
    lines = lambda p: [l for l in p.read_text().split('\n') if l]
    return dict(l.split('\t', 1) for l in lines(B / f'{c}.txt') if '\t' in l), lines(B / f'both/{c}.tsv'), lines(B / f'recall/{name}.tsv'), part


t = {'a': '하지 않으면'}
assert not problems(t, ['G\ta\tG01\t하지\t필자'], ['+\tG\ta\tG02\t않으면\t필자', '-\tG\ta\tG01\t하지\t필자'], 'A')
assert len(problems(t, [], ['+\tG\ta\tG02\t없음\t필자', '-\tG\ta\tG01\t하지\t필자', '+\tG\ta\tG06\t하지\t필자'], 'A')) == 3

if sys.argv[1:]:
    for name in sys.argv[1:]:
        bad = problems(*load(name))
        print(name, 'OK' if not bad else 'FAIL\n' + '\n'.join(bad[:20]))
else:
    with open(B / 'key.csv', encoding='utf-8-sig') as f:
        per = {r['id']: r['period'] for r in csv.DictReader(f)}
    P = sorted(set(per.values()))
    n = collections.Counter()
    for p in sorted((B / 'recall').glob('*.tsv')):
        text, both, edits, part = load(p.stem)
        code = lambda r: '귀속' if r[0] == 'R' else r[2]
        for row in both:
            r = row.split('\t')
            if r[0] == 'R' and part == 'R' or r[0] == 'G' and part != 'R' and r[2] in SCOPE[part]:
                n[per[r[1][:6]], code(r), '원'] += 1
        for e in edits:
            sign, _, row = e.partition('\t')
            r = row.split('\t')
            n[per[r[1][:6]], code(r), sign] += 1
    print('형태 | ' + ' | '.join(P) + '  (원래+추가-삭제, 재검토 뒤 배율)')
    for c in sorted({k[1] for k in n}):
        print(c, *(f"{n[p, c, '원']}+{n[p, c, '+']}-{n[p, c, '-']} ×{(n[p, c, '원'] + n[p, c, '+'] - n[p, c, '-']) / max(1, n[p, c, '원']):.2f}" for p in P), sep=' | ')
