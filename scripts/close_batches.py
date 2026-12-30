"""정독용 배치: 사건 기간 사설 전수를 문장 단위로 나눈다. 실행: uv run --with duckdb python -I scripts/close_batches.py"""
import re
from pathlib import Path
import duckdb

O = Path(__file__).resolve().parent.parent / 'data/pilot/close'
c = duckdb.connect()
ED = r"regexp_matches(title,'^\s*(\[사설|사설[ -])')"
rows = []
for lo, hi, kw in (('2025-05-01', '2026-10-20', '조희대'), ('2024-12-04', '2025-04-30', '계엄')):
    rows += c.execute(f"""select article_id, substr(date,1,10) d, title, cleaned_content from 'raw/NN_020.parquet'
        where {ED} and substr(date,1,10) between '{lo}' and '{hi}' and title||cleaned_content like '%{kw}%' order by d desc, article_id""").fetchall()
seen, docs = set(), []
for k, d, t, x in rows:
    if k in seen: continue
    seen.add(k)
    s = [p.strip() for p in re.split(r'(?<=[.?!])(?<!\d\.)\s+|<NEWLINE>|\n', t + '\n' + x) if p.strip()]
    docs.append(f'### {k} {d}\n' + ''.join(f'{k[-7:]}-{i:02d}\t{p}\n' for i, p in enumerate(s)))
size, n, buf = 0, 1, []
for doc in docs:
    if size + len(doc) > 62000 and buf:
        (O / f'm{n:02d}.txt').write_text(''.join(buf)); n, buf, size = n + 1, [], 0
    buf.append(doc); size += len(doc)
(O / f'm{n:02d}.txt').write_text(''.join(buf))
ids = [l.split('\t')[0] for f in O.glob('m*.txt') for l in f.read_text().split('\n') if '\t' in l]
assert len(ids) == len(set(ids))
print(len(docs), 'editorials', len(ids), 'sentences', n, 'batches', sum(map(len, docs)), 'chars')
