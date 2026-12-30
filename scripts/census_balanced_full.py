"""시기 비교용 확대 균형 표본(2026-12-30). 네 시기에서 같은 편수의 논설을 뽑는다. 본문 500~2,500자.
1896–1910: 전수에서 논설로 판정된 글, 신문별 균등. 1920–1930: 전수에서 논설로 판정된 동아일보 글(社說 표제가 없는 시기).
1931–1999: 동아일보 NNL의 '社說' 표제 바로 앞 기사(하루 1편). 2000–2026: 동아일보 NN의 제목 첫머리 '사설'. 1920년 이후는 연도별 균등.
날짜와 신문을 숨기고 시기를 섞어 balanced_full/P*.txt에 쓴다. 대응표 key.csv, 시드 20261231.
실행: uv run --with duckdb python -I scripts/census_balanced_full.py [시기당 편수]  (편수를 빼면 가능한 수만 센다)"""
import collections
import csv
import random
import re
import sys
from pathlib import Path
import duckdb

R = Path(__file__).resolve().parent.parent
O = R / 'data/pilot/census'
B = O / 'balanced_full'
split = lambda s: [p.strip() for p in re.split(r'(?<=[.?!])(?<!\d\.)\s+|(?<=다\.)|<NEWLINE>|\n', s) if p and p.strip()]
PER = lambda y: '1896–1910' if y <= 1910 else '1920–1940' if y <= 1940 else '1945–1987' if y <= 1987 else '1988–2026'

genre = {}
for p in (O / 'resp').glob('*.tsv'):
    for l in p.read_text().split('\n'):
        if l.startswith('D\t'):
            _, d, g = l.split('\t')
            genre[d] = g
pool = collections.defaultdict(lambda: collections.defaultdict(list))  # 시기 -> 층 -> [(출처 ID, 날짜)]
with open(O / 'aggregate_docs.csv', encoding='utf-8-sig') as f:
    for r in csv.DictReader(f):
        y = int(r['date'][:4])
        if genre[r['doc']] == '논설' and 500 <= int(r['chars']) <= 2500 and y <= 1930 and '영문' not in r['paper']:
            pool[PER(y)][r['paper'] if y <= 1910 else str(y)].append((r['doc'], r['date']))
c = duckdb.connect()
c.execute('set enable_progress_bar=false')
c.execute(f"""create table n as select article_id id, substr(cast(date as varchar),1,10) d, title, cleaned_content t from '{R}/raw/NNL.parquet'
              where press like '%동아%' and cast(date as varchar) >= '1931'""")
c.execute("""create table e as select n.* from n join (select substr(id,1,16) p, cast(substr(id,17) as int) s from n
             where regexp_matches(title,'^(社\\s*[說説]|사\\s*설)$')) l on substr(n.id,1,16)=l.p and cast(substr(n.id,17) as int)=l.s-1""")
c.execute(f"""insert into e select article_id, substr(cast(date as varchar),1,10), title, cleaned_content from '{R}/raw/NN_020.parquet'
              where regexp_matches(title,'^\\s*(\\[사설|사설[ -])') and cast(date as varchar) >= '2000'""")
body = {}
for i, d, title, t in c.execute("select id,d,title,t from e where length(t) between 500 and 2500 order by id").fetchall():
    if i not in body:
        body[i] = split((title or '') + '\n' + t)
        pool[PER(int(d[:4]))][d[:4]].append((i, d))
size = {p: sum(map(len, s.values())) for p, s in pool.items()}
print(size)
print({p: {k: len(v) for k, v in sorted(s.items())} for p, s in pool.items()})
if len(sys.argv) < 2:
    sys.exit()
N = int(sys.argv[1])
assert N <= min(size.values()) and not (B / 'key.csv').exists()
for s in ('both', 'resp'):
    (B / s).mkdir(parents=True, exist_ok=True)
random.seed(20261231)
picked = []
for per in sorted(pool):
    st = {k: random.sample(sorted(v), len(v)) for k, v in sorted(pool[per].items())}
    n = 0
    while n < N:
        for k in random.sample(sorted(st), len(st)):
            if st[k] and n < N:
                picked.append((per, k, *st[k].pop()))
                n += 1
random.shuffle(picked)
for p in O.glob('[ALMN][0-9]*.txt'):
    for l in p.read_text().split('\n'):
        if '\t' in l:
            i, t = l.split('\t', 1)
            body.setdefault('C' + i.rsplit('-', 1)[0], []).append(t)
rows, chunk, sz, m = [], [], 0, 0
for i, (per, k, src, date) in enumerate(picked, 1):
    s = body.get(src) or body['C' + src]
    s = [re.sub(r'^\s*\[?사설\]?[ :-]*', '', x) if j == 0 else x for j, x in enumerate(s)]
    pid = f'P{i:05d}'
    b = f'### {pid}\n' + ''.join(f'{pid}-{j:03d}\t' + re.sub(r'[\t\n]', ' ', x) + '\n' for j, x in enumerate(s))
    chunk.append(b)
    sz += len(b)
    rows.append([pid, src, date, per, k, sum(map(len, s)), f'P{m + 1:03d}'])
    if sz > 60000 or i == len(picked):
        m += 1
        (B / f'P{m:03d}.txt').write_text(''.join(chunk))
        chunk, sz = [], 0
with open(B / 'key.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['id', 'source', 'date', 'period', 'stratum', 'chars', 'chunk'])
    w.writerows(rows)
print('편수', len(rows), '글자', sum(r[5] for r in rows), '묶음', m, {p: sum(r[5] for r in rows if r[3] == p) // N for p in size})
