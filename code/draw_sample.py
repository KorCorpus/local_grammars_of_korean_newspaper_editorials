"""Redraw the sample of 12,576 editorials (3,144 per period) and compare it with data/editorials.csv.
Needs the source files in raw/ (see README). Run: uv run --with duckdb python code/draw_sample.py"""
import collections
import random

import duckdb

from common import ROOT, read

N, SEED = 3144, 20261231
# Strata are visited in the order of the original Korean newspaper names.
EARLY = ['Gyeonghyang Sinmun', 'Daehan Maeil Sinbo (Korean)', 'Daehan Maeil Sinbo (mixed script)', 'Dongnip Sinmun', 'Maeil Sinmun', 'Jeguk Sinmun', 'Hyeopseonghoe Hoebo', 'Hwangseong Sinmun']
period = lambda y: '1896–1910' if y <= 1910 else '1920–1940' if y <= 1940 else '1945–1987' if y <= 1987 else '1988–2026'

pool = collections.defaultdict(lambda: collections.defaultdict(list))  # period -> stratum -> [(source id, date)]
for r in read('sampling_pool_1896_1930.csv'):  # judged to be editorials by the LLM when the sample was drawn
    y = int(r['publication_date'][:4])
    if r['changed_after_sampling'] != 'added' and r['genre'] == 'editorial' and 500 <= int(r['character_count']) <= 2500 and 'English' not in r['newspaper']:
        pool[period(y)][EARLY.index(r['newspaper']) if y <= 1910 else y].append((r['source_article_id'], r['publication_date']))
db = duckdb.connect()
db.execute('set enable_progress_bar=false')
db.execute(f"""create table n as select article_id id, substr(cast(date as varchar),1,10) d, title, length(cleaned_content) n_chars from '{ROOT}/raw/NNL.parquet'
               where press like '%동아%' and cast(date as varchar) >= '1931'""")
# 1931–1999: the article just before each 社說 ('editorial') heading
db.execute("""create table e as select n.* from n join (select substr(id,1,16) p, cast(substr(id,17) as int) s from n
              where regexp_matches(title,'^(社\\s*[說説]|사\\s*설)$')) l on substr(n.id,1,16)=l.p and cast(substr(n.id,17) as int)=l.s-1""")
# 2000–2026: titles that begin with 사설 ('editorial')
db.execute(f"""insert into e select article_id, substr(cast(date as varchar),1,10), title, length(cleaned_content) from '{ROOT}/raw/NN_020.parquet'
               where regexp_matches(title,'^\\s*(\\[사설|사설[ -])') and cast(date as varchar) >= '2000'""")
seen = set()
for i, d in db.execute('select id, d from e where n_chars between 500 and 2500 order by id').fetchall():
    if i not in seen:
        seen.add(i)
        pool[period(int(d[:4]))][int(d[:4])].append((i, d))

size = {p: sum(map(len, s.values())) for p, s in pool.items()}
print('Candidates:', size)
assert len(size) == 4 and min(size.values()) >= N
random.seed(SEED)
picked = []
for p in sorted(pool):
    strata = {k: random.sample(sorted(v), len(v)) for k, v in sorted(pool[p].items())}
    n = 0
    while n < N:
        for k in random.sample(sorted(strata), len(strata)):
            if strata[k] and n < N:
                picked.append((p, *strata[k].pop()))
                n += 1
random.shuffle(picked)
published = [(r['period'], r['source_article_id'], r['publication_date']) for r in read('editorials.csv')]
assert picked == published, f'{sum(a != b for a, b in zip(picked, published))} rows differ'
print(f'{len(picked):,} editorials: identical to data/editorials.csv')
