"""다시 판정할 문서를 recheck/Z*.txt로 묶는다: 형태가 없는 500자 이상 논설, 판정 밀도가 같은 신문 중앙값의 절반 미만인 묶음의 논설(2026-12-30)."""
import csv
import re
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/census'
assert not list((O / 'recheck').glob('Z*.txt')), '이미 만듦'
LOW = {'A013', 'A015', 'L058', 'L112', 'M016', 'N012', 'N013', 'N068'}
G = [f'G{i:02d}' for i in range(1, 13)]
with open(O / 'aggregate_docs.csv', encoding='utf-8-sig') as f:
    rows = {r['doc']: r for r in csv.DictReader(f)}
zero = {d for d, r in rows.items() if not sum(int(r[g]) for g in G) and int(r['chars']) >= 500}
blocks, low = [], 0
for p in sorted(O.glob('[ALMN][0-9]*.txt')):
    for b in re.split(r'(?m)^(?=### )', p.read_text()):
        d = b.split()[1] if b else ''
        if d in rows and (d in zero or p.stem in LOW):
            blocks.append(b if b.endswith('\n') else b + '\n')
            low += d not in zero
chunk, size, n = [], 0, 0
for i, b in enumerate(blocks):
    chunk.append(b)
    size += len(b)
    if size > 50000 or i == len(blocks) - 1:
        n += 1
        (O / 'recheck' / f'Z{n:03d}.txt').write_text(''.join(chunk))
        chunk, size = [], 0
print('문서', len(blocks), '형태 0', len(zero), '저밀도 묶음', low, '글자', sum(map(len, blocks)), '묶음', n)
