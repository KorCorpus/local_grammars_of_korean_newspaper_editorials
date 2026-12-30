"""1~6차의 CSV 판정을 주석 저장 형식(data/annotations/r01.jsonl~r06.jsonl)으로 변환한다. 한 번만 쓰는 변환이며 새 차수에는 쓰지 않는다.

실행: uv run --with duckdb --with pandas --with pyarrow python -I scripts/convert_pilots.py   (프로젝트 루트에서)
"""
import sys
from pathlib import Path
import duckdb
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
import sample_pair as sp
import annotations as an

ROOT, P = sp.ROOT, sp.OUT
MODERN = {'donga_020': '동아일보', 'maeil_088': '매일신문(대구)'}
ACOL = ['article_id', 'period', 'source', 'paper', 'date', 'section', 'genre_code', 'title', 'text']
csv = lambda n: pd.read_csv(P / f'{n}.csv', dtype=str).fillna('')


def past(u):
    g = u.groupby('key', sort=False)
    a = g.agg(paper=('paper', 'first'), date=('date', 'first'), section=('section', 'first'), source=('doc_id', lambda x: x.iloc[0].split(':')[0]), text=('text', '\n'.join)).reset_index()
    return a.rename(columns={'key': 'article_id'}).assign(period='근대', genre_code='', title='')


