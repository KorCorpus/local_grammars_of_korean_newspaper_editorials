"""근대와 현대 신문에서 규모를 맞춘 무작위 표본을 뽑고, 읽은 기사는 다시 뽑지 않는다.

실행: uv run --with duckdb --with pandas --with pyarrow python -I scripts/sample_pair.py [차수] [칸마다 판정할 건수] [갈래]   (프로젝트 루트에서, 기본값 5 15, 갈래를 쓰면 그 갈래만)
칸: 시기(근대, 현대) × 갈래(보도, 사설). 칸마다 같은 수를 뽑고, '제외'를 채울 예비 4건을 뒤에 둔다.
문맥: 접속 표현의 앞뒤를 시기와 관계없이 각각 약 400자까지 제시한다.
현대 원자료: 인과 추론 예비 분석의 동아일보와 매일신문(대구) 2004~2026년. 읽기만 한다.
출력: data/pilot/sample_r{차수}.csv, 읽은 기사 목록 data/pilot/read_articles.csv(뽑은 기사를 모두 추가)
한계: 두 시기의 접속 표현 목록이 다르고, 표지 없는 인과와 '-니', '-아서'류는 모집단에 없다.
      현대는 칸과 신문마다 기사 2만 건(모자라면 전부)을 무작위로 줄인 뒤 출현을 뽑는다.
"""
import re, sys
from pathlib import Path
import duckdb
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample_causal as old

ROOT = Path(__file__).resolve().parent.parent
OUT, READ = ROOT / 'data/pilot', ROOT / 'data/pilot/read_articles.csv'
SRC = Path.home() / 'Documents/프로젝트/01_경북인문사회연구원/03_한국어 데이터 예비 분석/Causal_Inference_KOR/data/population/v1'
SPAN, SPARE, POOL = 400, 4, 20000
FORMS = {'때문': r'때문', '탓': r'(?<![가-힣])탓(?:에|이|으로|인|도)', '덕': r'(?<![가-힣])덕(?:분|택|에(?=\s))', '인해': r'(?:으로|로)\s?인(?:해|하여|한)(?![가-힣])',
         '-므로': r'[가-힣]므로(?=[\s,])', '바람에': r'[는은]\s바람에', '이유로': r'이유로', '원인': r'(?<![가-힣])원인(?:이|은|으로|을)(?![가-힣])'}
SENT = re.compile(r'(?<=[가-힣]\.)\s*(?=[^\d\s])|(?<=[.!?]["”’])\s+|(?<=[?!])\s+|\n+')


def context(parts, j):
    """j번째 단위의 앞뒤를 SPAN자까지 단위째로 붙인다."""
    def take(xs):
        n, k = 0, 0
        for x in xs:
            if n >= SPAN: break
            n += len(x); k += 1
        return k
    a, b = parts[:j], parts[j + 1:]
    return ' / '.join(a[len(a) - take(a[::-1]):]), ' / '.join(b[:take(b)])


def past_units():
    old.FORMS['고로'] = old.FORMS['고로'].replace('(?<!', '(?<!ᄌᆞ)(?<!', 1).replace('변보참', '변보참광')
    old.FORMS['연고'] += '|연괴(?![가-힣ᄀ-ᇿ]{3})'
    u = old.load()
    first = u.groupby('article').agg(d=('doc_id', 'first'), n=('unit_no', 'first'))
    u['key'] = u.article.map(first.d + '|' + first.n.astype(str))
    return u


def start_list(u):
    """1~4차 표본(예비 포함)과 이민직 연속 기사를 읽은 기사로 등록한다."""
    at = dict(zip(u.doc_id + '|' + u.unit_no.astype(str), u.key))
    rows = [(at[f'{r.doc_id}|{r.unit_no}'], '근대', f'{i}차') for i in range(1, 5) for r in pd.read_csv(OUT / f'sample_r{i}.csv').itertuples()]
    rows += [(k, '근대', '이민직 연속 기사') for k in u.key[u.text.str.contains('리민직') & (u.paper == '제국신문')].unique()]
    return pd.DataFrame(rows, columns=['key', '시기', '읽은 때']).drop_duplicates('key')


