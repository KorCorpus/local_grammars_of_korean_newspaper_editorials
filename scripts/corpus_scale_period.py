"""역사 자료 말뭉치 두 종(세종 3쇄, 국립국어원 2025)의 연대와 규모를 집계해 HTML 보고서를 만든다.

실행: python3 -I scripts/corpus_scale_period.py   (프로젝트 루트에서)
- 세종: 말뭉치목록_역사.xls의 세 시트(미정제 원시, 정제 원시, 형태 분석). 시기는 '분류 기호' 둘째 자리(구축 지침 1.2.2).
- 국립국어원: XML 620개. 어절 수는 <sent> 요소 본문을 공백으로 나눈 수.
"""
import collections, glob, html, json, re, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SJ = ROOT / "raw/sejong_2020"
NK = ROOT / "raw/nikl_2025_v1.0/xml"
OUT = ROOT / "reports/corpus_scale_period_20261215.html"

# 구축 지침 1.2.2 시기 코드
PERIOD = {"1": "11세기 이전", "2": "12세기", "3": "13세기", "4": "14세기", "5": "15세기", "6": "16세기",
          "7": "17세기", "8": "18세기", "9": "19세기", "A": "20세기", "0": "연대 불명, 혼합"}
ORDER = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "A", "0"]
SHEETS = {"DVD용_미정제원시": ("미정제 원시", "raw_unrefined/txt"),
          "DVD용_정제원시": ("정제 원시", "raw_refined/txt"),
          "DVD용_형태분석": ("형태 분석", "morph/txt")}
README_TOTAL = {"미정제 원시": 11957820, "정제 원시": 1081497, "형태 분석": 632108}  # README.pdf (2020.11 기준)


def year_century(s):
    """출판 연도에서 첫 네 자리 연도를 찾아 세기 코드로. 1946년 이후는 현대 영인본 연도로 보고 제외."""
    m = re.search(r"(1[0-9]{3})", str(s))
    if not m or int(m.group(1)) > 1945:
        return None
    y = int(m.group(1))
    c = (y - 1) // 100 + 1
    return "A" if c == 20 else str(c - 10) if 11 <= c <= 19 else None


def sejong():
    rows, checks = [], []
    xls = pd.read_excel(SJ / "docs/sejong_2020_file_list.xls", sheet_name=None)
    for sheet, (name, sub) in SHEETS.items():
        df = xls[sheet]
        df.columns = [str(c).strip() for c in df.columns]
        df = df[df["어절 수"].notna() & df["분류 기호"].notna()]  # 마지막 '총 어절 수' 행 제외
        files = {p.stem.upper() for p in (SJ / sub).glob("*.txt")}
        key = "주석파일명" if name == "형태 분석" else "원시파일명"
        listed = set(df[key].astype(str).str.upper())
        assert int(df["어절 수"].sum()) == README_TOTAL[name], (name, df["어절 수"].sum())
        checks.append({"하위 말뭉치": name, "목록": len(df), "TXT 파일": len(files),
                       "목록에만": sorted(listed - files), "파일에만": sorted(files - listed)})
        for d in df.to_dict("records"):
            code = str(d["분류 기호"]).strip().upper()
            p = code[1] if len(code) > 1 else "?"
            p = "0" if p == "O" else p  # 'PO'는 'P0'의 오기로 본다
            rows.append({"말뭉치": "세종", "하위": name, "파일": str(d[key]), "자료명": str(d["자료명"]),
                         "연도": str(d["출판 연도"]), "분류 기호": code, "시기": PERIOD.get(p, "코드 오류"),
                         "p": p, "어절": int(d["어절 수"]), "연도 세기": year_century(d["출판 연도"])})
    return rows, checks


