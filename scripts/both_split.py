"""보충 묶음의 통합 판정(both/{묶음}.tsv)을 검사하고 1차·2차 판정 파일로 나눈다. 실행: python3 scripts/both_split.py 묶음 …
적지 않은 줄은 '-', 논설·해설이 아닌 문서의 줄은 'X'가 된다."""
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / 'data/pilot/census'
WHO = {'필자', '인용', '전언'}
CODE = re.compile(r'X|(G(0[1-9]|1[0-2])|N:[^,]+)(,(G(0[1-9]|1[0-2])|N:[^,]+))*')
for b in sys.argv[1:]:
    O = BASE / {'Z': 'recheck', 'K': 'balanced', 'P': 'balanced_full'}.get(b[0], '')
    text = dict(l.split('\t', 1) for l in (O / f'{b}.txt').read_text().split('\n') if '\t' in l)
    genre, form, resp, bad = {}, {}, [], []
    for l in (O / 'both' / f'{b}.tsv').read_text().split('\n'):
        r = l.split('\t')
        if not l:
            continue
        if r[0] == 'D' and len(r) == 3 and r[2] in {'논설', '해설', '가사', '단평', '번역', '기타'}:
            genre[r[1]] = r[2]
        elif b[0] == 'P' and r[0] == 'G' and len(r) == 5 and r[1] in text and re.fullmatch(r'G(0[1-9]|1[0-2])|N:.+', r[2]) and r[3] and r[3] in text[r[1]] and r[4] in WHO:
            form.setdefault(r[1], []).append((r[2], r[4]))  # 한 줄에 한 사례, 셋째 칸은 원문에 있는 표지
        elif b[0] != 'P' and r[0] == 'G' and len(r) == 4 and r[1] in text and r[1] not in form and CODE.fullmatch(r[2]) and r[3] in WHO:
            form[r[1]] = r[2:]
        elif r[0] == 'R' and len(r) == 5 and r[1] in text and re.fullmatch(r'[A-H]|N:.+', r[2]) and (r[3] == '-' or r[3] in text[r[1]]) and r[4] in WHO:
            resp.append(l)
        else:
            bad.append(l[:60])
    if b[0] == 'P':  # 판정 파일의 한 줄에는 필자 발화를 먼저 두고, 필자 사례가 없을 때만 다른 화자를 적는다(전체 사례는 both/에 있다)
        form = {i: [','.join(c for c, w in v if w == who), who] for i, v in form.items()
                for who in ['필자' if any(w == '필자' for _, w in v) else v[0][1]]}
    of = lambda i: i.rsplit('-', 1)[0]
    docs = {of(i) for i in text}
    bad += [i for i in [*form, *(l.split('\t')[1] for l in resp)] if genre.get(of(i)) not in ('논설', '해설')]
    empty = [d for d in docs if genre.get(d) in ('논설', '해설') and not any(of(i) == d for i in form)]
    if set(genre) != docs or bad:
        print(b, 'FAIL 장르 없는 문서', sorted(docs - set(genre))[:5], '없는 문서', sorted(set(genre) - docs)[:5], '오류', len(bad), bad[:5])
        continue
    (O / f'{b}.tsv').write_text(''.join('\t'.join([i, *(form.get(i, ['-', '필자']) if genre[of(i)] in ('논설', '해설') else ['X', '필자'])]) + '\n' for i in text))
    (O / 'resp' / f'{b}.tsv').write_text(''.join(f'D\t{d}\t{g}\n' for d, g in genre.items()) + ''.join(l + '\n' for l in resp))
    print(b, 'OK 논설', sum(g in ('논설', '해설') for g in genre.values()), '형태', len(form), '귀속', len(resp), '형태가 없는 논설(다시 확인)', empty)
