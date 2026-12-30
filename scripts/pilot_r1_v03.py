"""1차 시험 주석에 지침 v0.3을 적용한다(결과 극성은 신문 필자의 관점, 다른 목소리는 '다성성'에 기록, 드러나지 않으면 미확인).

실행: uv run --with pandas --with openpyxl python -I scripts/pilot_r1_v03.py 결과.xlsx   (pilot_r1.py 다음)
입력: data/pilot/annotation_r1.csv(v0.2 판정, 고치지 않음), evaluation_r1.csv
출력: data/pilot/annotation_r1_v0.3.csv, 인자로 받은 엑셀. 재판정: claude-opus-5-5, 2026.12.16., 사람 검토 전.
"""
import sys
from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parent.parent / 'data/pilot'
# 번호: (필자 관점의 극성, 다성성, 극성 근거). 9와 22는 인과가 아니므로 없다
R = {
 1: ('중립','','지식 설명'), 2: ('부정','','‘위ᄐᆡᄒᆞᆫ 형셰’, ‘탄식ᄒᆞᆯ 일’'), 3: ('미확인','','사실 보도'),
 4: ('미확인','','사실 보도'), 5: ('미확인','물론: 부정','필자는 세간의 말만 전함'), 6: ('미확인','황주 군수: 부정','보고의 전재'),
 7: ('미확인','일본 영사: 부정','조회의 전달'), 8: ('긍정','','여인의 선행을 높이 평가하는 논지'),
 10: ('부정','','표제 ‘家近爲弊’'), 11: ('긍정','','뒤의 ‘그 공이 적지 아니ᄒᆞ엿신즉’'),
 12: ('미확인','대신: 부정, 인민: 긍정','필자는 인민의 뜻이 일을 좌우한다는 근거로만 제시함'),
 13: ('미확인','일본 영자 신문: 부정','뒤에 번역 기사임을 밝힘'), 14: ('중립','','지식 설명'),
 15: ('부정','','흉작에도 보세를 거둔 일을 비판하는 서술'), 16: ('중립','','지식 설명'), 17: ('미확인','인도 속담: 부정','속담의 나열'),
 18: ('미확인','','보고의 전재'), 19: ('부정','','‘싸흠 아니ᄒᆞ도록 일을 ᄒᆞ여야 ᄒᆞᆯ지라’'), 20: ('미확인','','징계의 사실 보도'),
 21: ('부정','','뒤에서 지원자가 적던 이유로 이어짐'), 23: ('미확인','','전보의 전달'), 24: ('미확인','일본군: 긍정','공보의 전달'),
 25: ('미확인','미국 외부대신: 부정','서한의 전달'), 26: ('부정','청국 선비: 부정','필자의 서술 ‘불ᄒᆡᆼ이 화를 당ᄒᆞᆫ’'),
 27: ('미확인','','기서. 신문 필자의 태도가 드러나지 않음'), 28: ('미확인','안주 인민: 부정','정소의 전달'),
 29: ('미확인','','징계의 사실 보도'), 30: ('미확인','홀법: 부정','보고의 전달'),
}
a = pd.read_csv(P / 'annotation_r1.csv').fillna('')
old = a['결과 극성'].copy()
a = a.replace({'인과 여부': {'?': '미확인'}, '원인 행위자': {'?': '미확인'}})
n = a['표본 번호'].str[-2:].astype(int)
assert set(n[a['인과 여부'] != '아니오']) == set(R)
new = [R.get(i, ('', '', '')) for i in n]
a['결과 극성'] = [x[0] for x in new]
k = a.columns.get_loc('결과 극성') + 1
a.insert(k, '다성성', [x[1] for x in new])
a.insert(k + 1, '극성 근거', [x[2] for x in new])
for i, m in {5: '앞에 ‘리쥰씨 ᄉᆞ건으로 인ᄒᆞ야’가 있어 인과가 연쇄됨', 12: '', 21: '', 24: ''}.items():
    a.loc[n == i, '메모'] = m
x = n.isin([1, 14, 16])  # 지식 설명문은 제외(사용자 결정, 2026.12.16.). 표본에 있었다는 기록은 남긴다
a.loc[x, a.columns[a.columns.get_loc('관계 유형'):a.columns.get_loc('확신')]] = ''
a.loc[x, '인과 여부'], a.loc[x, '메모'] = '제외', '지식 설명문'
a.to_csv(P / 'annotation_r1_v0.3.csv', index=False, encoding='utf-8-sig')
e = pd.read_csv(P / 'evaluation_r1.csv').fillna('')
with pd.ExcelWriter(sys.argv[1]) as w:
    for name, d in (('인과 관계', a), ('평가 표현', e)):
        d = d.copy(); d.insert(0, '연번', range(1, len(d) + 1)); d.to_excel(w, sheet_name=name, index=False)
y = a[a['인과 여부'] == '예']
print('예', len(y), y['결과 극성'].value_counts().to_dict(), '다성성', (y['다성성'] != '').sum(), '바뀐 건', (old[y.index] != y['결과 극성']).sum())
print(pd.crosstab(y['주장 주체'], y['결과 극성'], margins=True).to_string())
