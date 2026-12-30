"""줄 번호 밀림 검사. 반문(G04)·가정(G07)·당위(G02) 코드가 붙은 줄에 해당 표지가 있는 비율을, 코드를 앞뒤로 1~2줄 민 경우와 견준다.
민 쪽이 더 잘 맞는 묶음과 문서를 보고한다. 판정에는 쓰지 않는다. 실행: python3 scripts/alignment_check.py"""
import collections
import re
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/census'
MARK = {'G04': re.compile(r'[?？]|리오|리요|릿가|ᄂᆞ뇨|ᄂᆞ냐|는가|ᄂᆞᆫ가|ㄴ가|인가|ᆫ가|랴|느냐|뇨|엇지|어찌|豈|何|노$|냐|까'),
        'G07': re.compile(r'만일|만약|萬一|萬若|면|진ᄃᆡ|진대|거드면|거든|더면|ᄃᆡᆫ|컨ᄃᆡ|若'),
        'G02': re.compile(r'야|않으면|안된다|안 된다|지어다|ᄒᆞᆯ지|마땅|맛당|當|必|必要|말라|말지|것이다|不可|불가|때다|옳')}


def rate(ids, text, forms, k):
    hit = n = 0
    for x, i in enumerate(ids):
        for c in set(forms.get(i, '').split(',')) & MARK.keys():
            if 0 <= x + k < len(ids) and ids[x + k][:-4] == i[:-4]:
                n += 1
                hit += bool(MARK[c].search(text[ids[x + k]]))
    return hit, n


bad = []
for d in (O, O / 'recheck', O / 'balanced', O / 'balanced_full'):
    for p in sorted(d.glob('[ALMNZKP][0-9BC]*.tsv')):
        text = dict(l.split('\t', 1) for l in p.with_suffix('.txt').read_text().split('\n') if '\t' in l)
        forms = {r[0]: r[1] for r in (l.split('\t') for l in p.read_text().split('\n')) if len(r) == 3}
        by = collections.defaultdict(list)
        for i in text:
            by[i[:-4]].append(i)
        for name, groups in [(p.stem, [list(text)])] + [(k, [v]) for k, v in by.items()]:
            r = {k: rate(groups[0], text, forms, k) for k in (-2, -1, 0, 1, 2)}
            h0, n0 = r[0]
            best = max((-2, -1, 1, 2), key=lambda k: r[k][0] / max(1, r[k][1]))
            h, n = r[best]
            if n0 >= 6 and n >= 6 and h / n > h0 / n0 + (.05 if name == p.stem else .3):
                bad.append((p.stem, name, f'제자리 {h0}/{n0}', f'{best:+d}줄 {h}/{n}'))
print('밀림 의심', len(bad))
for b in bad:
    print(*b)
