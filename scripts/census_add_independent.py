"""전수 대상에 국립중앙도서관 신문아카이브(LOD)의 독립신문(서재필)·매일신문 논설 가운데 빠진 날짜를 더한다(2026-12-30).
census_add_archive.py 는 황성신문·대한매일신보만 가져왔다. 묶음 이름은 L143 부터, 문서번호는 L10000 부터.
실행: uv run --with hypua2jamo python -I scripts/census_add_independent.py"""
import collections, csv, io, json, re, sys, zipfile
from pathlib import Path
from hypua2jamo import translate

R = Path(__file__).resolve().parent.parent
O = R / 'data/pilot/census'
assert not (O / 'L143.txt').exists(), '이미 만듦'
csv.field_size_limit(sys.maxsize)
NAME = {'독립신문(서재필)': '독립신문', '매일신문': '매일신문'}
index = json.loads((O / 'index.json').read_text())
with open(R / 'data/newspaper/documents.csv', encoding='utf-8-sig') as f:
    paper_of = {r['doc_id']: r['paper'] for r in csv.DictReader(f)}
have = {(paper_of[d['key']], d['date'].replace('-', '')[:8]) for d in index if d['doc'][0] == 'A'}
squash = lambda x: re.sub(r'\W', '', x)
docs, seen, skip = [], set(), collections.Counter()
with zipfile.ZipFile(R / 'raw/external_20261228/nlk_newspaper_archive_lod/lod_csv.zip') as z:
    for r in csv.DictReader(io.TextIOWrapper(z.open('all.csv'), encoding='utf-8-sig', newline='')):
        lod = json.loads(r['newspaperKorName'] or '[""]')[0]
        if lod not in NAME or '논설' not in r['newsGenre']:
            continue
        paper = NAME[lod]
        text = translate(' '.join(json.loads(r['abstract'] or '[]'))).strip()
        # 독립신문은 '원문 : … 번역문 : …'으로 현대어 번역이 붙어 있다. 원문만 쓴다.
        text = re.sub(r'^원문\s*:\s*', '', re.split(r'번역문\s*:', text)[0]).strip()
        assert '번역문' not in text and not text.startswith('원문'), text[:80]
        date = json.loads(r['issued'] or '[""]')[0]
        day = date.replace('-', '')[:8]
        if (paper, day) in have:
            skip[paper, '전수에 있는 날짜'] += 1
        elif len(text) < 200:
            skip[paper, '200자 미만'] += 1
        elif (paper, day, text[:100]) in seen:
            skip[paper, '중복'] += 1
        else:
            seen.add((paper, day, text[:100]))
            docs.append((day, paper, r['uri'], json.loads(r['label'] or '[""]')[0], text))
docs.sort()
chunk, size, n = [], 0, 142
for i, (date, paper, uri, title, text) in enumerate(docs):
    s = [p.strip() for p in re.split(r'(?<=[.?!。▲△○●])\s*|(?<=니라)|(?<=노라)|(?<=이다)|(?<=리오)|(?<=도다)', (text if squash(text).startswith(squash(translate(title))[:15]) else translate(title) + '. ' + text)) if p and p.strip()]
    did = f'L{10000 + i}'
    block = f'### {did} {date} {paper}\n' + ''.join(f'{did}-{j:03d}\t' + re.sub(r'[\t\n]', ' ', x) + '\n' for j, x in enumerate(s))
    chunk.append(block)
    size += len(block)
    index.append({'doc': did, 'key': uri, 'date': date, 'event': '근대', 'paper': paper, 'sentences': len(s), 'chars': sum(map(len, s))})
    if size > 50000 or i == len(docs) - 1:
        n += 1
        (O / f'L{n:03d}.txt').write_text(''.join(chunk))
        chunk, size = [], 0
(O / 'index.json').write_text(json.dumps(index, ensure_ascii=False))
print('문서', collections.Counter(d[1] for d in docs), '글자', sum(len(d[4]) for d in docs), '묶음 L143~L%03d' % n, dict(skip))
