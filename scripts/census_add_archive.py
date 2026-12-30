"""전수 대상에 국립중앙도서관 신문아카이브(LOD)의 황성신문·대한매일신보 논설을 더한다(세종·국립국어원 자료에 없는 신문).
실행: uv run --with hypua2jamo python -I scripts/census_add_archive.py"""
import collections, csv, io, json, re, sys, zipfile
from pathlib import Path
from hypua2jamo import translate

R = Path(__file__).resolve().parent.parent
O = R / 'data/pilot/census'
assert not list(O.glob('L*.txt')), '이미 만듦'
csv.field_size_limit(sys.maxsize)
count, docs, seen = collections.Counter(), [], set()
with zipfile.ZipFile(R / 'raw/external_20261228/nlk_newspaper_archive_lod/lod_csv.zip') as z:
    for r in csv.DictReader(io.TextIOWrapper(z.open('all.csv'), encoding='utf-8-sig', newline='')):
        paper = r['newspaperKorName']
        if ('황성' not in paper and '대한매일' not in paper) or '논설' not in r['newsGenre']: continue
        paper = json.loads(paper)[0]
        text = translate(' '.join(json.loads(r['abstract'] or '[]'))).strip()
        date = json.loads(r['issued'] or '[""]')[0]
        count[paper, len(text) >= 200] += 1
        if len(text) >= 200 and (paper, date, text[:100]) not in seen:
            seen.add((paper, date, text[:100]))
            docs.append((date, paper, r['uri'], (json.loads(r['label'] or '[""]')[0]), text))
print(count)
docs.sort()
index = json.loads((O / 'index.json').read_text())
chunk, size, n = [], 0, 0


def flush():
    global chunk, size, n
    if chunk:
        n += 1
        (O / f'L{n:03d}.txt').write_text(''.join(chunk))
    chunk, size = [], 0


for i, (date, paper, uri, title, text) in enumerate(docs):
    s = [p.strip() for p in re.split(r'(?<=[.?!。▲△○●])\s*|(?<=니라)|(?<=노라)|(?<=이다)|(?<=리오)|(?<=도다)', title + '. ' + text) if p and p.strip()]
    did = f'L{i:05d}'
    block = f'### {did} {date} {paper}\n' + ''.join(f'{did}-{j:03d}\t' + x.replace('\t', ' ').replace('\n', ' ') + '\n' for j, x in enumerate(s))
    chunk.append(block); size += len(block)
    index.append({'doc': did, 'key': uri, 'date': date, 'event': '근대', 'paper': paper, 'sentences': len(s), 'chars': sum(map(len, s))})
    if size > 50000: flush()
flush()
(O / 'index.json').write_text(json.dumps(index, ensure_ascii=False))
print('docs', len(docs), 'chars', sum(len(d[4]) for d in docs), 'chunks', n)