def past(u, seen, seed, n, only):
    h = old.hits(u)
    h = h.join(u[['key', 'section', 'paper', 'date']], on='row')
    kind = h.section.str.strip()
    h['genre'] = kind.map(lambda s: '사설' if s in ('논설', '론셜') else '보도' if s in ('잡보', '회즁잡보', 'ᄂᆡ보', '외보', '젼보', '별보') or re.fullmatch(r'(외국|외방|각부) ?(통신|신문)', s) else '')
    h = h[~h.key.isin(seen)]
    for g in ('보도', '사설'):
        if only and g != only: continue
        x = h[h.genre == g]
        print('근대', g, '출현', len(x), '기사', x.key.nunique())
        for r in x.sample(frac=1, random_state=seed).drop_duplicates('key').head(n).itertuples():
            a = u[u.key == r.key]; j = a.index.get_loc(r.row); t = a.text.tolist()
            b, c = context(t, j)
            yield ['근대', g, r.paper, r.date, r.section, r.form, '', b, t[j], c, r.key]


def modern(seen, seed, n, only):
    duckdb.execute('set enable_progress_bar=false')
    for g, cond in (('보도', "section in ('사회','정치','경제','세계') and not regexp_matches(title, '사설')"), ('사설', r"regexp_matches(title, '^\s*(\[사설|사설[ -])')")):
        if only and g != only: continue
        for m, (paper, name) in enumerate((('donga_020', '동아일보'), ('maeil_088', '매일신문(대구)'))):
            d = duckdb.sql(f"select article_id, section, date, title, cleaned_content as text from '{SRC}/{paper}/*.parquet' where {cond} and date >= '2004-07-01' "
                           f"and regexp_matches(cleaned_content, '때문|탓|덕|인해|인하여|인한|므로|바람에|이유로|원인') order by hash(article_id || '{seed}') limit {POOL}").df()
            d = d[~d.article_id.isin(seen)].drop_duplicates('text').drop_duplicates('title').reset_index(drop=True)
            d['text'] = d.text.str.replace('<NEWLINE>', '\n')
            o = [(i, f) for f, p in FORMS.items() for i, k in d.text.str.count(p).items() for _ in range(k)]
            o = pd.DataFrame(o, columns=['i', 'form']).sort_values(['i', 'form'])
            print('현대', g, name, '기사', len(d), '출현', len(o))
            for i, f in o.sample(frac=1, random_state=seed).drop_duplicates('i').head(n // 2 + (n % 2 if m == 0 else 0)).itertuples(index=False):
                r = d.loc[i]
                s = [x.strip() for x in SENT.split(r.text) if x and x.strip()]
                hit = [j for j, x in enumerate(s) if re.search(FORMS[f], x)]
                if not hit: continue  # 문장 분리로 표지가 갈라진 드문 경우
                j = hit[(seed + i) % len(hit)]
                b, c = context(s, j)
                yield ['현대', g, name, r.date, r.section, f, r.title, b, s[j], c, r.article_id]


def main(rnd=5, n=15, only=''):
    f = OUT / f'sample_r{rnd}.csv'
    if f.exists(): sys.exit(f'이미 있음: {f}')
    u = past_units()
    read = pd.read_csv(READ) if READ.exists() else start_list(u)
    seen, seed, k = set(read.key), 20261216 + rnd, n + SPARE
    out = pd.DataFrame([*past(u, seen, seed, k, only), *modern(seen, seed, k, only)],
                       columns=['period', 'genre', 'paper', 'date', 'section', 'form', 'title', 'before', 'hit', 'after', 'key'])
    out = pd.concat([g.sample(frac=1, random_state=seed) for _, g in out.groupby(['period', 'genre'], sort=False)]).reset_index(drop=True)
    out.insert(0, 'spare', out.groupby(['period', 'genre']).cumcount() >= n)
    out.insert(0, 'id', [f'R{rnd}-{i:02d}' for i in range(1, len(out) + 1)])
    assert (out.groupby(['period', 'genre']).size() == k).all(), out.groupby(['period', 'genre']).size()
    assert out.key.is_unique and not set(out.key) & seen
    out.to_csv(f, index=False, encoding='utf-8-sig')
    pd.concat([read, pd.DataFrame({'key': out.key, '시기': out.period, '읽은 때': f'{rnd}차'})]).to_csv(READ, index=False, encoding='utf-8-sig')
    out['chars'] = out[['before', 'hit', 'after']].map(len).sum(axis=1)
    print(out.groupby(['period', 'genre']).chars.median(), '\n읽은 기사', len(read), '+', len(out))


if __name__ == '__main__':
    main(*map(int, sys.argv[1:3]), *sys.argv[3:4])
