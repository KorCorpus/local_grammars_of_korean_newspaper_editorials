"""전수 판정 집계. 실행: python3 scripts/census_aggregate.py

출력: data/pilot/census/aggregate_docs.csv, reports/census_summary_v0.3.md
(2차 판정 반영: 장르가 논설·해설인 문서만, 대한매일신보 순한글 병행판 제외, 책임 귀속 집계)
"""
import collections
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CENSUS = ROOT / 'data/pilot/census'
CODES = [f'G{i:02d}' for i in range(1, 13)]
NAMES = ['평가의 확정', '당위와 금지', '요망과 요청', '반문', '판단의 불가피성', '인과',
         '가정과 경고', '양보와 전환', '교정·첨가·축소', '의미의 재규정', '근거와 전거', '논점 지정']
RTYPES = ['R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'R11', 'R12', 'H']
RNAMES = ['행위 직접 서술', '행위 인과절', '규정과 평가', '귀속 명사 연결', '원인과 소재의 지정', '명사구 내포',
          '조건 귀속', '자초', '추궁 의문', '부정과 교정', '비유', '책무 요구', '자책·고백(잠정)']
AH = dict(zip('ABCDEFGH', ['R4', 'R3', 'R2', 'R6', 'R10', 'R11', 'R7', 'H']))  # 잠정 유형의 대응
PERIODS = ['1896–1910', '1920–1940', '1945–1987', '1988–2026']


def period(date):
    y = int(date[:4])
    return PERIODS[0] if y <= 1910 else PERIODS[1] if y <= 1940 else PERIODS[2] if y <= 1987 else PERIODS[3]


assert [period(f'{y}-01-01') for y in (1897, 1920, 1987, 2014)] == PERIODS

with open(ROOT / 'data/newspaper/documents.csv', encoding='utf-8-sig') as f:
    paper_of = {r['doc_id']: r['paper'] for r in csv.DictReader(f)}
index = {d['doc']: d for d in json.loads((CENSUS / 'index.json').read_text())}

texts = collections.defaultdict(list)    # doc -> [(line id, text)]
for p in sorted(CENSUS.glob('[ALMN]*.txt')):
    for line in p.read_text().split('\n'):
        if '\t' in line:
            i, t = line.split('\t', 1)
            texts[i.rsplit('-', 1)[0]].append((i, t))
judged = {}
for p in sorted(CENSUS.glob('[ALMN]*.tsv')):
    for line in p.read_text().split('\n'):
        if line:
            i, code, who = line.split('\t')
            judged[i] = (code, who)

genre, resp = {}, collections.defaultdict(list)
for p in sorted((CENSUS / 'resp').glob('*.tsv')):
    for line in p.read_text().split('\n'):
        r = line.split('\t')
        if r[0] == 'D':
            genre[r[1]] = r[2]
        elif r[0] == 'R':
            resp[r[1].rsplit('-', 1)[0]].append(r[1:])
missing = sorted(set(texts) - set(genre))
assert not missing, f'장르 판정 없음 {len(missing)}: {missing[:5]}'
parallel = {l.split('\t')[0] for l in (CENSUS / 'parallel_pairs.tsv').read_text().split('\n') if l}

letters = set((CENSUS / 'reader_letters.txt').read_text().split())  # 1972년 독자 투고(주소·이름 서명)
twins = set((CENSUS / 'duplicate_docs.txt').read_text().split())  # 날짜 표기만 다른 같은 글(기존 문서와 12자 연쇄 81% 이상 일치)

rows, seen, dropped, recode = [], set(), collections.Counter(), []
nmap = dict(l.split('\t') for l in (CENSUS / 'resp_nmap.tsv').read_text().split('\n') if l.startswith('N:'))
assert set(nmap.values()) <= set(RTYPES), set(nmap.values()) - set(RTYPES)
unmapped = collections.Counter()
for p in sorted((CENSUS / 'recode').glob('R*.tsv')):  # 장르 확정 뒤 다시 한 1차 판정
    for line in p.read_text().split('\n'):
        if line:
            i, code, who = line.split('\t')
            judged[i] = (code, who)
for p in sorted((CENSUS / 'recheck').glob('Z*.tsv')):  # 누락이 의심되어 다시 판정한 문서: 앞선 판정을 대체한다
    for line in p.read_text().split('\n'):
        if line:
            i, code, who = line.split('\t')
            judged[i] = (code, who)
    rs = [l.split('\t') for l in (CENSUS / 'recheck/resp' / p.name).read_text().split('\n') if l]
    for r in rs:
        if r[0] == 'D':
            genre[r[1]] = r[2]
            resp[r[1]] = []
    for r in rs:
        if r[0] == 'R':
            resp[r[1].rsplit('-', 1)[0]].append(r[1:])
new_forms = collections.Counter()
resp_new = collections.Counter()
for doc in sorted(texts):
    meta = index[doc]
    paper = meta.get('paper') or paper_of.get(meta['key']) or ('동아일보' if doc[0] in 'MN' else '미상')
    if genre[doc] not in ('논설', '해설'):
        dropped['장르 ' + genre[doc]] += 1
        continue
    if doc in twins:
        dropped['날짜만 다른 중복'] += 1
        continue
    if doc in letters:
        dropped['독자 투고'] += 1
        continue
    if doc in parallel:
        dropped['병행판'] += 1
        continue
    lines = [(t, *judged[i]) for i, t in texts[doc] if judged[i][0] != 'X']
    if not lines:  # 장르는 논설인데 1차에서 X: 다시 판정할 대상
        recode.append(doc)
        continue
    key = re.sub(r'\s', '', ''.join(t for t, _, _ in lines))
    if key in seen:
        dropped['본문 중복'] += 1
        continue
    seen.add(key)
    n = collections.Counter()
    for _, code, who in lines:
        if code == '-' or who != '필자':
            continue
        for c in code.split(','):
            if c.startswith('N:'):
                new_forms[c[2:].strip('[]')] += 1
                n['N'] += 1
            else:
                n[c] += 1
    rows.append({'doc': doc, 'date': meta['date'], 'period': period(meta['date']), 'paper': paper,
                 'event': meta['event'], 'lines': len(lines), 'chars': len(key),
                 **{c: n[c] for c in CODES + ['N']}})
    own = [r for r in resp[doc] if r[3] == '필자']
    t = collections.Counter(nmap.get(r[1]) if r[1].startswith('N:') else AH[r[1]] for r in own)
    unmapped.update(r[1] for r in own if r[1].startswith('N:') and r[1] not in nmap)
    rows[-1].update({'R': len({r[0] for r in own}), **{f'R{k}': t[k] for k in RTYPES}})
    resp_new.update(r[1][2:] for r in own if r[1].startswith('N:'))

with open(CENSUS / 'aggregate_docs.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)


def table(groups, value):
    head = '| 형태 | ' + ' | '.join(groups) + ' |'
    out = [head, '|---' * (len(groups) + 1) + '|']
    for c, name in zip(CODES, NAMES):
        out.append(f'| {c} {name} | ' + ' | '.join(value(groups[g], c) for g in groups) + ' |')
    return out


def per10k(rs, c):
    return f"{sum(r[c] for r in rs) / sum(r['chars'] for r in rs) * 1e4:.1f}"


def share(rs, c):
    return f"{sum(r[c] for r in rs) / sum(r[k] for r in rs for k in CODES) * 100:.1f}"


def size(groups):
    out = ['| 구분 | 문서 | 판정 줄 | 글자 | 1줄 평균 글자 |', '|---|---|---|---|---|']
    for g, rs in groups.items():
        n, ch = sum(r['lines'] for r in rs), sum(r['chars'] for r in rs)
        out.append(f'| {g} | {len(rs):,} | {n:,} | {ch:,} | {ch / n:.0f} |')
    return out


by = lambda field, order: {g: [r for r in rows if r[field] == g] for g in order}
periods = by('period', PERIODS)
papers = by('paper', sorted({r['paper'] for r in rows}))

def rtable(groups):
    out = ['| 유형 | ' + ' | '.join(groups) + ' |', '|---' * (len(groups) + 1) + '|']
    for k, name in zip(RTYPES, RNAMES):
        out.append(f'| {k} {name} | ' + ' | '.join(
            f"{sum(r['R' + k] for r in rs) / sum(r['R' + j] for r in rs for j in RTYPES) * 100:.1f}" for rs in groups.values()) + ' |')
    out.append('| 책임 귀속 줄/판정 줄(%) | ' + ' | '.join(
        f"{sum(r['R'] for r in rs) / sum(r['lines'] for r in rs) * 100:.1f}" for rs in groups.values()) + ' |')
    out.append('| 책임 귀속이 있는 문서(%) | ' + ' | '.join(
        f"{sum(r['R'] > 0 for r in rs) / len(rs) * 100:.1f}" for rs in groups.values()) + ' |')
    return out


md = ['# 전수 판정 집계 v0.3', '',
      '모형의 1회 판정이며 사람의 검토 전이다. 필자 발화만 세었고, 본문이 같은 문서와 비논설 줄은 제외하였다.',
      '제외 문서: ' + ', '.join(f'{k} {v:,}건' for k, v in dropped.items()) + f'. 1차에서 X였으나 논설로 판정되어 다시 볼 문서 {len(recode)}건.', '',
      '줄 하나에 같은 형태가 두 번 이상 나타나도 1회로 센다. 1줄의 길이가 자료마다 달라(긴 문단은 한 줄) '
      '글자당 빈도는 긴 줄 자료에서 낮게 나타난다. 논설과 해설만 포함하였다(2차 장르 판정).', '',
      '## 시기별 규모', '', *size(periods), '',
      '## 시기별 형태 구성비(%)', '', *table(periods, share), '',
      '## 시기별 1만 자당 빈도', '', *table(periods, per10k), '',
      '## 시기별 책임 귀속 유형 구성비(%)', '', *rtable(periods), '',
      '책임 귀속 유형은 `local_grammar_responsibility_v0.2.md`의 R1~R12이다. 잠정 유형 A~H는 명칭 대응으로 옮겼으며 줄마다 다시 판정하지 않았다(A는 R4에 넣었으나 일부는 R5일 수 있다).', '',
      '## 신문별 규모', '', *size(papers), '',
      '## 신문별 형태 구성비(%)', '', *table(papers, share), '',
      '## 체계 밖 주장 방식(N) 상위 40', '', '| 틀 | 빈도 |', '|---|---|',
      *(f"| {k.replace('|', '/')} | {v} |" for k, v in new_forms.most_common(40)), '']
(ROOT / 'reports/census_summary_v0.3.md').write_text('\n'.join(md))
(CENSUS / 'recode.txt').write_text('\n'.join(recode))
print(len(rows), dict(dropped), 'recode', len(recode), 'N', sum(new_forms.values()), len(new_forms), 'RN', sum(resp_new.values()), len(resp_new), 'unmapped', sum(unmapped.values()))
