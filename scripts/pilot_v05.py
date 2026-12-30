"""1차와 2차 시험 주석에 지침 v0.5를 적용한다. 재판정: claude-opus-5-5, 2026.12.16., 사람 검토 전.

실행: uv run --with pandas --with openpyxl python -I scripts/pilot_v05.py 1차.xlsx 2차.xlsx
입력: data/pilot/annotation_r1_v0.3.csv, annotation_r2.csv(고치지 않음), evaluation_r*.csv, sample_r2.csv
출력: data/pilot/annotation_r{1,2}_v0.5.csv, evaluation_r{1,2}_v0.5.csv, 인자로 받은 엑셀
바뀐 점: (1) '주장 주체의 극성'과 근거를 모든 인과에 기록. 필자가 주장 주체이면 결과 극성과 같다.
        (2) '다성성'에는 필자와 주장 주체 이외의 목소리만 남긴다.
        (3) 교리 설명(R2-21)을 제외하고 다음 표본 R2-32로 채운다.
"""
import sys
from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parent.parent / 'data/pilot'
# 주장 주체가 필자가 아닌 건. 적지 않은 건은 미확인이다
C = {
 'R1-05': ('부정','‘풍파가 ᄎᆞᆷ 무셥다고’'), 'R1-06': ('부정','도적을 잡지 못한 일을 보고함'),
 'R1-07': ('부정','‘무역이 방ᄒᆡ되니 금단하ᄅᆞ’'), 'R1-10': ('부정','‘촌민이 견ᄃᆡᆯ 슈 업ᄂᆞᆫᄃᆡ’'),
 'R1-11': ('긍정','서로 기념함'), 'R1-13': ('부정','금지를 조약 위반으로 서술함'), 'R1-15': ('부정','보세를 감면할 사유로 서술함'),
 'R1-17': ('부정','배를 주림을 나무라는 속담'), 'R1-24': ('긍정','자국군의 전과를 알리는 공보'),
 'R1-25': ('부정','‘탓’으로 책임을 따짐'), 'R1-26': ('부정','‘이런 변’'), 'R1-28': ('부정','‘견댈슈 업스니’'),
 'R1-30': ('부정','손금을 물게 된 일을 공관에 호소함'),
 'R2-01': ('부정','‘난봉집류’, ‘여러 가지 죄샹’'), 'R2-07': ('부정','‘지극히 분한ᄒᆞ기에’'), 'R2-11': ('부정','‘권리다톰’'),
 'R2-19': ('긍정','‘뎨일 ᄎᆡᆨ’'), 'R2-23': ('부정','‘참아 볼 슈가 업ᄂᆞᆫ 고로’'),
 'R2-28': ('긍정','‘쾌히 열어노흔 나라’'), 'R2-30': ('부정','‘금ᄒᆞ던 법을 폐지ᄒᆞᆯ지라’'), 'R2-32': ('부정','‘엇지 사로 공을 폐ᄒᆞᆯ 리가 잇스리요’'),
}
KEEP = {'R1-12', 'R2-01', 'R2-24'}  # 필자도 주장 주체도 아닌 목소리
a1 = pd.read_csv(P / 'annotation_r1_v0.3.csv').fillna('')
a2 = pd.read_csv(P / 'annotation_r2.csv').fillna('')
e1 = pd.read_csv(P / 'evaluation_r1.csv').fillna('')
e2 = pd.read_csv(P / 'evaluation_r2.csv').fillna('')

i = a2.index[a2['표본 번호'] == 'R2-21'][0]
a2.loc[i, a2.columns[a2.columns.get_loc('관계 유형'):a2.columns.get_loc('확신')]] = ''
a2.loc[i, ['인과 여부', '확신', '메모']] = ['제외', '높음', '교리 설명']
s = pd.read_csv(P / 'sample_r2.csv').fillna('').set_index('id').loc['R2-32']
new = dict.fromkeys(a2.columns, '')
new.update({'표본 번호': 'R2-32', '신문': s.paper, '발행일': s.date, '난': s.section, '접속 표현': s.form, '인과 여부': '미확인',
            '관계 유형': '동기', '결과': '심상훈이 사직 상소를 올림', '주장 주체': '불특정 인용원', '주장 주체 표현': '려항에 공론이 만터니',
            '원인 행위자': '관원', '원인 행위자 표현': '심샹훈씨', '결과 극성': '부정', '극성 근거': '해임되지 않은 일을 ‘경츅ᄒᆞ노라’',
            '양상': '의문', '확신': '중간', '메모': '‘무ᄉᆞᆷ 연고인지 모로거니와’. 원인이 밝혀지지 않음',
            '원문': f'{s.before} ▶{s.hit}◀ {s.after}'.strip(), '문서 번호': s.doc_id, '단위 번호': s.unit_no})
a2 = pd.concat([a2, pd.DataFrame([new])], ignore_index=True)
e2.loc[len(e2)] = ['R2-32', '관계 밖', '경츅ᄒᆞ노라', '심상훈의 유임', '필자', '긍정', '약', '']
assert '경츅ᄒᆞ노라' in new['원문'] and 'R2-21' not in set(e2['표본 번호'])

# (4) 무표 전언 안의 평가어는 평가 주체를 '미확인'으로 둔다(사용자 결정, 2026.12.16.)
for a, e in ((a1, e1), (a2, e2)):
    mu = set(a['표본 번호'][a['주장 주체'] == '무표 전언'])
    x = e['표본 번호'].isin(mu) & (e['평가 주체'] == '인용원')
    e.loc[x, '평가 주체'] = '미확인'
    print('평가 주체를 미확인으로 바꿈:', list(e.loc[x, '표본 번호']))

done = []
for r, (a, e) in enumerate(((a1, e1), (a2, e2)), 1):
    live = a['인과 여부'].isin(['예', '미확인'])
    pol, why = [], []
    for k, ok, who, w in zip(a['표본 번호'], live, a['주장 주체'], a['결과 극성']):
        assert k not in C or (ok and who != '필자'), k
        p, y = (w, '') if who == '필자' else C.get(k, ('미확인', ''))
        pol.append(p if ok else ''); why.append(y if ok else '')
    a.loc[~a['표본 번호'].isin(KEEP), '다성성'] = ''
    k = a.columns.get_loc('극성 근거') + 1
    a.insert(k, '주장 주체의 극성', pol); a.insert(k + 1, '주장 주체의 극성 근거', why)
    a = a.rename(columns={'결과 극성': '필자의 극성', '극성 근거': '필자의 극성 근거'})
    assert (a['인과 여부'] != '제외').sum() == (27 if r == 1 else 30)
    a.to_csv(P / f'annotation_r{r}_v0.5.csv', index=False, encoding='utf-8-sig')
    with pd.ExcelWriter(sys.argv[r]) as w:
        for name, d in (('인과 관계', a), ('평가 표현', e)):
            d = d.copy(); d.insert(0, '연번', range(1, len(d) + 1)); d.to_excel(w, sheet_name=name, index=False)
    done.append(a)
e1.to_csv(P / 'evaluation_r1_v0.5.csv', index=False, encoding='utf-8-sig')
e2.to_csv(P / 'evaluation_r2_v0.5.csv', index=False, encoding='utf-8-sig')
y = pd.concat(done).query("`인과 여부` == '예'")
print(len(y)); print(pd.crosstab(y['주장 주체'], y['주장 주체의 극성'], margins=True).to_string())
