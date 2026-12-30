"""사건별 논설 표본(국지 문법 귀납용). 실행: uv run --with duckdb --with pandas python -I scripts/sample_events.py

근대(A): 말뭉치의 논설·론셜. NNL(B~D): 본문이 '社說' 항목이 아니라 그 앞뒤 기사에 있으므로, 사건 기간의 '社說' 위치 ±3 안의 긴 기사를 후보로 낸다.
NN(E): 제목 첫머리 [사설] 가운데 사건어가 있는 것. 출력: data/pilot/induction/batch_*.jsonl
"""
import json
from pathlib import Path
import duckdb
import pandas as pd

R = Path(__file__).resolve().parent.parent
O = R / 'data/pilot/induction'
SEED = 20261230
c = duckdb.connect(); c.execute('set enable_progress_bar=false')
read = set(pd.read_csv(R / 'data/pilot/read_articles.csv', dtype=str).key)
O.mkdir(exist_ok=True)


def dump(name, rows):
    assert rows and len({r['key'] for r in rows}) == len(rows), name
    (O / f'batch_{name}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
    print(name, len(rows), 'items', sum(len(r['text']) for r in rows), 'chars', pd.Series([r['event'] for r in rows]).value_counts(sort=False).to_dict())


# A: 근대
u = pd.read_csv(R / 'data/newspaper/units.csv', dtype=str)
d = pd.read_csv(R / 'data/newspaper/documents.csv', dtype=str)[['doc_id', 'date', 'paper']]
u = u[(u.is_primary == 'True') & u.section.fillna('').str.strip().isin(['논설', '론셜'])].drop(columns=[x for x in ('date', 'paper') if x in u.columns]).merge(d, on='doc_id')
u['no'] = u.unit_no.astype(int)
u = u.sort_values(['doc_id', 'no'])
u['part'] = (u.text.str.strip().isin(['론셜', '논설']) | (u.doc_id != u.doc_id.shift()) | (u.no != u.no.shift() + 1)).cumsum()
a = u.groupby('part').agg(key=('doc_id', 'first'), first=('no', 'first'), date=('date', 'first'), paper=('paper', 'first'), text=('text', ' '.join))
a['key'] = a.key + '|' + a['first'].astype(str)
a0 = a.copy()
a = a[a.text.str.len().between(400, 4000) & ~a.key.isin(read)]
rows = []
for ev, lo, hi, n in (('개항기 1896~1897', '1896', '1898-01', 6), ('만민공동회 1898', '1898-10', '1899-01', 10), ('1901~1903', '1901', '1904', 6), ('러일전쟁·한일의정서 1904', '1904', '1906', 10), ('통감부·정미 1906~1907', '1906', '1908', 8)):
    x = a[(a.date >= lo) & (a.date < hi)]
    for r in x.sample(min(n, len(x)), random_state=SEED).itertuples():
        rows.append({'key': r.key, 'event': ev, 'date': r.date, 'paper': r.paper, 'title': '', 'text': r.text})
x = a0[(a0.date >= '1906') & a0.text.str.len().between(150, 4000) & ~a0.key.isin(read)]
for r in x.sample(min(8, len(x)), random_state=SEED).itertuples():
    rows.append({'key': r.key, 'event': '통감부·정미 1906~1907', 'date': r.date, 'paper': r.paper, 'title': '', 'text': r.text})
dump('A', rows)

# B~D: NNL 동아일보
c.execute("create table n as select article_id id, date, title, cleaned_content as text from 'raw/NNL.parquet' where press like '%동아%'")
c.execute("create table lab as select substr(id,1,16) p, cast(substr(id,17) as int) s from n where regexp_matches(title,'^社\\s*[說説]$')")


def nnl(ev, lo, hi, n):
    x = c.execute(f"""select distinct n.id as key, n.date, n.title, n.text from n join lab on substr(n.id,1,16)=lab.p and abs(cast(substr(n.id,17) as int)-lab.s) between 1 and 3
        where n.date between '{lo}' and '{hi}' and length(n.text) between 700 and 6000 order by hash(n.id || '{SEED}') limit {n}""").df()
    return [{'key': r.key, 'event': ev, 'date': r.date, 'paper': '동아일보', 'title': r.title, 'text': r.text} for r in x.itertuples() if r.key not in read]




def page1(ev, lo, hi, n):  # 1920년대는 '社說' 표시가 거의 없어 1면의 긴 기사를 후보로 낸다
    x = c.execute(f"""select article_id as key, date, title, cleaned_content as text from 'raw/NNL.parquet' where press like '%동아%' and page_no='1'
        and date between '{lo}' and '{hi}' and length(cleaned_content) between 900 and 6000 order by hash(article_id || '{SEED}') limit {n}""").df()
    return [{'key': r.key, 'event': ev, 'date': r.date, 'paper': '동아일보', 'title': r.title, 'text': r.text} for r in x.itertuples() if r.key not in read]


dump('B', page1('창간기 1920', '1920-04-01', '1920-12-31', 10) + page1('광주학생운동 1929', '1929-11-05', '1930-03-31', 20) + nnl('만주사변 1931', '1931-09-19', '1931-12-31', 10) + nnl('중일전쟁 1937', '1937-07-08', '1937-12-31', 10))
dump('C', nnl('해방 1945', '1945-12-01', '1946-02-28', 10) + nnl('6·25 1950', '1950-06-26', '1951-03-31', 8) + nnl('4·19 1960', '1960-04-12', '1960-05-15', 12) + nnl('5·16 1961', '1961-05-17', '1961-06-30', 10))
dump('D', nnl('유신 1972', '1972-10-18', '1972-11-30', 10) + nnl('5·18 1980', '1980-05-18', '1980-06-15', 10) + nnl('6월 항쟁 1987', '1987-06-08', '1987-07-05', 12) + nnl('외환 위기 1997', '1997-11-18', '1997-12-31', 12))

# E: NN 동아일보
c.execute("""create table m as select article_id id, substr(date,1,10) date, title, replace(cleaned_content,'<NEWLINE>',chr(10)) as text from 'raw/NN_020.parquet' where regexp_matches(title,'^\\s*(\\[사설|사설[ -])')""")
rows = []
for ev, lo, hi, kw, n in (('세월호 2014', '2014-04-17', '2014-07-31', '세월호', 12), ('박근혜 탄핵 2016~2017', '2016-10-25', '2017-03-31', '탄핵', 14), ('비상계엄 2024', '2024-12-04', '2025-04-30', '계엄', 14)):
    x = c.execute(f"select * from m where date between '{lo}' and '{hi}' and title like '%{kw}%' order by hash(id || '{SEED}') limit {n}").df()
    rows += [{'key': r.id, 'event': ev, 'date': r.date, 'paper': '동아일보', 'title': r.title, 'text': r.text} for r in x.itertuples() if r.id not in read]
dump('E', rows)
