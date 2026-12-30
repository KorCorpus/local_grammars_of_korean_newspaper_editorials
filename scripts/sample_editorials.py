"""국지 문법 유형 발굴: 읽지 않은 근대 논설을 표지와 무관하게 기사 단위로 무작위 추출한다.

실행: uv run --with pandas python -I scripts/sample_editorials.py 차수 건수   (프로젝트 루트에서)
출력: data/pilot/editorials_lg{차수}.csv(문장 단위), read_articles.csv에 추가
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample_pair as sp

rnd, n = int(sys.argv[1]), int(sys.argv[2])
f = sp.OUT / f'editorials_lg{rnd}.csv'
if f.exists(): sys.exit(f'이미 있음: {f}')
u = sp.past_units()
read = pd.read_csv(sp.READ)
a = u[u.section.str.strip().isin(['논설', '론셜']) & ~u.key.isin(set(read.key))]
size = a.groupby('key').text.apply(lambda s: s.str.len().sum())
pool = size[size.between(300, 3000)]  # shortcut: 너무 짧은 조각과 연재 합본 제외, 본 조사에서는 상한을 다시 정한다
keys = pool.sample(n, random_state=20261230 + rnd).index
o = a[a.key.isin(keys)][['key', 'paper', 'date', 'doc_id', 'unit_no', 'text']].copy()
o.insert(0, 'id', o.key.map({k: f'E{rnd}-{i:02d}' for i, k in enumerate(keys, 1)}))
o = o.sort_values(['id', 'unit_no'])
assert o.key.nunique() == n and not set(o.key) & set(read.key)
o.to_csv(f, index=False, encoding='utf-8-sig')
pd.concat([read, pd.DataFrame({'key': list(keys), '시기': '근대', '읽은 때': f'국지 문법 {rnd}차'})]).to_csv(sp.READ, index=False, encoding='utf-8-sig')
print('논설', a.key.nunique(), '대상', len(pool), '추출', n, '글자', int(o.text.str.len().sum()))
