"""전수 정독 대상: 근대 논설 전부, 사건 시기의 NNL 논설 후보 전부, 사건 시기의 NN 동아 사설 전부를 문장으로 나눠 약 5만 자 묶음으로 저장.
실행: uv run --with duckdb --with pandas python -I scripts/census_chunks.py
NNL 은 '社說' 표시 ±3 안의 긴 기사(1920년대 일부는 1면)이므로 논설이 아닌 것이 섞인다(판정자가 거른다)."""
import json, re
from pathlib import Path
import duckdb, pandas as pd

R = Path(__file__).resolve().parent.parent
O = R / 'data/pilot/census'
O.mkdir(exist_ok=True)
assert not list(O.glob('*.tsv')), '판정이 이미 있음: 묶음을 다시 만들지 않는다'
c = duckdb.connect(); c.execute('set enable_progress_bar=false')
split = lambda s: [p.strip() for p in re.split(r'(?<=[.?!])(?<!\d\.)\s+|(?<=다\.)|<NEWLINE>|\n', s) if p and p.strip()]
docs = []  # (시기, key, date, event, lines)

u = pd.read_csv(R / 'data/newspaper/units.csv', dtype=str)
d = pd.read_csv(R / 'data/newspaper/documents.csv', dtype=str)[['doc_id', 'date']]
u = u[(u.is_primary == 'True') & u.section.fillna('').str.strip().isin(['논설', '론셜'])].drop(columns=[x for x in ('date',) if x in u.columns]).merge(d, on='doc_id')
u['no'] = u.unit_no.astype(int)
u = u.sort_values(['date', 'doc_id', 'no'])
for k, x in u.groupby('doc_id', sort=False):
    docs.append(('A', k, x.date.iloc[0], '근대', [t for t in x.text.dropna() if t.strip()]))

c.execute("create table n as select article_id id, date, title, cleaned_content t, page_no from 'raw/NNL.parquet' where press like '%동아%'")
c.execute("create table lab as select substr(id,1,16) p, cast(substr(id,17) as int) s from n where regexp_matches(title,'^社\\s*[說説]$')")
W = [('1920 창간', '1920-04-01', '1920-12-31'), ('1929 광주학생운동', '1929-11-05', '1930-03-31'), ('1931 만주사변', '1931-09-19', '1931-12-31'), ('1937 중일전쟁', '1937-07-08', '1937-12-31'),
     ('1945 해방', '1945-12-01', '1946-02-28'), ('1950 6·25', '1950-06-26', '1951-03-31'), ('1960 4·19', '1960-04-12', '1960-05-15'), ('1961 5·16', '1961-05-17', '1961-06-30'),
     ('1972 유신', '1972-10-18', '1972-11-30'), ('1980 5·18', '1980-05-18', '1980-06-15'), ('1987 6월 항쟁', '1987-06-08', '1987-07-05'), ('1997 외환 위기', '1997-11-18', '1997-12-31')]
for ev, lo, hi in W:
    q = f"""select distinct n.id, n.date, n.title, n.t from n join lab on substr(n.id,1,16)=lab.p and abs(cast(substr(n.id,17) as int)-lab.s) between 1 and 3
            where cast(n.date as varchar) between '{lo}' and '{hi}' and length(n.t) between 700 and 6000"""
    if ev[:4] in ('1920', '1929'):
        q += f" union select id, date, title, t from n where page_no='1' and cast(date as varchar) between '{lo}' and '{hi}' and length(t) between 900 and 6000"
    for k, date, title, t in c.execute(q + ' order by 2, 1').fetchall():
        docs.append(('N', k, str(date)[:10], ev, split(title + '\n' + t)))

c.execute("create table m as select article_id id, substr(cast(date as varchar),1,10) date, title, cleaned_content t from 'raw/NN_020.parquet' where regexp_matches(title,'^\\s*(\\[사설|사설[ -])')")
for ev, lo, hi, kw in [('2014 세월호', '2014-04-17', '2014-07-31', '세월호'), ('2016 탄핵', '2016-10-25', '2017-03-31', '탄핵'), ('2024 비상계엄', '2024-12-04', '2025-04-30', '계엄'), ('2025~ 조희대', '2025-05-01', '2026-12-30', '조희대')]:
    for k, date, title, t in c.execute(f"select * from m where date between '{lo}' and '{hi}' and (title like '%{kw}%' or t like '%{kw}%') order by date, id").fetchall():
        docs.append(('M', k, date, ev, split(title + '\n' + t)))

index, chunk, size, n, last = [], [], 0, {}, None


def flush():
    global chunk, size
    if chunk:
        n[last] = n.get(last, 0) + 1
        (O / f'{last}{n[last]:03d}.txt').write_text(''.join(chunk))
    chunk, size = [], 0


for i, (p, key, date, ev, s) in enumerate(docs):
    if p != last or size > 50000: flush(); last = p
    did = f'{p}{i:05d}'
    block = f'### {did} {date}\n' + ''.join(f'{did}-{j:03d}\t' + x.replace('\t', ' ').replace('\n', ' ') + '\n' for j, x in enumerate(s))
    chunk.append(block); size += len(block)
    index.append({'doc': did, 'key': key, 'date': date, 'event': ev, 'sentences': len(s), 'chars': sum(map(len, s))})
flush()
(O / 'index.json').write_text(json.dumps(index, ensure_ascii=False))
x = pd.DataFrame(index)
print(x.groupby('event', sort=False).agg(docs=('doc', 'count'), sent=('sentences', 'sum'), chars=('chars', 'sum')).to_string())
print(n, x.chars.sum())
