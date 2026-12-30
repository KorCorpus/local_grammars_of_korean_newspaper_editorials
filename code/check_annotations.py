"""Check the annotation files of the LLM against the source sentences: every text has a genre, every marker and target occurs in its sentence.
Run: python3 code/check_annotations.py WORK [P001 ...]   (WORK as in build_table.py; all batches by default)"""
import re
import sys
from pathlib import Path

WORK = Path(sys.argv[1])
SPEAKERS = {'필자', '인용', '전언'}  # writer, quoted, reported
ARGUMENTATIVE = {'논설', '해설'}  # editorial, commentary
GENRES = ARGUMENTATIVE | {'가사', '단평', '번역', '기타'}  # verse, short comments, translation, other


def problems(text, rows):
    genre = {r[1]: r[2] for r in rows if r[0] == 'D' and len(r) == 3 and r[2] in GENRES}
    out = [f'no genre: {d}' for d in sorted({i.rsplit('-', 1)[0] for i in text} ^ set(genre))]
    for r in rows:
        if r[0] == 'D' and len(r) == 3 and r[2] in GENRES:
            continue
        ok = len(r) == 5 and r[1] in text and r[4] in SPEAKERS and genre.get(r[1].rsplit('-', 1)[0]) in ARGUMENTATIVE and (
            r[0] == 'G' and re.fullmatch(r'G(0[1-9]|1[0-2])|N:.+', r[2]) and r[3] and r[3] in text[r[1]]
            or r[0] == 'R' and re.fullmatch(r'H|N:.+', r[2]) and (r[3] == '-' or r[3] in text[r[1]]))
        if not ok:
            out.append('row: ' + ' '.join(r))
    return out


t = {'a-1': '하지 않으면'}
assert not problems(t, [['D', 'a', '논설'], ['G', 'a-1', 'G02', '않으면', '필자']])
assert len(problems(t, [['D', 'a', '논설'], ['G', 'a-1', 'G02', '없음', '필자'], ['R', 'a-2', 'N:R1', '-', '필자']])) == 2

failed = 0
batches = sys.argv[2:] or sorted(p.stem for p in (WORK / 'both').glob('P*.tsv'))
for b in batches:
    text = dict(l.split('\t', 1) for l in (WORK / f'{b}.txt').read_text().split('\n') if '\t' in l)
    bad = problems(text, [l.split('\t') for l in (WORK / f'both/{b}.tsv').read_text().split('\n') if l])
    failed += bool(bad)
    if bad:
        print(b, 'FAIL', *bad[:5], sep='\n  ')
print(f'{len(batches) - failed} of {len(batches)} batches passed')
sys.exit(failed > 0)
