"""G04·G08 재검토 전후 비교(시기별 1만 자당). 실행: python3 scripts/recheck_effect.py P038 P039 P040"""
import collections
import csv
import sys
from pathlib import Path

B = Path(__file__).resolve().parent.parent / 'data/pilot/census/balanced_full'
key = {r['id']: r for r in csv.DictReader(open(B / 'key.csv', encoding='utf-8-sig'))}
PER = sorted({r['period'] for r in key.values()})


def count(folder, chunks):
    n, chars = collections.Counter(), collections.Counter()
    for c in chunks:
        for l in (B / folder / f'{c}.tsv').read_text().split('\n'):
            r = l.split('\t')
            if r[0] == 'D' and r[2] in ('논설', '해설'):
                chars[key[r[1]]['period']] += int(key[r[1]]['chars'])
            elif r[0] == 'G':
                n[key[r[1][:6]]['period'], r[2]] += 1
    return n, chars


done = sys.argv[1:]
new = [p.stem for p in sorted((B / 'resp').glob('P*.tsv')) if not (B / 'both_before_rule' / p.name).exists()]
rows = [('재검토 전', *count('both_before_rule', done)), ('재검토 후', *count('both', done)), ('새 규칙으로 처음 판정', *count('both', new))]
print('형태 | 구분 | ' + ' | '.join(PER))
for g in ('G04', 'G08', 'G02', 'G06'):  # G02·G06은 재검토에서 바뀌지 않아야 한다
    for name, n, ch in rows:
        print(g, name, *(f'{n[p, g] / max(1, ch[p]) * 1e4:.1f}' for p in PER), sep=' | ')
