"""지침 v0.6: 1~3차에 책임 귀속 네 열을 더한다. 판정: claude-opus-5-5, 2026.12.16., 사람 검토 전.

실행: uv run --with pandas --with openpyxl python -I scripts/pilot_v06.py 1.xlsx 2.xlsx 3.xlsx   (프로젝트 루트에서)
순서: pilot_r1, pilot_r1_v03, pilot_r2, pilot_v05, pilot_r3 다음에 실행한다.
"""
import re
import sys
from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parent.parent / 'data/pilot'
COLS = ['책임 귀속', '책임 귀속자', '책임 대상 표현', '책임 귀속 근거']
B, D, S, H = '비난', '책임 요구', '제재', '칭송'
W, Q, C, U = '필자', '인용원', '등장인물', '미확인'
# 여기에 없는 인과는 '없음'이다. 대상과 근거는 원문 그대로이며 아래에서 원문에 있는지 검사한다.
R = {
 'R1-02': (B, W, '쳥국과 대한', '잘못ᄒᆞᆫ 것'), 'R1-07': (D, Q, '원산 부샹들', '금단하ᄅᆞ'),
 'R1-08': (H, W, '녀인', '인ᄋᆡᄒᆞᆫ 덕이 만흔'), 'R1-10': (B, U, '군슈들', '치지도외'),
 'R1-11': (H, W, '셩도 씨', '그 공이 적지'), 'R1-17': (B, Q, 'ᄇᆡ가 주린 것', '계으른'),
 'R1-20': (S, C, '김교셩 씨', '벌봉에 쳐ᄒᆞ고'), 'R1-25': (B, Q, '영국', '미국 탓이 아니라'),
 'R1-28': (D, Q, '디방ᄃᆡ', '이런 폐단을 검지ᄒᆞ여 달나'), 'R1-29': (S, U, '리ᄒᆡ만 씨', '면본관'),
 'R2-01': (B, Q, '리셕현', '즁죄를 면치 못ᄒᆞ리라'), 'R2-03': (B, U, '보녕 ᄇᆡᆨ셩들', '거조가 ᄒᆡᄑᆡᄒᆞᆫ'),
 'R2-06': (H, W, '화셩돈', '공효가 만은'), 'R2-07': (B, Q, '죠션 사ᄅᆞᆷ', '학문 업ᄂᆞᆫ'),
 'R2-11': (B, Q, '졍부', '권리다톰'), 'R2-13': (B, W, '법부', '잘못 된 일'),
 'R2-15': (S, C, '리덕화', '경무쳥에 피착'), 'R2-18': (B, W, '우리', '너무 됴하ᄒᆞ고'),
 'R2-23': (D, Q, 'ᄉᆞ령관 리민직', '활인케 ᄒᆞ라'), 'R2-24': (H, C, '리건영씨', '칭숑ᄒᆞᆫ다더라'),
 'R2-27': (B, W, '법관들', 'ᄌᆞ긔네 소견ᄃᆡ로 쳐치'), 'R2-31': (D, C, '쳥국', 'ᄇᆡ상금 삼쳔 냥'),
 'R3-01': (B, U, '일업ᄂᆞᆫ 사ᄅᆞᆷ들', '폐단'), 'R3-02': (B, W, 'ᄇᆡᆨ셩', 'ᄇᆡᆨ셩 노릇슬 못ᄒᆞ야'),
 'R3-05': (B, W, '션ᄇᆡ들', '악ᄒᆞᆫ 풍속'), 'R3-06': (H, C, '류 씨', '은덕을 칭숑'),
 'R3-07': (B, W, 'ᄂᆡ외', '음ᄒᆡᆼ'), 'R3-13': (D, C, '한병연', '졍소ᄒᆞ야'),
 'R3-14': (B, W, '녀왕', '협잡'), 'R3-15': (B, W, '고관ᄃᆡ쟉', '엇지 한심치 아니ᄒᆞ리오'),
 'R3-17': (D, Q, '졍부', '시약 심샹ᄒᆞ고'), 'R3-18': (D, C, '리용익', 'ᄒᆡ연ᄒᆞᆫ지라'),
 'R3-25': (B, W, '동포 형뎨들', '이 병의 근본'), 'R3-29': (D, C, '아라ᄉᆞ', '쳘병ᄒᆞ기를 ᄌᆡ촉'),
 'R3-30': (B, Q, '병뎡', '륵탈ᄒᆞ야'), 'R3-31': (B, W, '일진회', '붓그러워셔'),
}
flat = lambda s: re.sub(r'\s+', ' ', re.sub(r'[▶◀/]', ' ', s))
done, bad = [], []
for r in (1, 2, 3):
    a = pd.read_csv(P / f'annotation_r{r}_v0.5.csv', dtype=str).fillna('')
    e = pd.read_csv(P / f'evaluation_r{r}_v0.5.csv', dtype=str).fillna('')
    new = []
    for k, ok, t in zip(a['표본 번호'], a['인과 여부'] == '예', a['원문']):
        assert ok or k not in R, k
        v = R.get(k, ('없음', '', '', '')) if ok else ('',) * 4
        bad += [(k, x) for x in v[2:] if x not in flat(t)]
        new.append(v)
    for i, c in enumerate(COLS):
        a.insert(a.columns.get_loc('다성성') + 1 + i, c, [v[i] for v in new])
    done.append((a, e))
assert not bad, bad
assert set(R) <= set(pd.concat([a for a, _ in done])['표본 번호'])
for r, (a, e) in enumerate(done, 1):
    a.to_csv(P / f'annotation_r{r}_v0.6.csv', index=False, encoding='utf-8-sig')
    e.to_csv(P / f'evaluation_r{r}_v0.6.csv', index=False, encoding='utf-8-sig')
    a['단위 번호'] = pd.to_numeric(a['단위 번호'])
    with pd.ExcelWriter(sys.argv[r]) as w:
        for name, d in (('인과 관계', a), ('평가 표현', e)):
            d = d.copy(); d.insert(0, '연번', range(1, len(d) + 1)); d.to_excel(w, sheet_name=name, index=False)
y = pd.concat([a for a, _ in done]).query("`인과 여부` == '예'")
for c in ('주장 주체', '책임 귀속자', '주장 주체의 극성'):
    print(pd.crosstab(y[c], y['책임 귀속'], margins=True).to_string(), '\n')
