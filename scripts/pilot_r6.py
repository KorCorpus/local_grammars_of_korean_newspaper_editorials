"""6차 시험: 근대와 현대 사설 25건씩에서 완화 표현마다 누구의 말인지, 무엇을 완화하는지 기록한다. 판정: claude-opus-5-5, 2026.12.16., 사람 검토 전.

실행: uv run --with pandas --with openpyxl python -I scripts/pilot_r6.py 결과.xlsx   (sample_pair 6 25 사설, pilot_r5 다음, 프로젝트 루트에서)
완화: 확실성을 낮추는 표현만 기록한다. 제외: 정도 표현, 부정 의문, 앞일을 말하는 단순한 '-ㄹ 것이다'와 '-ㄹ지라'. 현재나 과거의 일을 짐작하는 '-ㄹ 것이다'와 '-리라'는 포함한다.
"""
import sys
from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parent.parent / 'data/pilot'
W, N, U = '필자', '명시 출처', '불특정 출처'
IN, OUT = '관계 안', '관계 밖'
FU, GU, CA, RE, EV = '전망', '추정', '원인', '책임', '평가'
EXC = {5: '지식 설명문', 13: "'ᄭᆞᄃᆞᆰ'이 이유를 가리키는 명사임", 16: '지식 설명문', 24: "'인ᄒᆞ야'가 '이어서'의 뜻임", 43: "'원인'이 이유를 가리키는 명사임"}
UNUSED = [56, 57, 58]
# 번호: (귀속 방식, 출처 표현, 비난 대상, 비난 위치, 칭송 대상, 요구 표현, [(완화 표현, 말한 이, 완화 대상)])
A = {
1: (W,'','돈과 벼슬로 남의 재산을 빼앗는 사람들',OUT,'','',[]), 2: (W,'','동양 사람',IN,'서양 사람','',[]), 3: (W,'','','','','신문을 보게 ᄒᆞ여',[]),
4: (N,'본회에셔','간역과 정부 대신',OUT,'','ᄉᆞᄒᆡᆨ 졍법ᄒᆞ시기를 쳥ᄒᆞᄂᆞᆫ',[('잇스리라',N,GU),('혜아릴 바이 잇슬 터인',N,GU),('ᄉᆡᆼ각건ᄃᆡ',N,GU)]),
6: (W,'','','','','',[('쥴로 우리가 밋ᄂᆞᆫ',W,FU)]), 7: (U,'엇던 사ᄅᆞᆷ은 말하기를','','','','',[]),
8: (W,'','일본',OUT,'','속히 의향을 곳쳐',[('무방ᄒᆞᆯ 듯ᄒᆞ거니와',W,EV)]), 9: (W,'','대한 인민',IN,'','',[]), 10: (W,'','','','인관과 서조','',[]),
11: (W,'','호적을 하지 않는 사람들',OUT,'','',[]), 12: (W,'','','','','',[]), 14: (W,'','대한 백성',OUT,'','',[]), 15: (W,'','','','','',[]),
17: (W,'','대한 정부',IN,'','탓ᄒᆞ지 말지어다',[]), 18: (N,'로인이 ᄀᆞᆯᄋᆞᄃᆡ','','','','',[]), 19: (W,'','','','','서로 일심ᄒᆞ여야',[]),
20: (W,'','','','','',[('변ᄒᆞᆯ넌지도 모르겟고',W,FU),('되기 쉬운ᄃᆡ',W,FU)]), 21: (W,'','집 주인(비유)',OUT,'','',[]),
22: (W,'','','','영국 여황','',[('승인ᄒᆞ여 줄 듯ᄒᆞ니',W,FU),('ᄭᅳᆺ이 날 듯ᄒᆞ더라',W,FU)]), 23: (W,'','','','워싱턴','',[]),
25: (W,'','우리나라',OUT,'','원망들 말지어다',[]), 26: (W,'','옛글만 받든 사람들',IN,'','',[]), 27: (W,'','집권한 대신들',OUT,'','쓰지 말며',[]),
28: (W,'','대한 정부',IN,'','',[('반ᄃᆡᄒᆞᆷ인 듯ᄒᆞ나',W,EV),('렴려 업지 아니ᄒᆞ니',W,FU)]), 29: (W,'','백성',IN,'','',[]),
30: (W,'','한국 사회',OUT,'제복 입은 사람들','평가를 해야 한다',[]), 31: (W,'','전두환',OUT,'','모습을 보여 줘야 한다',[]), 32: (W,'','교육 당국',OUT,'','노력을 지속해야 한다',[]),
33: (W,'','댓글을 쓴 사람들',IN,'','',[]), 34: (W,'','정부',IN,'','사실을 알아야 한다',[('그다지 좋게 보이지 않는다',W,RE)]),
35: (N,'말을 빌리면','정부',OUT,'','',[('나올 만하다',W,RE),('받고 있는 셈이다',W,EV),('고 할 수 있다',W,CA),('추락할 것으로 전망했다',N,FU)]),
36: (W,'','야당',OUT,'','속도를 내야 할 것이다',[('포기하는 듯한',W,RE)]), 37: (W,'','한총련',IN,'','촉구하는 게 먼저여야 한다',[]), 38: (W,'','','','','',[('바뀔 수 있다',W,FU)]),
39: (W,'','더불어민주당',OUT,'소비자와 농가','없어야 한다',[('우려가 없지 않다',W,FU),('개연성이 농후하다',W,FU)]),
40: (W,'','민정수석실과 논문 책임자',OUT,'','',[('불러일으킬 수 있다',W,RE),('가능성이 높다',W,GU),('추론을 가능케 한다',W,RE),('쓰인 셈이다',W,RE)]),
41: (N,'법원은','정부',IN,'','자제하는 것이 안전하다',[('약화시킬까 우려되는',W,FU),('예상되는',W,FU),('쏟아질 수 있다고 전망한다',N,FU)]), 42: (W,'','집권 여당',OUT,'','',[('예상되고 있다',W,FU)]),
44: (W,'','조선의 지배층과 유학자',IN,'','',[]), 45: (W,'','보건복지가족부',IN,'','',[]), 46: (W,'','문재인 정부',IN,'','치중해야 한다',[('될 것으로 보인다',W,FU)]),
47: (W,'','지방자치단체',IN,'','',[('방안인 셈이다',W,EV),('시행될지 의문이다',W,FU),('쉽지 않다고 본다',W,FU)]), 48: (U,'해석이 나온다','일본 정부',IN,'','머리를 맞대야 한다',[('될까 우려스럽다',W,FU),('농락한 셈이다',W,RE)]),
49: (N,'관광업계가 주장하듯이','정부와 관광업계',OUT,'','서둘러야 한다',[]), 50: (W,'','문재인 대통령과 강 후보자',IN,'','말해서는 안 된다',[('넘어갈 수도 있다',W,RE)]), 51: (W,'','민주당',OUT,'','강구해야 마땅하다',[]),
52: (W,'','정부',IN,'','',[('없을 만도 하다',W,GU),('때문일 것이다',W,CA),('수 있다고 본다',N,EV)]), 53: (U,'일각에서는','대통령과 국가안보실장',IN,'','',[('셈이 됐다',W,RE),('안이해 보인다',W,RE)]),
54: (W,'','법원',OUT,'','',[('놓칠 수 있다는 우려',U,FU)]), 55: (W,'','교사',IN,'','서둘러야 한다',[('전적으로 교사 탓이라고 할 수는 없지만',W,CA),('부인하지 않을 것이다',W,GU)]),
}
s = pd.read_csv(P / 'sample_r6.csv', dtype=str).fillna('')
s['n'] = s.id.str[3:].astype(int)
assert set(A) | set(EXC) | set(UNUSED) == set(s.n) and not set(A) & set(EXC)
flat = lambda *x: ' '.join(' '.join(x).split()).replace(' / ', ' ')
rows, hed = [], []
for r in s[s.n.isin(A)].itertuples():
    q, src, bl, at, pr, de, hs = A[r.n]; t = flat(r.before, r.hit, r.after)
    for x in (src, de, *(h[0] for h in hs)): assert x in t, (r.id, x)
    assert bool(bl) == bool(at) and (q == W) == (src == ''), r.id
    o = f'{r.before} ▶{r.hit}◀ {r.after}'
    rows.append((r.id, r.period, r.genre, r.paper, r.date[:10], r.form, q, src, '; '.join(h[0] for h in hs if h[2] == CA), '; '.join(h[0] for h in hs), bl, at, pr, de, '', r.title, o))
    hed += [(r.id, r.period, r.paper, r.date[:10], *h, r.title, o) for h in hs]
