"""2차 판정 검사. 실행: python3 scripts/resp_check.py [묶음 …] (없으면 전체 진행률)"""
import re
import sys
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/census'
GENRES = {'논설', '해설', '가사', '단평', '번역', '기타'}
done = 0
names = sys.argv[1:] or sorted(p.stem for p in O.glob('[ALMN][0-9]*.txt'))
for b in names:
    text = dict(l.split('\t', 1) for l in (O / f'{b}.txt').read_text().split('\n') if '\t' in l)
    docs = {i.rsplit('-', 1)[0] for i in text}
    f = O / 'resp' / f'{b}.tsv'
    rows = [l.split('\t') for l in f.read_text().split('\n') if l] if f.exists() else []
    seen, bad = set(), []
    for r in rows:
        if r[0] == 'D' and len(r) == 3 and r[1] in docs and r[2] in GENRES:
            seen.add(r[1])
        elif not (r[0] == 'R' and len(r) == 5 and r[1] in text and re.fullmatch(r'[A-H]|N:.+', r[2])
                  and (r[3] == '-' or r[3] in text[r[1]]) and r[4] in ('필자', '인용', '전언')):
            bad.append(r[:3])
    ok = seen == docs and not bad
    done += ok
    if sys.argv[1:]:
        print(b, 'OK' if ok else f'FAIL 빠진 문서 {len(docs - seen)} {sorted(docs - seen)[:5]} 형식오류 {len(bad)} {bad[:5]}')
print(f'OK {done}/{len(names)}')
