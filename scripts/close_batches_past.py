"""과거 시기 정독 배치: 1차 귀납에서 논설로 판정한 기사(A~E)를 문장(근대는 말뭉치 단위)으로 나눈다. 실행: python3 scripts/close_batches_past.py"""
import csv, json, re, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
I, O = R / 'data/pilot/induction', R / 'data/pilot/close'
csv.field_size_limit(sys.maxsize)
units = {}
for r in csv.DictReader((R / 'data/newspaper/units.csv').open(encoding='utf-8-sig')):
    units.setdefault(r['doc_id'], {})[int(r['unit_no'])] = r['text']


def split(b, r):
    if b == 'A':
        doc, n = r['key'].split('|'); u, n, out = units[doc], int(n), []
        while n in u and len(''.join(out)) < len(r['text']) and u[n] in r['text']: out.append(u[n]); n += 1
        assert out, r['key']
        return out
    return [p.strip() for p in re.split(r'(?<=[.?!])(?<!\d\.)\s+|(?<=다\.)|<NEWLINE>|\n', r['title'] + '\n' + r['text']) if p and p.strip()]


index, ids = [], set()
for b in 'ABCDE':
    used = {json.loads(l)['key'] for l in (I / f'instances_{b}.jsonl').open()}
    docs = []
    for k, r in enumerate(map(json.loads, (I / f'batch_{b}.jsonl').open())):
        if r['key'] not in used: continue
        s = split(b, r)
        lines = [f'{b}{k:02d}-{i:03d}\t' + p.replace('\t', ' ') for i, p in enumerate(s)]
        ids |= {l.split('\t')[0] for l in lines}
        docs.append(f"### {b}{k:02d} {r['date']}\n" + '\n'.join(lines) + '\n')
        index.append({'doc': f'{b}{k:02d}', 'batch': b, 'key': r['key'], 'date': r['date'], 'event': r['event'], 'sentences': len(s)})
    (O / f'p{b}.txt').write_text(''.join(docs))
    print(b, len(docs), 'docs', sum(d.count('\t') for d in docs), 'lines', sum(map(len, docs)), 'chars')
(O / 'past_index.json').write_text(json.dumps(index, ensure_ascii=False))