def nikl():
    rows = []
    for f in sorted(NK.glob("*.xml")):
        s = f.read_text(encoding="utf-8")
        title = re.search(r'<title lang="kor">(.*?)</title>', s).group(1)
        date = re.search(r"<titleStmt>.*?<date>(.*?)</date>", s, re.S).group(1)
        kind = {"제국신문": "신문(제국신문)", "학술지 『한글』": "학술지(한글)"}.get(title, "신소설")
        body = s.split("</teiHeader>", 1)[1]
        sents = [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<sent\b[^>]*>(.*?)</sent>", body, re.S)]
        rows.append({"말뭉치": "국립국어원", "하위": kind, "파일": f.stem, "자료명": title, "연도": date[:10],
                     "y": int(date[:4]), "문장": len(sents), "어절": sum(len(x.split()) for x in sents)})
    return rows


def fmt(n):
    return f"{n:,}"


def table(head, body, num_cols=(), cls=""):
    h = "".join(f"<th>{html.escape(x)}</th>" for x in head)
    b = "".join("<tr>" + "".join(
        f'<td class="{"n" if i in num_cols else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in body)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def main():
    sj, checks = sejong()
    nk = nikl()
    assert len(nk) == 620
    subs = list(README_TOTAL)

    # 1. 개요
    sj_tot = sum(r["어절"] for r in sj)
    ov = []
    for s in subs:
        g = [r for r in sj if r["하위"] == s]
        ov.append(["세종 3쇄(2020)", s, fmt(len(g)), fmt(sum(r["어절"] for r in g))])
    nk_tot = sum(r["어절"] for r in nk)
    ov.append(["국립국어원 2025", "원시", fmt(len(nk)), fmt(nk_tot)])
    t_over = table(["말뭉치", "주석 단계", "텍스트 수", "어절 수"], ov, num_cols=(2, 3))

    # 2. 세종 시기별
    body = []
    for p in ORDER:
        cells, any_ = [PERIOD[p]], False
        for s in subs:
            g = [r for r in sj if r["하위"] == s and r["p"] == p]
            any_ |= bool(g)
            cells += [fmt(len(g)) if g else "", fmt(sum(r["어절"] for r in g)) if g else ""]
        if any_:
            body.append(cells)
    bad = [r for r in sj if r["p"] not in PERIOD]
    if bad:
        body.append(["코드 오류"] + sum(([fmt(len([r for r in bad if r["하위"] == s])) or "",
                                       fmt(sum(r["어절"] for r in bad if r["하위"] == s))] for s in subs), []))
    body.append(["합계"] + sum(([fmt(len([r for r in sj if r["하위"] == s])),
                               fmt(sum(r["어절"] for r in sj if r["하위"] == s))] for s in subs), []))
    head2 = ["시기"] + sum(([f"{s} 텍스트", f"{s} 어절"] for s in subs), [])
    t_sj = table(head2, body, num_cols=range(1, 7), cls="total")

    # 3. 국립국어원 자료 유형별, 연도별
    body = []
    for k in ["신문(제국신문)", "신소설", "학술지(한글)"]:
        g = [r for r in nk if r["하위"] == k]
        ds = sorted(r["연도"] for r in g)
        body.append([k, f"{ds[0]} ~ {ds[-1]}", fmt(len(g)), fmt(sum(r["문장"] for r in g)), fmt(sum(r["어절"] for r in g))])
    body.append(["합계", "", fmt(len(nk)), fmt(sum(r["문장"] for r in nk)), fmt(nk_tot)])
    t_nk = table(["자료 유형", "발간일 범위", "건수", "문장 수", "어절 수"], body, num_cols=(2, 3, 4), cls="total")
    yc = collections.defaultdict(lambda: [0, 0])
    for r in nk:
        yc[(r["y"], r["하위"])][0] += 1
        yc[(r["y"], r["하위"])][1] += r["어절"]
    t_year = table(["연도", "자료 유형", "건수", "어절 수"],
                   [[str(y), k, fmt(v[0]), fmt(v[1])] for (y, k), v in sorted(yc.items())], num_cols=(2, 3))

    # 4. 확인 사항
    mism = [r for r in sj if r["연도 세기"] and r["p"] in PERIOD and r["p"] != "0" and r["연도 세기"] != r["p"]]
    t_mis = table(["하위 말뭉치", "파일", "자료명", "출판 연도", "분류 기호", "코드상 시기", "연도상 시기", "어절 수"],
                  [[r["하위"], r["파일"], html.escape(r["자료명"]), html.escape(r["연도"]), r["분류 기호"], r["시기"],
                    PERIOD[r["연도 세기"]], fmt(r["어절"])] for r in mism], num_cols=(7,))
    t_chk = table(["하위 말뭉치", "목록 텍스트 수", "TXT 파일 수", "목록에만 있는 파일", "파일만 있는 항목"],
                  [[c["하위 말뭉치"], fmt(c["목록"]), fmt(c["TXT 파일"]), ", ".join(c["목록에만"]) or "없음",
                    ", ".join(c["파일에만"]) or "없음"] for c in checks], num_cols=(1, 2))

    # 5. 전체 목록(정렬, 필터)
    detail = [{"말뭉치": r["말뭉치"], "하위": r["하위"], "파일": r["파일"], "자료명": r["자료명"],
               "연도": r["연도"], "시기": r.get("시기", "20세기"), "어절": r["어절"]} for r in sj + nk]

    stats = {"sj_tot": sj_tot, "nk_tot": nk_tot, "n_mis": len(mism)}
    page = TEMPLATE.format(t_over=t_over, t_sj=t_sj, t_nk=t_nk, t_year=t_year, t_mis=t_mis, t_chk=t_chk,
                           n_mis=len(mism), data=json.dumps(detail, ensure_ascii=False), n_all=fmt(len(detail)))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    print(OUT, stats, file=sys.stderr)


TEMPLATE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>역사 자료 말뭉치 연대와 규모</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css">
<style>
:root{{--ink:#3d3f42;--sub:#4b5d6b;--line:#d9d8d2;--warm:#efeee9;--main:#2b4a8f}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Pretendard,system-ui,sans-serif;color:var(--ink);background:#fff;line-height:1.6}}
main{{max-width:1080px;margin:0 auto;padding:40px 24px 80px}}
h1{{font-size:26px;margin:0 0 4px}}
.meta{{color:var(--sub);font-size:14px;margin:0 0 32px}}
h2{{font-size:19px;margin:44px 0 6px;padding-bottom:6px;border-bottom:1px solid var(--line)}}
h3{{font-size:16px;margin:24px 0 8px}}
p,li{{font-size:15px}}
ul{{padding-left:20px;margin:8px 0}}
.wrap{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}
th{{background:var(--ink);color:#fff;font-weight:600;padding:8px 10px;text-align:center;vertical-align:middle;white-space:nowrap}}
td{{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:middle;white-space:nowrap}}
td.n{{text-align:right;white-space:nowrap}}
table.total tbody tr:last-child td{{font-weight:700;background:var(--warm)}}
.src{{color:var(--sub);font-size:13px;margin:6px 0 0}}
.bar{{display:flex;gap:12px;align-items:center;margin:8px 0;flex-wrap:wrap}}
.bar input,.bar select{{height:36px;font:inherit;font-size:14px;padding:0 10px;border:1px solid var(--line);border-radius:4px}}
.bar input{{width:240px}}
.bar span{{font-size:14px;color:var(--sub)}}
.box{{max-height:560px;overflow:auto;border:1px solid var(--line)}}
.box th{{position:sticky;top:0}}
#list th{{position:sticky;top:0;cursor:pointer;user-select:none}}
#list th[data-dir="asc"]::after{{content:" ▲";font-size:10px}}
#list th[data-dir="desc"]::after{{content:" ▼";font-size:10px}}
</style></head><body><main>
<h1>역사 자료 말뭉치 연대와 규모</h1>
<p class="meta">2026.12.15 작성. 대상: 21세기 세종계획 역사 자료 말뭉치(2020.11, 3쇄), 국립국어원 국어 역사 자료 말뭉치 2025(버전 1.0)</p>

<h2>1. 개요</h2>
<div class="wrap">{t_over}</div>
<ul>
<li>세종: 주로 15세기부터 20세기 전반까지의 문헌. 텍스트 수와 어절 수는 <code>말뭉치목록_역사.xls</code>의 값이며, 하위 말뭉치별 합계는 <code>README.pdf</code>(2020.11 기준)의 수치와 일치합니다.</li>
<li>국립국어원: 1901년부터 1956년까지의 신문, 신소설, 학술지. 어절 수는 XML의 <code>&lt;sent&gt;</code> 요소 본문을 공백으로 나누어 직접 계산했습니다.</li>
<li>세 하위 말뭉치는 서로 겹치는 문헌이 있으므로 세종의 어절 수를 더하면 중복이 생깁니다.</li>
</ul>

<h2>2. 세종 3쇄: 시기별 규모</h2>
<div class="wrap">{t_sj}</div>
<p class="src">시기: 목록의 ‘분류 기호’ 둘째 자리. 구축 지침(<code>역사자료말뭉치_구축지침.hwp</code>) 1.2.2의 코드(1~9: 11~19세기, A: 20세기, 0: 연대 불명 및 혼합)를 따랐습니다. ‘PO’는 ‘P0’의 오기로 보았습니다.</p>
<ul>
<li>‘11세기 이전’ 18건과 ‘12세기’ 2건은 출판 연도가 1887~1923년인 성경, 신학월보, 매일신문 등이므로 분류 기호가 잘못 부여된 것으로 보입니다. 원자료의 분류 기호를 고치지 않고 그대로 집계했습니다.</li>
</ul>

<h2>3. 국립국어원 2025: 자료 유형별 규모</h2>
<div class="wrap">{t_nk}</div>
<h3>연도별</h3>
<div class="wrap">{t_year}</div>
<p class="src">발간일: 각 XML의 <code>titleStmt/date</code>.</p>

<h2>4. 확인 사항</h2>
<h3>분류 기호의 시기와 출판 연도가 어긋나는 항목 ({n_mis}건)</h3>
<p>출판 연도가 1945년 이전인 항목 가운데 분류 기호의 시기와 연도의 세기가 다른 항목입니다. 1946년 이후 연도는 현대 영인본이나 교주본의 간행 연도일 가능성이 높아 비교하지 않았습니다.</p>
<ul>
<li>분류 기호는 작품의 성립 시기를, 출판 연도는 입력 대상 판본이나 수록 자료집의 연도를 나타낼 수 있으므로 어긋남이 곧 오류는 아닙니다(예: 17세기 작품의 19세기 필사본).</li>
<li>이 항목들은 2절 표에서 분류 기호대로 집계되어 있습니다.</li>
</ul>
<div class="box">{t_mis}</div>
<h3>목록과 파일의 대응</h3>
<div class="wrap">{t_chk}</div>

<h2>5. 전체 목록</h2>
<div class="bar">
<select id="fc"><option value="">말뭉치 전체</option><option>세종</option><option>국립국어원</option></select>
<input id="fq" type="search" placeholder="자료명, 파일, 시기 검색">
<span id="cnt"></span>
</div>
<div id="list" class="box"><table><thead><tr>
<th data-k="말뭉치">말뭉치</th><th data-k="하위">구분</th><th data-k="파일">파일</th><th data-k="자료명">자료명</th>
<th data-k="연도">출판 연도</th><th data-k="시기">시기</th><th data-k="어절">어절 수</th></tr></thead><tbody id="tb"></tbody></table></div>
<p class="src">전체 {n_all}건. 머리를 누르면 정렬됩니다.</p>
</main>
<script>
const D={data};
let key=null,dir=1;
const esc=s=>String(s).replace(/[&<>]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;'}})[c]);
function draw(){{
  const q=document.getElementById('fq').value.trim(),c=document.getElementById('fc').value;
  let r=D.filter(x=>(!c||x.말뭉치===c)&&(!q||[x.자료명,x.파일,x.시기,x.연도,x.하위].join(' ').includes(q)));
  if(key)r=[...r].sort((a,b)=>(key==='어절'?a[key]-b[key]:String(a[key]).localeCompare(String(b[key]),'ko'))*dir);
  document.getElementById('tb').innerHTML=r.map(x=>`<tr><td>${{x.말뭉치}}</td><td>${{x.하위}}</td><td>${{x.파일}}</td><td>${{esc(x.자료명)}}</td><td>${{esc(x.연도)}}</td><td>${{x.시기}}</td><td class="n">${{x.어절.toLocaleString()}}</td></tr>`).join('');
  document.getElementById('cnt').textContent=r.length.toLocaleString()+'건';
}}
document.querySelectorAll('#list th').forEach(th=>th.onclick=()=>{{
  dir=key===th.dataset.k?-dir:1;key=th.dataset.k;
  document.querySelectorAll('#list th').forEach(t=>t.removeAttribute('data-dir'));
  th.dataset.dir=dir>0?'asc':'desc';draw();
}});
document.getElementById('fq').oninput=draw;document.getElementById('fc').onchange=draw;draw();
</script></body></html>"""

if __name__ == "__main__":
    main()