p5 = pd.read_csv(P / 'annotation_r5_v1.1.csv', dtype=str).fillna('')
d = pd.DataFrame(rows, columns=p5.columns)
h = pd.DataFrame(hed, columns=['표본 번호', '시기', '신문', '날짜', '완화 표현', '말한 이', '완화 대상', '표제', '원문'])
assert (d.groupby('시기').size() == 25).all()
d.to_csv(P / 'annotation_r6_v1.2.csv', index=False, encoding='utf-8-sig'); h.to_csv(P / 'hedges_r6_v1.2.csv', index=False, encoding='utf-8-sig')
x = s[s.n.isin(EXC)]
pd.DataFrame({'표본 번호': x.id, '시기': x.period, '갈래': x.genre, '제외 이유': x.n.map(EXC)}).to_csv(P / 'excluded_r6.csv', index=False, encoding='utf-8-sig')


def table(y):
    g = y.groupby('시기', sort=False)
    has = lambda c: g[c].apply(lambda v: (v != '').sum())
    return pd.DataFrame({'판정': g.size(), '필자가 직접 주장': g['귀속 방식'].apply(lambda v: (v == W).sum()), '인과 주장 완화': has('인과 주장의 완화 표현'), '문맥 완화': has('문맥의 완화 표현'),
                         '비난': has('비난 대상'), '칭송': has('칭송 대상'), '본문의 요구': has('요구나 제재 표현') - has('요구 위치')})


both = pd.concat([p5[p5['갈래'] == '사설'], d])
t = pd.concat([table(p5[p5['갈래'] == '사설']).assign(차수='5차'), table(d).assign(차수='6차'), table(both).assign(차수='5차와 6차')]).reset_index()
t = t[['차수', *[c for c in t if c != '차수']]]
c = h.groupby(['시기', '말한 이', '완화 대상'], sort=False).size().rename('건수').reset_index()
print(t.to_string()); print(h.groupby(['완화 대상', '시기']).size().unstack(fill_value=0)); print(h.groupby(['말한 이', '시기']).size().unstack(fill_value=0))
print('책임을 완화한 기사', h[h['완화 대상'] == RE].groupby('시기')['표본 번호'].nunique().to_dict(), '글자 수', d.assign(k=d['원문'].str.len()).groupby('시기').k.sum().to_dict())
print(pd.crosstab([both['시기'], both['비난 대상'] != ''], both['문맥의 완화 표현'] != ''))
print('신문', both.groupby(['시기', '신문'])['문맥의 완화 표현'].agg(lambda v: f'{(v != "").sum()}/{len(v)}').to_dict())
with pd.ExcelWriter(sys.argv[1]) as w:
    for n, y in (('비교', t), ('완화 대상', c), ('완화 표현', h), ('판정', d)): y.to_excel(w, sheet_name=n, index=False)
