"""동아일보(NNL) 사건 창에서 빠진 논설 후보를 N077 이후 묶음으로 더한다(2026-12-30).
(가) '社說' 표제 ±3 안의 200~699자 글(처음 규칙은 700자 이상만), (나) 묶음 문서가 하루도 없는 날의 1·2면 600~8000자 글,
(다) 표제가 없는 1920·1929 창의 1면 400~899자 글. 논설 여부는 장르 판정에서 거른다. --dry 는 건수만 센다.
실행: uv run --with duckdb python -I scripts/census_add_donga.py [--dry]"""
import collections, json, re, sys
from pathlib import Path
import duckdb

R = Path(__file__).resolve().parent.parent
O = R / 'data/pilot/census'
assert not (O / 'N077.txt').exists(), '이미 만듦'
index = json.loads((O / 'index.json').read_text())
keys = {d['key'] for d in index if d['doc'][0] == 'N'}
days = {d['date'] for d in index if d['doc'][0] == 'N'}
split = lambda s: [p.strip() for p in re.split(r'(?<=[.?!])(?<!\d\.)\s+|(?<=다\.)|<NEWLINE>|\n', s) if p and p.strip()]
W = [('1920 창간', '1920-04-01', '1920-12-31'), ('1929 광주학생운동', '1929-11-05', '1930-03-31'), ('1931 만주사변', '1931-09-19', '1931-12-31'), ('1937 중일전쟁', '1937-07-08', '1937-12-31'),
     ('1945 해방', '1945-12-01', '1946-02-28'), ('1950 6·25', '1950-06-26', '1951-03-31'), ('1960 4·19', '1960-04-12', '1960-05-15'), ('1961 5·16', '1961-05-17', '1961-06-30'),
     ('1972 유신', '1972-10-18', '1972-11-30'), ('1980 5·18', '1980-05-18', '1980-06-15'), ('1987 6월 항쟁', '1987-06-08', '1987-07-05'), ('1997 외환 위기', '1997-11-18', '1997-12-31')]
c = duckdb.connect()
c.execute('set enable_progress_bar=false')
c.execute("create table n as select article_id id, substr(cast(date as varchar),1,10) date, title, cleaned_content t, cast(page_no as varchar) pg, length(cleaned_content) len from 'raw/NNL.parquet' where press like '%동아%'")
c.execute("create table lab as select substr(id,1,16) p, cast(substr(id,17) as int) s from n where regexp_matches(title,'^社\\s*[說説]$')")
docs, count = {}, collections.Counter()
for ev, lo, hi in W:
    w = f"n.date between '{lo}' and '{hi}'"
    q = [('가', f"select distinct n.id, n.date, n.title, n.t from n join lab on substr(n.id,1,16)=lab.p and abs(cast(substr(n.id,17) as int)-lab.s) between 1 and 3 where {w} and n.len between 200 and 699"),
         ('나', f"select id, date, title, t from n where {w} and pg in ('1','2') and len between 600 and 8000")]
    if ev[:4] in ('1920', '1929'):
        q.append(('다', f"select id, date, title, t from n where {w} and pg='1' and len between 400 and 899"))
    for kind, sql in q:
        for k, date, title, t in c.execute(sql).fetchall():
            if k in keys or k in docs or (kind == '나' and date in days):
                continue
            docs[k] = (date, k, ev, split((title or '') + '\n' + t))
            count[ev, kind] += 1
print(dict(count), '글자', sum(sum(map(len, d[3])) for d in docs.values()))
if '--dry' in sys.argv:
    sys.exit()
chunk, size, n = [], 0, 76
rows = sorted(docs.values())
for i, (date, k, ev, s) in enumerate(rows):
    did = f'N{90000 + i}'
    block = f'### {did} {date}\n' + ''.join(f'{did}-{j:03d}\t' + re.sub(r'[\t\n]', ' ', x) + '\n' for j, x in enumerate(s))
    chunk.append(block)
    size += len(block)
    index.append({'doc': did, 'key': k, 'date': date, 'event': ev, 'sentences': len(s), 'chars': sum(map(len, s))})
    if size > 50000 or i == len(rows) - 1:
        n += 1
        (O / f'N{n:03d}.txt').write_text(''.join(chunk))
        chunk, size = [], 0
(O / 'index.json').write_text(json.dumps(index, ensure_ascii=False))
print('문서', len(rows), '묶음 N077~N%03d' % n)
