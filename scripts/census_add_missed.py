"""묶음 생성 때 빠진 근대 논설을 A047 이후 묶음으로 더한다(2026-12-30).
원인: census_chunks.py 가 구역명이 '논설'·'론셜'인 줄만 가져와, 글 제목이 구역명인 호의 본문이 빠졌다.
후보 규칙: 표지 구역 > '론셜' 표제 다음 글 > 제호 다음 첫 글. 논설 여부는 장르 판정에서 거른다.
실행: python3 -I scripts/census_add_missed.py"""
import collections, csv, json, re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
O = R / 'data/pilot/census'
assert not (O / 'A047.txt').exists(), '이미 만듦'
csv.field_size_limit(10**9)
index = json.loads((O / 'index.json').read_text())
A = {d['key']: d for d in index if d['doc'][0] == 'A'}
with open(R / 'data/newspaper/documents.csv', encoding='utf-8-sig') as f:
    D = {r['doc_id']: r for r in csv.DictReader(f)}
U = collections.defaultdict(list)
with open(R / 'data/newspaper/units.csv', encoding='utf-8-sig') as f:
    for x in csv.DictReader(f):
        if x['is_primary'] == 'True':
            U[x['doc_id']].append(x)
LAB = re.compile(r'논\s*[설셜]|론\s*[설셜]|사설|社說|論說|寄書|기서|긔서')
SKIP = re.compile(r'관보|官報|잡보|雜報|광고|廣告|외보|外報|통신|電|전보|칙령|호외|고ᄇᆡᆨ|[月日]|^\S+월 \S+일$|^$|신문\s|제호|훈령|셔임|叙任')


def candidate(u):
    lab = [x for x in u if LAB.search(x['section'])]
    if sum(len(x['text']) for x in lab) >= 200:
        return lab
    for i, x in enumerate(u[:-1]):
        if x['text'].strip(' ◉○▲△⊙') in ('론셜', '논설'):
            out = []
            for y in u[i + 1:]:
                if y['section'] != u[i + 1]['section'] or y['sent_type'] == 'title':
                    break
                out.append(y)
            return out
    for i, x in enumerate(u):
        s = x['section'].strip()
        if not SKIP.search(s):
            n = [y for y in u[i:] if y['section'] == x['section']]
            if len(n) >= 15:
                return n
        elif re.search('관보|官報|잡보|雜報|외보', s):
            break
    return []


new, serial = [], 90000
for k in sorted(U, key=lambda k: (D[k]['date'], k)):
    old = A.get(k)
    if old and old['chars'] >= 200:
        continue
    u = sorted(U[k], key=lambda x: int(x['unit_no']))
    s = [x['text'].replace('\t', ' ').replace('\n', ' ') for x in candidate(u) if len(x['text'].strip(' ◉○')) > 3]
    if sum(map(len, s)) < 200:
        continue
    if old:  # 기존 '론셜' 한 줄(-000) 뒤에 본문을 잇는다
        did, start = old['doc'], old['sentences']
        old['sentences'] += len(s)
        old['chars'] += sum(map(len, s))
    else:
        did, start = f'A{serial}', 0
        serial += 1
        index.append({'doc': did, 'key': k, 'date': D[k]['date'], 'event': '근대', 'sentences': len(s), 'chars': sum(map(len, s))})
    new.append((f"### {did} {D[k]['date']} {D[k]['paper']}\n" + ''.join(f'{did}-{start + j:03d}\t{t}\n' for j, t in enumerate(s)), D[k]['paper'], len(s)))

chunk, size, n = [], 0, 46
for i, (block, _, _) in enumerate(new):
    chunk.append(block)
    size += len(block)
    if size > 50000 or i == len(new) - 1:
        n += 1
        (O / f'A{n:03d}.txt').write_text(''.join(chunk))
        chunk, size = [], 0
(O / 'index.json').write_text(json.dumps(index, ensure_ascii=False))
print('docs', len(new), collections.Counter(p for _, p, _ in new), 'lines', sum(x for *_, x in new), 'chunks A047-A%03d' % n)
