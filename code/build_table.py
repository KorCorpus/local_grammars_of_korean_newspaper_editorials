"""Build data/annotations.csv from the annotation files of the LLM. No newspaper text is written except markers, targets and the examples.
Run: python3 code/build_table.py WORK
WORK holds key.csv (sample), P*.txt (sentences) and both/P*.tsv (annotations: D text genre / G sentence code marker speaker / R sentence type target speaker)."""
import csv
import random
import re
import sys
from pathlib import Path

O, B = Path(__file__).resolve().parent.parent, Path(sys.argv[1])
GENRE = {'논설': 'editorial', '해설': 'commentary', '가사': 'verse', '단평': 'short_comments', '번역': 'translation', '기타': 'other'}
WHO = {'필자': 'writer', '인용': 'quoted', '전언': 'reported'}
PAPER = {'경향신문': 'Gyeonghyang Sinmun', '대한매일신보': 'Daehan Maeil Sinbo (Korean)', '대한매일신보(국한문)': 'Daehan Maeil Sinbo (mixed script)', '대한매일신보(영문)': 'Daehan Maeil Sinbo (English)', '독립신문': 'Dongnip Sinmun', '동아일보': 'Dong-A Ilbo', '매일신문': 'Maeil Sinmun', '제국신문': 'Jeguk Sinmun', '협성회회보': 'Hyeopseonghoe Hoebo', '황성신문': 'Hwangseong Sinmun'}
rows = lambda p: [l.split('\t') for l in p.read_text().split('\n') if l]
read = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
iso = lambda d: d if '-' in d else f'{d[:4]}-{d[4:6]}-{d[6:]}'
code = lambda c: {'N:RH': 'H'}.get(c, c.removeprefix('N:'))  # N:RH is a slip for H (one instance)

def write(name, head, data):
    p = O / 'data' / name; p.parent.mkdir(exist_ok=True)
    with open(p, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(head); w.writerows(data)
    print(name, len(data))

def six_gram(line, marker, nth):
    """Six consecutive words with the marker in the middle. nth: which occurrence of the same marker in the sentence."""
    at = -1
    for _ in range(nth + 1):
        nxt = line.find(marker, at + 1)
        at = nxt if nxt >= 0 else at
    assert at >= 0, (line, marker)
    words = [m.span() for m in re.finditer(r'\S+', line)]
    hit = [k for k, (a, b) in enumerate(words) if a < at + len(marker) and b > at]
    lo = max(0, min(hit[0] - max(0, 6 - len(hit)) // 2, len(words) - 6))
    return ' '.join(line[a:b] for a, b in words[lo:lo + 6])


key, genre, ann, grams = read(B / 'key.csv'), {}, [], {}
for p in sorted((B / 'both').glob('P*.tsv')):
    text = dict(l.split('\t', 1) for l in (B / f'{p.stem}.txt').read_text().split('\n') if '\t' in l)
    seen = {}
    for r in rows(p):
        if r[0] == 'D': genre[r[1]] = GENRE[r[2]]; continue
        if not re.fullmatch(r'[GR]\d+|H', code(r[2])): continue  # 16 instances outside the scheme
        k = tuple(r[1:4]); nth = seen[k] = seen.get(k, -1) + 1
        ann.append([r[1], code(r[2]), '' if r[3] == '-' else r[3], WHO[r[4]]])
        # An example for every instance would reveal 46% of the texts: one per editorial, up to 40 characters, from sentences of 12 words or more.
        if r[3] != '-' and len(text[r[1]].split()) >= 12 and len(x := six_gram(text[r[1]], r[3], nth)) <= 40 and r[3] in x:
            grams.setdefault(r[1][:6], []).append([r[1], code(r[2]), r[3], x])
random.seed(20261230)
example = {}
for i in sorted(grams):
    s, c, t, x = random.choice(grams[i])
    example[s, c, t] = x
by_editorial = {}
for a in ann:
    by_editorial.setdefault(a[0][:6], []).append(a)
out = []
for r in key:  # an editorial without annotations keeps one row with empty annotation columns
    meta = [r['id'], r['source'], iso(r['date']), r['period'], PAPER[r['stratum']] if r['period'] == '1896–1910' else 'Dong-A Ilbo', r['chars'], genre[r['id']]]
    for s, c, t, w in by_editorial.get(r['id'], [['', '', '', '']]):
        out.append(meta + [s, c, t, w, example.pop((s, c, t), '')])
assert not example
write('annotations.csv', ['editorial_id', 'source_article_id', 'publication_date', 'period', 'newspaper', 'character_count', 'genre',
                          'sentence_id', 'category', 'text', 'speaker', 'six_gram'], out)
