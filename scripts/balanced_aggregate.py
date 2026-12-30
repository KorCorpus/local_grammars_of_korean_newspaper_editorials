"""확대 균형 표본의 시기별 집계. 실행: python3 scripts/balanced_aggregate.py → reports/balanced_summary_v0.1.md
끝난 묶음만 쓴다. 필자 발화의 사례 수를 1만 자당 빈도로 내고, 글 단위 부트스트랩 1,000회로 95% 구간을 붙인다.
문장 첫머리의 접속어만으로 적은 G08은 빼고 '접속어'로 따로 센다. 논설·해설이 아닌 글은 제외한다."""
import collections
import csv
import random
import re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
B = R / 'data/pilot/census/balanced_full'
NAME = dict(zip([f'G{i:02d}' for i in range(1, 13)], ['평가의 확정', '당위와 금지', '요망과 요청', '반문', '판단의 불가피성', '인과', '가정과 경고', '양보와 전환', '교정·첨가·축소', '의미의 재규정', '근거와 전거', '논점 지정']))
RN = dict(zip([f'R{i}' for i in range(1, 13)], ['행위 직접 서술', '행위 인과절', '규정과 평가', '귀속 명사 연결', '원인과 소재의 지정', '명사구 내포', '조건 귀속', '자초', '추궁 의문', '부정과 교정', '비유', '책무 요구']))
CONJ = re.compile(r'\W*(그러나|그렇나|그러ᄒᆞ나|그러ᄒᆞ되|하지만|그런데도?|그럼에도(불구하고)?|그렇지만|然而|然이나|然하나|그런ᄃᆡ)\W*')
assert CONJ.fullmatch('그러나') and not CONJ.fullmatch('비록 그러나')
with open(B / 'key.csv', encoding='utf-8-sig') as f:
    key = {r['id']: r for r in csv.DictReader(f)}
PER = sorted({r['period'] for r in key.values()})
n, genre, chunks = collections.defaultdict(collections.Counter), {}, 0
for p in sorted((B / 'resp').glob('P*.tsv')):  # resp 파일은 검사를 통과한 묶음에만 생긴다
    chunks += 1
    text = dict(l.split('\t', 1) for l in (B / f'{p.stem}.txt').read_text().split('\n') if '\t' in l)
    for l in (B / 'both' / p.name).read_text().split('\n'):
        r = l.split('\t')
        if r[0] == 'D':
            genre[r[1]] = r[2]
        elif r[0] == 'G' and r[4] == '필자':
            c = '접속어' if r[2] == 'G08' and CONJ.fullmatch(r[3]) and text[r[1]].lstrip(' ○◇"').startswith(r[3].strip()) else r[2] if r[2] in NAME else 'N'
            n[r[1][:6]][c] += 1
        elif r[0] == 'R' and r[4] == '필자':
            k = r[2].removeprefix('N:')
            n[r[1][:6]]['귀속'] += 1
            n[r[1][:6]][k if k in RN or k == 'H' else '기타 귀속'] += 1
docs = [d for d in genre if genre[d] in ('논설', '해설')]
groups = {p: sorted(d for d in docs if key[d]['period'] == p) for p in PER}
random.seed(20261230)
boot = {p: [random.choices(g, k=len(g)) for _ in range(1000)] for p, g in groups.items()}


def row(c, name):
    f = lambda ds: sum(n[d][c] for d in ds) / sum(int(key[d]['chars']) for d in ds) * 1e4
    cells = []
    for p in PER:
        b = sorted(map(f, boot[p]))
        cells.append(f'{f(groups[p]):.1f} [{b[25]:.1f}, {b[974]:.1f}]')
    return f'| {name} | ' + ' | '.join(cells) + ' |'


head = ['| 구분 | ' + ' | '.join(PER) + ' |', '|---' * 5 + '|']
md = ['# 확대 균형 표본의 시기별 집계 v0.1', '', f'끝난 묶음 {chunks}/348. 1만 자당 사례 수와 글 단위 부트스트랩 95% 구간. 모형의 판정이며 사람의 검토 전이다.', '',
      *head, '| 편수 | ' + ' | '.join(str(len(groups[p])) for p in PER) + ' |', *(row(c, f'{c} {v}') for c, v in NAME.items()), row('귀속', '책임 귀속 전체'), '',
      '## 책임 귀속 유형', '', *head, *(row(c, f'{c} {v}') for c, v in RN.items()), row('H', 'H 자책·고백'), '']
(R / 'reports/balanced_summary_v0.1.md').write_text('\n'.join(md))
print('\n'.join(md))
print('제외', collections.Counter(g for g in genre.values() if g not in ('논설', '해설')))