def main():
    c = duckdb.connect(); c.execute('set enable_progress_bar=false')
    u = sp.past_units()
    at = dict(zip(u.doc_id + '|' + u.unit_no.astype(str), u.key))
    read = csv('read_articles')
    src = ' union all by name '.join(f"select article_id, '{n}' as paper, cast(date as date) as date, section, title, cleaned_content as text from '{sp.SRC}/{p}/*.parquet'" for p, n in MODERN.items())
    c.execute(f'create temp view modern_source as {src}')
    keys = read[read['시기'] == '현대'][['key']]; c.register('keys', keys)
    m = c.execute("select distinct on (article_id) * from modern_source where article_id in (select key from keys)").df().assign(period='현대', source='causal_inference_kor', genre_code='')
    assert len(m) == len(keys), (len(m), len(keys))
    art = pd.concat([past(u[u.key.isin(read['key'])]), m])[ACOL]
    assert set(art.article_id) == set(read['key'])
    art['date'] = pd.to_datetime(art.date).dt.date

    S, R, CL, H, B, D, E = [], [], [], [], [], [], []
    for i in range(1, 7):
        s = csv(f'sample_r{i}')
        ver = 'v0.8' if i < 4 else {4: 'v0.9', 5: 'v1.1', 6: 'v1.2'}[i]
        a = csv(f'annotation_r{i}_{ver}')
        ex = dict(zip(*csv(f'excluded_r{i}')[['표본 번호', '제외 이유']].T.values)) if i > 4 else {}
        s['article_id'] = s['key'] if i > 4 else [at[k] for k in s.doc_id + '|' + s.unit_no]
        for r in s.itertuples():
            st = '판정' if r.id in set(a['표본 번호']) else '제외' if r.id in ex else '미판정'
            S.append((r.id, i, r.article_id, r.form, r.before, r.hit, r.after, st, ex.get(r.id, '')))
        for r in a.to_dict('records'):
            k = r['표본 번호']
            if i < 5:
                R.append((k, r['인과 여부'], r['관계 유형'], r['원인'], r['결과'], r['주장 주체'], r['주장 주체 표현'], ''))
            else:
                R.append((k, '예', '', '', '', r['귀속 방식'], r['출처 표현'], r['인과 주장의 완화 표현']))
                for v, t, w in (('비난', '비난 대상', r['비난 위치']), ('칭송', '칭송 대상', '')):
                    if r[t]: B.append((k, '', '', v, '', r[t], '', w, ''))
                if r['요구나 제재 표현']: D.append((k, '', '요구나 제재', r['요구나 제재 표현'], '', r['요구 위치'] or '본문'))
                if i == 5 and r['문맥의 완화 표현']: H.append((k, r['문맥의 완화 표현'], '', ''))
        if i < 5: E += [(r['표본 번호'], r['위치'], r['평가 표현'], r['대상'], r['평가 주체'], r['극성'], r['강도']) for r in csv(f'evaluation_r{i}_{ver}').to_dict('records')]
    for f in ('voices_v0.8', 'voices_r4_v0.9'):
        for r in csv(f).to_dict('records'):
            if r['책임 귀속'] != '없음': B.append((r['표본 번호'], r['목소리'], r['목소리 유형'], r['책임 귀속'], r['책임 대상'], r['책임 대상 이름'], r['책임 대상 유형'], r.get('책임 귀속 위치', ''), r['근거']))
            if r['후속 행위'] != '없음': D.append((r['표본 번호'], r['목소리'], r['후속 행위'], r['후속 행위 표현'], r['요구 대상'], '본문'))
    for r in csv('claims_r4_v1.0').to_dict('records'): CL.append(tuple(r[x] for x in ('표본 번호', '주장 번호', '목소리', '주장 유형', '주장 표현', '근거 표현', '연결 표지', '근거의 출처', '출처 표현', '확실성', '완화 표현', '강화 표현', '응답', '응답 대상')))
    H += [(r['표본 번호'], r['완화 표현'], r['말한 이'], r['완화 대상']) for r in csv('hedges_r6_v1.2').to_dict('records')]
    M = 'claude-opus-5-5'
    RD = [(i, g, sc, M, '2026-12-16', False) for i, g, sc in ((1, 'v0.8', '근대 전체'), (2, 'v0.8', '근대 전체'), (3, 'v0.8', '근대 전체'), (4, 'v0.9', '근대 전체'), (5, 'v1.1', '근대와 현대, 보도와 사설'), (6, 'v1.2', '근대와 현대, 사설'))]
    T = {'articles': (art, ACOL), 'rounds': (RD, ['round', 'guideline', 'scope', 'annotator', 'annotated_on', 'human_reviewed']),
         'samples': (S, ['sample_id', 'round', 'article_id', 'connective', 'before', 'hit', 'after', 'status', 'exclusion_reason']),
         'relations': (R, ['sample_id', 'is_causal', 'relation_type', 'cause', 'effect', 'voice_type', 'voice_quote', 'hedge_quote']),
         'claims': (CL, ['sample_id', 'claim_no', 'voice', 'claim_type', 'claim_quote', 'ground_quote', 'connective', 'evidence_source', 'source_quote', 'certainty', 'hedge_quote', 'booster_quote', 'response', 'response_to']),
         'hedges': (H, ['sample_id', 'hedge_quote', 'voice_type', 'target']),
         'responsibility': (B, ['sample_id', 'voice', 'voice_type', 'stance', 'target_quote', 'target_name', 'target_type', 'position', 'ground_quote']),
         'demands': (D, ['sample_id', 'voice', 'demand_type', 'demand_quote', 'addressee', 'place']),
         'evaluations': (E, ['sample_id', 'position', 'quote', 'target', 'evaluator', 'polarity', 'strength'])}
    for n, (x, cols) in T.items():
        x = x if isinstance(x, pd.DataFrame) else pd.DataFrame(x, columns=cols)
        x = x.apply(lambda v: v.where(v != '', None) if v.dtype == object or str(v.dtype) == 'str' else v)
        c.register('x', x); c.execute(f'create table {n} as select * from x'); c.unregister('x')
    c.execute('create unique index a_id on articles(article_id)'); c.execute('create unique index s_id on samples(sample_id)')
    c.register('r0', read); c.execute('create table read_list as select key as article_id, 시기 as period, "읽은 때" as read_in from r0')
    for n in ('relations', 'claims', 'hedges', 'responsibility', 'demands', 'evaluations'):
        assert c.execute(f'select count(*) from {n} where sample_id not in (select sample_id from samples)').fetchone()[0] == 0, n
    for n in ('samples', 'read_list'):
        assert c.execute(f'select count(*) from {n} where article_id not in (select article_id from articles)').fetchone()[0] == 0, n
    voiced = set(csv('voices_v0.8')['표본 번호']) | set(csv('voices_r4_v0.9')['표본 번호'])
    none = {r['표본 번호'] for i, v in ((1, 'v0.8'), (2, 'v0.8'), (3, 'v0.8'), (4, 'v0.9')) for r in csv(f'annotation_r{i}_{v}').to_dict('records') if r['책임 귀속'] == '없음'}
    claimed = {x[0] for x in CL}
    meta = {a['article_id']: a for a in c.execute('select * exclude(text) from articles').df().to_dict('records')}
    title = {r['id']: (r.get('title', ''), r.get('genre', '')) for i in range(1, 7) for r in csv(f'sample_r{i}').to_dict('records')}
    layers = {n: {} for n in an.LISTS}
    for n in an.LISTS:
        for v in T[n][0]: layers[n].setdefault(v[0], []).append({k: x for k, x in zip(T[n][1][1:], v[1:]) if x})
    rel = {v[0]: {k: x for k, x in zip(T['relations'][1][1:], v[1:]) if x} for v in R}
    guide = {x[0]: x[1] for x in RD}
    out = {}
    for sid, rnd, aid, form, before, hit, after, st, why in S:
        a = meta[aid]
        d = {'sample_id': sid, 'round': rnd, 'article_id': aid, 'period': a['period'], 'paper': a['paper'], 'date': str(a['date'])[:10], 'section': a['section'] or '', 'genre': title[sid][1], 'title': title[sid][0],
             'connective': form, 'before': before, 'hit': hit, 'after': after, 'status': st, 'exclusion_reason': why, 'guideline': guide[rnd], 'annotator': M, 'annotated_on': '2026-12-16', 'reviewed_by': ''}
        if st == '판정':
            q = rel[sid]; q['is_causal'] = q['is_causal'] == '예'
            q['voice_type'] = q.get('voice_type', '').replace('인용원', '출처')
            if not q['voice_type']: del q['voice_type']
            d['relation'] = q
            if q['is_causal']:
                # 판정한 층만 넣는다: 빈 목록은 '판정했고 없음', 열쇠가 없으면 '판정하지 않음'
                has = {'claims': sid in claimed, 'hedges': rnd > 4, 'responsibility': rnd > 4 or sid in voiced or sid in none, 'demands': rnd > 4 or sid in voiced, 'evaluations': rnd < 5}
                for n in an.LISTS:
                    assert has[n] or sid not in layers[n], (sid, n)
                    if has[n]: d[n] = layers[n].get(sid, [])
            else:  # 인과가 아닌 표본에도 기록이 있으면 보존한다
                for n in an.LISTS:
                    if sid in layers[n]: d[n] = layers[n][sid]; print('인과 아님, 기록 보존', sid, n, d[n])
        out.setdefault(rnd, []).append(d)
    for rnd, x in out.items(): an.write(f'r{rnd:02d}', x)
    want = {n: len(T[n][0]) for n in an.LISTS}
    got = {n: sum(len(d.get(n, [])) for x in out.values() for d in x) for n in an.LISTS}
    assert want == got, (want, got)
    print('CSV', want, '\nJSONL', got)


if __name__ == '__main__':
    main()
