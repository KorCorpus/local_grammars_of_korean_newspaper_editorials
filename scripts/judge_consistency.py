"""판정자 사이의 기준 차이 점검: 표지가 있는 줄 가운데 해당 코드가 붙은 비율을 묶음별로 낸다. 실행: python3 scripts/judge_consistency.py"""
import re
from pathlib import Path

O = Path(__file__).resolve().parent.parent / 'data/pilot/census'
T = {'그러나/G08': (r'^\W*(그러나|그렇나|그러ᄒᆞ나|하지만|그런데도|그럼에도|然而|然이나)', 'G08'), '그러므로/G06': (r'^\W*(그러므로|그런고로|이런고로|따라서|그래서|이러므로|故로)', 'G06'),
     '의문/G04': (r'[?？]\W*$|리오\W*$|는가\W*$', 'G04'), '것이다/G10': (r'것이다\W*$', 'G10'), '해야/G02': (r'야 ?(한다|할 ?것)', 'G02'), '면/G07': (r'(만일|만약|萬一|萬若)', 'G07'),
     '때문/G06': (r'때문|ᄭᆞᄃᆞᆰ|까닭', 'G06'), '따르면·보면/G11': (r'따르면|依하면|의하면|보건대|보건ᄃᆡ', 'G11')}
print('묶음', *T, sep=' | ')
for p in [*sorted((O / 'balanced').glob('K[BC]*.tsv')), *sorted((O / 'balanced_full').glob('P*.tsv'))]:
    t = dict(l.split('\t', 1) for l in p.with_suffix('.txt').read_text().split('\n') if '\t' in l)
    f = {r[0]: r[1] for r in (l.split('\t') for l in p.read_text().split('\n')) if len(r) == 3}
    out = []
    for pat, c in T.values():
        ids = [i for i in t if re.search(pat, t[i]) and f[i] != 'X']
        out.append(f'{sum(c in f[i] for i in ids) / max(1, len(ids)):.2f}({len(ids)})')
    print(p.stem, *out, sep=' | ')
