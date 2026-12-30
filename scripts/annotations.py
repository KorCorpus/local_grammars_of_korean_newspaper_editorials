"""주석 결과의 저장 형식. 원본은 data/annotations/*.jsonl(한 줄이 표본 하나), 조회용 DB는 여기서 다시 만든다.

실행: uv run --with duckdb --with pandas python -I scripts/annotations.py   (프로젝트 루트에서. 검사한 뒤 data/annotations.duckdb를 만든다)
형식: reports/annotation_format.md
파일: 작업 단위마다 하나. 있는 파일은 덮어쓰지 않으므로 여러 판정자가 동시에 저장해도 섞이지 않는다.
"""
import json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR, DB = ROOT / 'data/annotations', ROOT / 'data/annotations.duckdb'
META = ['sample_id', 'round', 'article_id', 'period', 'paper', 'date', 'section', 'genre', 'title', 'connective', 'before', 'hit', 'after',
        'status', 'exclusion_reason', 'guideline', 'annotator', 'annotated_on', 'reviewed_by']
RELATION = ['is_causal', 'relation_type', 'cause', 'effect', 'voice_type', 'voice_quote', 'hedge_quote']
LISTS = {
    'claims': ['claim_no', 'voice', 'claim_type', 'claim_quote', 'ground_quote', 'connective', 'evidence_source', 'source_quote', 'certainty', 'hedge_quote', 'booster_quote', 'response', 'response_to'],
    'hedges': ['hedge_quote', 'voice_type', 'target'],
    'responsibility': ['voice', 'voice_type', 'stance', 'target_quote', 'target_name', 'target_type', 'position', 'ground_quote'],
    'demands': ['voice', 'demand_type', 'demand_quote', 'addressee', 'place'],
    'evaluations': ['position', 'quote', 'target', 'evaluator', 'polarity', 'strength']}
VALUES = {('meta', 'status'): {'판정', '제외', '미판정'}, ('relation', 'voice_type'): {'필자', '무표 전언', '명시 출처', '불특정 출처'},
          ('hedges', 'voice_type'): {'필자', '명시 출처', '불특정 출처'}, ('hedges', 'target'): {'전망', '추정', '원인', '책임', '평가'},
          ('responsibility', 'stance'): {'비난', '칭송'}, ('claims', 'certainty'): {'단정', '추정', '유보', '해당 없음'}}
STRICT_FROM = 7  # 1~6차에는 발췌가 원문과 다른 것이 있어 세기만 한다
flat = lambda s: ' '.join(s.replace(' / ', ' ').split())


def check(d):
    """오류 목록과, 문맥에서 찾지 못한 인용 목록을 돌려준다."""
    e, miss = [], []
    e += [f'없는 항목 {k}' for k in META if k not in d] + [f'모르는 항목 {k}' for k in d if k not in META and k != 'relation' and k not in LISTS]
    if e: return e, miss
    parts = [('meta', d)]
    if d['status'] == '판정' and 'is_causal' not in d.get('relation', {}): e.append('판정인데 relation.is_causal이 없음')
    if d['status'] != '판정' and any(k in d for k in ('relation', *LISTS)): e.append('판정이 아닌데 주석이 있음')
    if d['status'] == '제외' and not d['exclusion_reason']: e.append('제외 이유가 없음')
    for n, cols in {'relation': RELATION, **LISTS}.items():
        for x in ([d[n]] if n == 'relation' and n in d else d.get(n, [])):
            e += [f'{n}: 모르는 항목 {k}' for k in x if k not in cols]; parts.append((n, x))
    text = flat(f"{d['title']} {d['before']} {d['hit']} {d['after']}")
    for n, x in parts:
        e += [f'{n}.{k}: 허용되지 않은 값 {x[k]}' for (m, k), v in VALUES.items() if m == n and x.get(k) and x[k] not in v]
        if n != 'meta': miss += [f'{n}.{k}: {v}' for k, v in x.items() if k.endswith('quote') and flat(str(v)) not in text]
    if d['round'] >= STRICT_FROM: e += miss
    return e, miss


def write(name, records):
    """검사를 통과한 주석만 새 파일로 저장한다."""
    bad = [(d.get('sample_id'), e) for d in records if (e := check(d)[0])]
    if bad: raise ValueError(bad[:10])
    f = DIR / f'{name}.jsonl'
    if f.exists(): raise FileExistsError(f)
    DIR.mkdir(exist_ok=True)
    t = f.with_suffix('.tmp')
    t.write_text(''.join(json.dumps(d, ensure_ascii=False) + '\n' for d in records), encoding='utf-8'); os.link(t, f); t.unlink()


def build():
    import duckdb, pandas as pd
    rows, seen, miss = {n: [] for n in ('samples', 'relation', *LISTS)}, {}, {}
    for f in sorted(DIR.glob('*.jsonl')):
        for i, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
            d = json.loads(line); e, m = check(d)
            k = (d.get('sample_id'), d.get('annotator'), d.get('guideline'))
            if k in seen: e.append(f'중복: {seen[k]}')
            if e: sys.exit(f'{f.name}:{i} {e}')
            seen[k] = f'{f.name}:{i}'; aid = len(seen); miss[d['round']] = miss.get(d['round'], 0) + len(m)
            rows['samples'].append({'annotation_id': aid, **{c: d[c] for c in META}, 'layers': ','.join(n for n in LISTS if n in d)})
            if 'relation' in d: rows['relation'].append({'annotation_id': aid, **d['relation']})
            for n in LISTS: rows[n] += [{'annotation_id': aid, **x} for x in d.get(n, [])]
    tmp = DB.with_suffix('.new'); tmp.unlink(missing_ok=True); c = duckdb.connect(str(tmp))
    for n, r in rows.items():
        cols = ['annotation_id'] + (META + ['layers'] if n == 'samples' else RELATION if n == 'relation' else LISTS[n])
        typ = lambda k: 'integer' if k in ('annotation_id', 'round', 'claim_no') else 'date' if k in ('date', 'annotated_on') else 'boolean' if k == 'is_causal' else 'varchar'
        c.execute(f"create table {n} ({', '.join(f'{k} {typ(k)}' for k in cols)})")
        x = pd.DataFrame([[None if v.get(k) == '' else v.get(k) for k in cols] for v in r], columns=cols, dtype=object)
        c.register('x', x); c.execute(f'insert into {n} select * from x'); c.unregister('x')
    # 귀속 강도는 voice_type에서 정해지므로 JSONL에 적지 않고 여기서 만든다
    c.execute("alter table relation add column attribution varchar")
    c.execute("update relation set attribution = case voice_type when '필자' then '없음' when '무표 전언' then '약한 귀속' else '귀속' end where voice_type is not null")
    c.close(); tmp.replace(DB)
    print({n: len(r) for n, r in rows.items()}, '문맥에 없는 인용', miss)


if __name__ == '__main__':
    build()
