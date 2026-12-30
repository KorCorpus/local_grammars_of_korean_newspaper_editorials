"""전수 판정 검사. 실행: python3 scripts/census_check.py [묶음 …] (없으면 전체 진행률)"""
import re, sys
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/census'
done = 0
names = sys.argv[1:] or sorted(p.stem for p in O.glob('[ALMN][0-9]*.txt'))
for b in names:
    want = [l.split('\t')[0] for l in (O / f'{b}.txt').read_text().split('\n') if '\t' in l]
    f = O / f'{b}.tsv'
    rows = [l.split('\t') for l in f.read_text().split('\n') if l] if f.exists() else []
    bad = [r[0] for r in rows if len(r) != 3 or not re.fullmatch(r'-|X|((G(0[1-9]|1[0-2])|N:[^,]+)(,(G(0[1-9]|1[0-2])|N:[^,]+))*)', r[1]) or r[2] not in ('필자', '인용', '전언')]
    ok = [r[0] for r in rows] == want and not bad
    done += ok
    if sys.argv[1:]:
        miss = [w for w in want if w not in {r[0] for r in rows}]
        print(b, 'OK' if ok else f'FAIL 빠짐 {len(miss)} {miss[:5]} 형식오류 {len(bad)} {bad[:5]} 행 {len(rows)}/{len(want)}')
print(f'OK {done}/{len(names)}')
