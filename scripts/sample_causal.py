"""인과 접속 표현이 든 기사에서 시험 주석 표본을 무작위로 뽑는다.

실행: uv run --with pandas python -I scripts/sample_causal.py [차수] [건수]   (프로젝트 루트에서, 기본값 1 30)
입력: data/newspaper/units.csv, documents.csv (is_primary만. 광고, 관보, 제호, 한문 문장 제외)
출력: data/pilot/sample_r{차수}.csv, data/pilot/connective_counts.csv
방법: 접속 표현 출현 하나가 추출 단위이고 확률은 모두 같다. 한 기사에서 하나만 뽑는다.
      난수 씨앗은 20261216 + 차수이며, 앞 차수에서 뽑은 기사는 제외한다.
      기사 구분 기호가 없는 신문(독립신문 등)은 난 전체가 한 기사로 잡힌다.
한계: 표지 없는 인과와 중의적인 '-니', '-어셔', '-ᄒᆞᆫ즉'은 모집단에 없다.
"""
import re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/pilot'
WINDOW = 12  # 표지 앞뒤로 보여 줄 단위 수(기사 경계를 넘지 않음)
FORMS = {
    '고로': r'(?<![변보참])고로(?![가-힣ᄀ-ᇿ])',
    '연고': r'연고(?=$|[\sㅣᅵᅟ]|[라를로가ᄂ는인이오요뇨니도업ᄅ])',
    '인ᄒᆞ야': r'(?<![가-힣ᄀ-ᇿ])인(?:ᄒᆞ|하)[야여]',
    'ᄭᆞᄃᆞᆰ': r'ᄭ[ᆞᅡ](?:ᄃᆞ[ᆰᆨᆯ]|닭)',
    '-ㅁ으로': r'(?:ᄒᆞᆷ|(?<!군)함|슴|(?<!말)ᄉᆞᆷ|됨|[그이]럼)으로(?![가-힣ᄀ-ᇿ])|[그이]러므로',
    '말ᄆᆡ암아': r'말(?:ᄆᆡ|미)암',
    'ᄯᅢ문': r'(?:ᄯ[ᅢᆡ]|때)문',
    '덕': r'(?<![가-힣ᄀ-ᇿ])덕(?:으로|분에|ᄐᆡᆨ(?:으로|에))',
    '탓': r'탓(?:시|이|스로|슬)',
    '소치': r'(?<![가-힣ᄀ-ᇿ])소치[로라]',
}


def load():
    u = pd.read_csv(ROOT / 'data/newspaper/units.csv', low_memory=False)
    d = pd.read_csv(ROOT / 'data/newspaper/documents.csv')[['doc_id', 'paper', 'date']]
    u = u[u.is_primary & (u.lang != 'chi')].merge(d, on='doc_id')
    u['section'] = u.section.fillna('')
    u['text'] = u.text.fillna('')
    u = u[~u.section.str.contains('광고|관보|제호|고ᄇᆡᆨ')].reset_index(drop=True)
    new = ((u.doc_id != u.doc_id.shift()) | (u.section != u.section.shift())
           | u.sent_type.fillna('').str.startswith('title') | u.text.str.match(r'\s*[○●◯◎]'))
    u['article'] = new.cumsum()
    return u


def hits(u):
    rows = [(i, name) for name, p in FORMS.items() for i in u.index[u.text.str.contains(p)]]
    return pd.DataFrame(rows, columns=['row', 'form']).sort_values(['row', 'form']).reset_index(drop=True)


def main(rnd=1, n=30):
    if rnd > 1:  # 1차에서 발견: 'ᄌᆞ고로(自古로)'는 인과가 아니고, '연괴라'는 '연고ㅣ라'의 이표기이다
        FORMS['고로'] = FORMS['고로'].replace('(?<!', '(?<!ᄌᆞ)(?<!', 1)
        FORMS['연고'] += '|연괴(?![가-힣ᄀ-ᇿ]{3})'
    if rnd > 3:  # 3차에서 발견: '광고로'
        FORMS['고로'] = FORMS['고로'].replace('변보참', '변보참광')
    u, OUTF = load(), OUT / f'sample_r{rnd}.csv'
    if OUTF.exists():
        sys.exit(f'이미 있음: {OUTF}')
    h = hits(u)
    h['article'] = u.article.loc[h.row].values
    h['paper'] = u.paper.loc[h.row].values
    pd.crosstab(h.form, h.paper, margins=True, margins_name='합계').to_csv(
        OUT / 'connective_counts.csv', encoding='utf-8-sig')
    key = u.doc_id + '|' + u.unit_no.astype(str)
    used = set()
    for f in OUT.glob('sample_r*.csv'):
        old = pd.read_csv(f)
        used |= set(u.article[key.isin(old.doc_id + '|' + old.unit_no.astype(str))])
    s = h[~h.article.isin(used)].sample(frac=1, random_state=20261216 + rnd).drop_duplicates('article').head(n)
    out = []
    for k, r in enumerate(s.itertuples(), 1):
        a = u[u.article == r.article]
        pos = a.index.get_loc(r.row)
        c = u.loc[r.row]
        out.append({'id': f'R{rnd}-{k:02d}', 'paper': c.paper, 'date': c.date, 'section': c.section, 'form': r.form,
                    'before': ' / '.join(a.text.iloc[max(0, pos - WINDOW):pos]), 'hit': c.text,
                    'after': ' / '.join(a.text.iloc[pos + 1:pos + 1 + WINDOW]),
                    'article_units': len(a), 'doc_id': c.doc_id, 'unit_no': c.unit_no})
    out = pd.DataFrame(out)
    assert len(out) == n and out.duplicated(['doc_id', 'unit_no']).sum() == 0
    out.to_csv(OUTF, index=False, encoding='utf-8-sig')
    print(f'모집단 {len(h)}건, 기사 {h.article.nunique()}건, 표본 {len(out)}건')


if __name__ == '__main__':
    main(*map(int, sys.argv[1:]))
