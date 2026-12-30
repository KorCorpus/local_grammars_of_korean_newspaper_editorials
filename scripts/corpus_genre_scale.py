"""역사 자료 말뭉치 4종(세종 3쇄, 국립국어원 2023, 2024, 2025)을 대분류, 중분류별로 나누어 어절 수를 세고 HTML 보고서를 만든다.

실행: uv run --with pandas --with xlrd python -I scripts/corpus_genre_scale.py   (프로젝트 루트에서)
- 분류 체계: 세종 구축 지침(raw/sejong_2020/docs/sejong_2020_guidelines.hwp) 1.2.2의 파일 이름 코드.
  셋째 자리(문헌 성격)를 대분류, 넷째 자리(텍스트 유형)를 중분류로 삼는다.
- 세종: 파일 이름(형태 분석은 '원시파일명')의 둘째~넷째 자리. 목록의 '분류 기호' 열은 오기가 많아 쓰지 않는다.
  어절 수는 sejong_2020_file_list.xls의 값.
- 국립국어원: XML에 분류 코드가 없으므로 다음 순서로 정한다.
  1) 세종 본문 대조: 한글, 한자만 남긴 12자 연쇄가 세종 파일과 겹치는 비율(coverage)이 MIN_COV 이상이면 가장 많이 겹친 세종 파일의 코드.
  2) 같은 문헌: 제목 줄기가 같은 파일이 1)로 분류되었으면 그 코드(다수결).
  3) 제목 규칙: 아래 RULES. 같은 작품이 세종 목록에 있으면 세종의 분류를 따랐다.
  어절 수는 <sent> 요소 본문을 공백으로 나눈 수(lang="chi" 문장 포함). 한국어 어절은 lang="chi"가 아닌 문장만 센다.
"""
import collections, html, json, re, sys, unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SJ = ROOT / "raw/sejong_2020"
NK = {"2023": ROOT / "raw/nikl_2023_v2.0/xml", "2024": ROOT / "raw/nikl_2024_v1.0/xml", "2025": ROOT / "raw/nikl_2025_v1.0/xml"}
OUT = ROOT / "reports/corpus_genre_scale_20261215.html"
CSV = ROOT / "data/corpus_genre_files.csv"

NATURE = {"A": "한문 자료", "B": "원국문본", "C": "언해/번역 자료", "D": "음역 자료", "E": "이두 자료",
          "F": "구결 자료", "G": "향찰 자료", "Z": "기타"}
TYPE = {"A": "시가류", "B": "소설류", "C": "산문기록류", "D": "종교서류", "E": "기술서류", "F": "역학서류",
        "G": "교민서류", "H": "역사서류", "I": "운서류", "J": "사서(辭書)류", "K": "언간 및 문서류", "Z": "기타"}
SHEETS = {"DVD용_미정제원시": ("세종 미정제 원시", "원시파일명"), "DVD용_정제원시": ("세종 정제 원시", "원시파일명"),
          "DVD용_형태분석": ("세종 형태 분석", "원시파일명")}
CORPORA = ["세종 미정제 원시", "세종 정제 원시", "세종 형태 분석", "국립국어원 2023", "국립국어원 2024", "국립국어원 2025"]
K, STEP, MIN_COV = 12, 7, 0.05

# 제목 규칙: (정규식, 코드). 세종에 같은 작품이 있으면 그 분류를 따름(언간 BC, 판소리 BB, 신소설 BB, 신문 BC, 삼국지 BB).
# FIRST_RULES는 세종 본문 대조보다 먼저 적용한다(제국신문이 신학월보와 일부 기사가 겹쳐 오분류되는 것을 막음).
FIRST_RULES = [(r"언간", "BC"), (r"제국신문|독립신문|매일신문|회보", "BC"), (r"학술지", "BZ")]
RULES = FIRST_RULES + [
    (r"판소리", "BB"), (r"국문교서", "BG"),
    (r"^(귀의성|애국부인전|금수회의록|설중매|은세계|치악산|혈의누|자유종|모란병|추월색|황금탑|금의쟁성|금강문|안의성|추천명월)$", "BB"),  # 2024 신소설
    (r"삼국[지디]|산양대전|을병연", "BB"), (r"樂隱別曲|별곡", "BA"), (r"안민학애도문", "BC"),
    (r"사전|辭典|한영자전|字典|語錄解|어록해", "ZJ"),
    (r"노걸대|老乞大|박통사|노박집람|倭語類解|왜어유해", "CF"),
    (r"구급간이방|신선태을자금단|醫宗損益|濟衆新編|창진방|무예", "CE"),
    (r"소학|삼강행실|명의록|교서|類合|初學要選|正蒙類語|蒙喩篇", "CG"),
    (r"금강경|월인석보|법보단경|수심결|몽산|반야심경|법집별행록|부모은중경|시식문|상원사|십현담|영험약초|"
     r"장수멸죄|진언|초발심|안락국|家禮|시석의", "CD"),
]
SINSOSEOL_2025 = "BB"  # 2025의 제목이 제국신문, 한글이 아닌 파일은 신소설(설명서: 신소설 11종)


def stream(s):
    s = unicodedata.normalize("NFKC", re.sub(r"<[^>]+>", " ", s))
    return "".join(re.findall(r"[가-힣一-鿿]", s))


def stem(t):
    t = re.sub(r"\s+", "", re.sub(r"<!--.*?-->", "", t))
    return re.split(r"권|卷|第|뎨|제\d|_|\(|上|下|\d", t)[0] or t


def sejong():
    rows = []
    xls = pd.read_excel(SJ / "docs/sejong_2020_file_list.xls", sheet_name=None)
    for sheet, (name, key) in SHEETS.items():
        df = xls[sheet]
        df.columns = [str(c).strip() for c in df.columns]
        df = df[df["어절 수"].notna() & df[key].notna()]
        for d in df.to_dict("records"):
            f = str(d[key]).strip()
            code, basis = f[2:4].upper(), "세종 파일 이름"
            if len(f) < 8:  # 형태 분석 4건은 원시파일명이 '?': 목록의 분류 기호 사용
                code, basis = str(d["분류 기호"]).strip()[2:4].upper(), "세종 목록 분류 기호"
            rows.append({"말뭉치": name, "파일": str(d.get("주석파일명", f)) if name.endswith("분석") else f,
                         "자료명": str(d["자료명"]), "연도": str(d["출판 연도"]), "코드": code,
                         "근거": basis, "어절": int(d["어절 수"]), "한국어 어절": None, "세종 대조": ""})
    return rows


def sejong_index():
    idx = collections.defaultdict(set)
    for sub in ["raw_unrefined", "raw_refined", "morph"]:
        for f in (SJ / sub / "txt").glob("*.txt"):
            t = stream(f.read_text(encoding="utf-16", errors="ignore"))
            for i in range(0, len(t) - K, STEP):
                idx[t[i:i + K]].add(f.stem)
    return idx


def nikl(idx, sj_code):
    rows = []
    for year, d in NK.items():
        for f in sorted(d.glob("*.xml")):
            s = f.read_text(encoding="utf-8")
            head, body = s.split("</teiHeader>", 1)
            title = re.search(r"<title(?:\s[^>]*)?>(.*?)</title>", head, re.S).group(1)
            title = unicodedata.normalize("NFKC", re.sub(r"<!--.*?-->", "", title)).strip()  # 호환 한자(U+F900~) 통일
            date = re.search(r"<titleStmt>.*?<date>(.*?)</date>", head, re.S)
            sents = re.findall(r"<sent\b([^>]*)>(.*?)</sent>", body, re.S)
            words = [len(re.sub(r"<[^>]+>", " ", x).split()) for _, x in sents]
            kor = sum(w for (a, _), w in zip(sents, words) if 'lang="chi"' not in a)
            t = stream(body)
            c = collections.Counter(sid for i in range(len(t) - K) for sid in idx.get(t[i:i + K], ()))
            top = c.most_common(1)
            cov = top[0][1] * STEP / max(len(t), 1) if top else 0
            rows.append({"말뭉치": f"국립국어원 {year}", "파일": f.stem, "자료명": title,
                         "연도": date.group(1).strip() if date else "", "어절": sum(words), "한국어 어절": kor,
                         "코드": sj_code[top[0][0].upper()] if cov >= MIN_COV else "",
                         "근거": "세종 본문 대조" if cov >= MIN_COV else "",
                         "세종 대조": f"{top[0][0]} ({min(cov, 1):.0%})" if cov >= MIN_COV else "",
                         "cov": cov, "줄기": stem(title),
                         "표제자": 0 if sents else len(re.findall(r"<(?:c|chr)\b", body))})  # 자서, 운서는 <sent> 없이 표제자 구조
            first = next((c_ for pat, c_ in FIRST_RULES if re.search(pat, title)), None)
            if first:
                rows[-1].update({"코드": first, "근거": "제목 규칙"})
    # 2) 같은 문헌
    vote = collections.defaultdict(collections.Counter)
    for r in rows:
        if r["코드"]:
            vote[(r["말뭉치"], r["줄기"])][r["코드"]] += 1
    for r in rows:
        if not r["코드"] and vote[(r["말뭉치"], r["줄기"])]:
            r["코드"], r["근거"] = vote[(r["말뭉치"], r["줄기"])].most_common(1)[0][0], "같은 문헌의 다른 권"
    # 3) 제목 규칙
    for r in rows:
        if r["코드"]:
            continue
        for pat, code in RULES:
            if re.search(pat, r["자료명"]):
                r["코드"], r["근거"] = code, "제목 규칙"
                break
        else:
            if r["말뭉치"] == "국립국어원 2025":
                r["코드"], r["근거"] = SINSOSEOL_2025, "제목 규칙"
    return rows


def label(code):
    if not code:
        return "미분류", "미분류"
    return NATURE.get(code[0], f"코드 오류({code[0]})"), TYPE.get(code[1], f"코드 오류({code[1]})")


def fmt(n):
    return f"{n:,}" if n else ""


def table(head, body, num_cols=(), cls=""):
    h = "".join(f"<th>{html.escape(x)}</th>" for x in head)
    b = "".join("<tr>" + "".join(
        f'<td class="{"n" if i in num_cols else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in body)
    return f'<table class="{cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def pivot(rows, keyf, keys, valf):
    body = []
    for k in keys:
        g = [r for r in rows if keyf(r) == k]
        if g:
            body.append(list(k) + [fmt(sum(valf(r) for r in g if r["말뭉치"] == c)) for c in CORPORA])
    body.append(["합계"] + [""] * (len(keys[0]) - 1) + [fmt(sum(valf(r) for r in rows if r["말뭉치"] == c)) for c in CORPORA])
    return body


def main():
    sj = sejong()
    sj_code = {r["파일"].upper(): r["코드"] for r in sj}
    nk = nikl(sejong_index(), sj_code)
    assert [sum(r["말뭉치"] == f"국립국어원 {y}" for r in nk) for y in NK] == [1153, 32, 620]
    rows = sj + nk
    for r in rows:
        r["대분류"], r["중분류"] = label(r["코드"])

    big = sorted({r["대분류"] for r in rows}, key=lambda x: list(NATURE.values()).index(x) if x in NATURE.values() else 99)
    mid = sorted({(r["대분류"], r["중분류"]) for r in rows},
                 key=lambda x: (big.index(x[0]), list(TYPE.values()).index(x[1]) if x[1] in TYPE.values() else 99))
    heads = [c.replace("국립국어원 ", "국어원 ") for c in CORPORA]
    w = lambda r: r["어절"]
    n = lambda r: 1
    t_big_w = table(["대분류"] + heads, pivot(rows, lambda r: (r["대분류"],), [(b,) for b in big], w), range(1, 7), "total")
    t_big_n = table(["대분류"] + heads, pivot(rows, lambda r: (r["대분류"],), [(b,) for b in big], n), range(1, 7), "total")
    t_mid_w = table(["대분류", "중분류"] + heads, pivot(rows, lambda r: (r["대분류"], r["중분류"]), mid, w), range(2, 8), "total")
    t_mid_n = table(["대분류", "중분류"] + heads, pivot(rows, lambda r: (r["대분류"], r["중분류"]), mid, n), range(2, 8), "total")

    # 개요
    ov = []
    for c in CORPORA:
        g = [r for r in rows if r["말뭉치"] == c]
        kor = sum(r["한국어 어절"] or 0 for r in g) if c.startswith("국립") else None
        ov.append([c, fmt(len(g)), fmt(sum(r["어절"] for r in g)), fmt(kor) if kor else "—",
                   fmt(sum(r["cov"] >= MIN_COV for r in g)) if c.startswith("국립") else "—"])
    t_over = table(["말뭉치", "파일 수", "어절 수", "한국어 문장 어절 수", "세종과 본문이 겹치는 파일"], ov, (1, 2, 3, 4))

    # 새 말뭉치 내용: 중분류별 주요 문헌(줄기 기준, 어절 상위 5)
    new = []
    for c in ["국립국어원 2023", "국립국어원 2024", "국립국어원 2025"]:
        for m in mid:
            g = [r for r in nk if r["말뭉치"] == c and (r["대분류"], r["중분류"]) == m]
            if not g:
                continue
            works = collections.Counter()
            for r in g:
                works[r["줄기"]] += r["어절"]
            top = ", ".join(html.escape(k) for k, _ in works.most_common(5)) + (f" 외 {len(works) - 5}종" if len(works) > 5 else "")
            new.append([c, m[0], m[1], fmt(len(g)), fmt(sum(r["어절"] for r in g)), top])
    t_new = table(["말뭉치", "대분류", "중분류", "파일 수", "어절 수", "주요 문헌(어절 수 순)"], new, (3, 4), "wide")

    # 확인 사항
    basis = collections.Counter((r["말뭉치"], r["근거"] or "미분류") for r in nk)
    t_basis = table(["말뭉치", "세종 본문 대조", "같은 문헌의 다른 권", "제목 규칙", "미분류"],
                    [[c] + [fmt(basis[(c, b)]) or "0" for b in ["세종 본문 대조", "같은 문헌의 다른 권", "제목 규칙", "미분류"]]
                     for c in CORPORA[3:]], (1, 2, 3, 4))
    ruled = [r for r in nk if r["근거"] in ("제목 규칙", "")]
    ruled = [r for r in ruled if r["자료명"] not in ("제국신문", "학술지 『한글』")]
    t_ruled = table(["말뭉치", "파일", "자료명", "대분류", "중분류"],
                    [[r["말뭉치"], r["파일"], html.escape(r["자료명"]), r["대분류"], r["중분류"]] for r in ruled])
    nosent = [r for r in nk if r["표제자"]]
    t_nosent = table(["말뭉치", "파일", "자료명", "중분류", "표제자 수"],
                     [[r["말뭉치"], r["파일"], html.escape(r["자료명"]), r["중분류"], fmt(r["표제자"])] for r in nosent], (4,))
    bad = [r for r in sj if r["코드"][0] not in NATURE or r["코드"][1] not in TYPE]

    pd.DataFrame([{k: r[k] for k in ["말뭉치", "파일", "자료명", "연도", "대분류", "중분류", "코드", "근거", "세종 대조", "어절", "한국어 어절"]}
                  for r in rows]).to_csv(CSV, index=False, encoding="utf-8-sig")
    detail = [{k: r[k] for k in ["말뭉치", "파일", "자료명", "연도", "대분류", "중분류", "근거", "어절"]} for r in rows]
    page = TEMPLATE.format(t_over=t_over, t_big_w=t_big_w, t_big_n=t_big_n, t_mid_w=t_mid_w, t_mid_n=t_mid_n,
                           t_new=t_new, t_basis=t_basis, t_nosent=t_nosent, n_nosent=len(nosent), t_ruled=t_ruled, n_ruled=len(ruled), n_bad=len(bad),
                           min_cov=f"{MIN_COV:.0%}", data=json.dumps(detail, ensure_ascii=False), n_all=fmt(len(detail)))
    OUT.write_text(page, encoding="utf-8")
    print(OUT, {c: sum(r["어절"] for r in rows if r["말뭉치"] == c) for c in CORPORA},
          "unclassified", sum(r["대분류"] == "미분류" for r in rows), "bad sejong codes", len(bad), file=sys.stderr)


TEMPLATE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>역사 자료 말뭉치 4종의 분류와 규모</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css">
<style>
:root{{--ink:#3d3f42;--sub:#4b5d6b;--line:#d9d8d2;--warm:#efeee9;--main:#2b4a8f}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Pretendard,system-ui,sans-serif;color:var(--ink);background:#fff;line-height:1.6}}
main{{max-width:1180px;margin:0 auto;padding:40px 24px 80px}}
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
td.n{{text-align:right}}
table.wide td:last-child{{white-space:normal;min-width:360px}}
table.total tbody tr:last-child td{{font-weight:700;background:var(--warm)}}
.src{{color:var(--sub);font-size:13px;margin:6px 0 0}}
.tabs{{display:flex;gap:8px;margin:8px 0}}
.tabs button{{height:34px;width:96px;font:inherit;font-size:14px;border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:4px;cursor:pointer}}
.tabs button[aria-pressed="true"]{{background:var(--main);border-color:var(--main);color:#fff}}
.bar{{display:flex;gap:12px;align-items:center;margin:8px 0;flex-wrap:wrap}}
.bar input,.bar select{{height:36px;font:inherit;font-size:14px;padding:0 10px;border:1px solid var(--line);border-radius:4px}}
.bar input{{width:240px}}
.bar span{{font-size:14px;color:var(--sub)}}
.box{{max-height:560px;overflow:auto;border:1px solid var(--line)}}
.box th{{position:sticky;top:0}}
#list th{{cursor:pointer;user-select:none}}
#list th[data-dir="asc"]::after{{content:" ▲";font-size:10px}}
#list th[data-dir="desc"]::after{{content:" ▼";font-size:10px}}
[hidden]{{display:none}}
</style></head><body><main>
<h1>역사 자료 말뭉치 4종의 분류와 규모</h1>
<p class="meta">2026.12.15 작성. 대상: 21세기 세종계획 역사 자료 말뭉치(2020.11, 3쇄), 국립국어원 국어 역사 자료 말뭉치 2023(버전 2.0), 2024(버전 1.0), 2025(버전 1.0)</p>

<h2>1. 개요</h2>
<div class="wrap">{t_over}</div>
<ul>
<li>국립국어원 2023: 15세기부터 20세기 초까지의 문헌 1,153건. 21세기 세종계획과 역사 자료 종합 정비 사업의 자료를 교정한 것에 19~20세기 문학 작품 110종을 더했습니다(설명서).</li>
<li>국립국어원 2024: 17~19세기 언간과 20세기 초 신소설, 판소리 사설, 사전류 등 32건(설명서).</li>
<li>국립국어원 2025: 제국신문 506건, 학술지 『한글』 103건, 신소설 11종(설명서).</li>
<li>세종의 세 하위 말뭉치는 서로 겹치는 문헌이 있고, 국립국어원 2023은 세종과 본문이 겹치는 파일이 많으므로 어절 수를 더하면 중복이 생깁니다.</li>
<li>한국어 문장 어절 수: <code>lang="chi"</code>인 문장(언해서의 한문 원문 등)을 뺀 수입니다.</li>
</ul>

<h2>2. 분류 기준</h2>
<ul>
<li>세종 구축 지침 1.2.2의 파일 이름 코드를 따랐습니다. 셋째 자리(문헌 성격)를 대분류, 넷째 자리(텍스트 유형)를 중분류로 삼았습니다.</li>
<li>세종: 파일 이름의 코드를 사용했습니다. 형태 분석 파일은 목록의 ‘원시파일명’을 사용했습니다. 목록의 ‘분류 기호’ 열은 ‘P19C’, ‘p9bc’ 같은 오기가 있어 사용하지 않았습니다.</li>
<li>국립국어원: XML에 분류 코드가 없으므로 다음 순서로 정했습니다.
<ul>
<li>세종 본문 대조: 본문의 한글과 한자 12자 연쇄가 세종 파일과 {min_cov} 이상 겹치면 가장 많이 겹친 세종 파일의 코드를 사용했습니다.</li>
<li>같은 문헌의 다른 권: 제목이 같은 다른 권이 세종 본문 대조로 분류되었으면 그 코드를 사용했습니다.</li>
<li>제목 규칙: 나머지는 제목으로 분류했습니다. 신문, 언간, 학술지는 본문 대조보다 제목 규칙을 먼저 적용했습니다(제국신문 일부 호가 신학월보와 기사가 겹쳐 종교서류로 분류되는 문제). 같은 작품이 세종 목록에 있으면 세종의 분류를 따랐습니다(언간과 신문: 원국문본 산문기록류, 판소리 사설과 신소설: 원국문본 소설류). 학술지 『한글』은 대응하는 유형이 없어 원국문본 기타로 두었습니다.</li>
</ul></li>
</ul>

<h2>3. 대분류별 규모</h2>
<div class="tabs" data-for="big"><button aria-pressed="true" data-v="w">어절 수</button><button aria-pressed="false" data-v="n">파일 수</button></div>
<div class="wrap" id="big-w">{t_big_w}</div>
<div class="wrap" id="big-n" hidden>{t_big_n}</div>

<h2>4. 중분류별 규모</h2>
<div class="tabs" data-for="mid"><button aria-pressed="true" data-v="w">어절 수</button><button aria-pressed="false" data-v="n">파일 수</button></div>
<div class="wrap" id="mid-w">{t_mid_w}</div>
<div class="wrap" id="mid-n" hidden>{t_mid_n}</div>

<h2>5. 국립국어원 말뭉치의 구성</h2>
<div class="wrap">{t_new}</div>
<p class="src">주요 문헌: 제목에서 권차를 뺀 이름으로 묶어 어절 수가 많은 순서로 다섯 개를 보였습니다.</p>

<h2>6. 확인 사항</h2>
<h3>국립국어원 파일의 분류 근거</h3>
<div class="wrap">{t_basis}</div>
<h3>어절 단위가 없는 파일 ({n_nosent}건)</h3>
<p>본문이 <code>&lt;sent&gt;</code> 없이 표제자 구조(<code>&lt;c&gt;</code>, <code>&lt;chr&gt;</code>)로 되어 있어 어절 수가 0으로 집계됩니다. 표제자 수를 따로 보였습니다.</p>
<div class="wrap">{t_nosent}</div>
<h3>제목 규칙으로 분류한 파일 ({n_ruled}건, 국립국어원 2025의 제국신문 506건과 학술지 『한글』 103건 제외)</h3>
<div class="box">{t_ruled}</div>
<ul>
<li>세종 파일 이름의 코드가 지침에 없는 항목: {n_bad}건.</li>
<li>세종 본문 대조로 분류한 파일은 대조된 세종 파일의 코드를 그대로 따릅니다. 예를 들어 능엄경언해, 육조법보단경언해 일부는 대조된 세종 파일(A5CA, P5CA)이 시가류로 되어 있어 언해/번역 자료 시가류로 집계되었습니다.</li>
<li>세종 본문 대조는 세종과 국립국어원의 옛한글 입력 방식이 달라 옛한글을 빼고 비교했습니다. 따라서 옛한글이 많은 15~16세기 문헌은 겹침 비율이 낮게 나옵니다.</li>
</ul>

<h2>7. 전체 목록</h2>
<div class="bar">
<select id="fc"><option value="">말뭉치 전체</option>{opts}</select>
<input id="fq" type="search" placeholder="자료명, 파일, 분류 검색">
<span id="cnt"></span>
</div>
<div id="list" class="box"><table><thead><tr>
<th data-k="말뭉치">말뭉치</th><th data-k="파일">파일</th><th data-k="자료명">자료명</th><th data-k="연도">연도</th>
<th data-k="대분류">대분류</th><th data-k="중분류">중분류</th><th data-k="근거">분류 근거</th><th data-k="어절">어절 수</th></tr></thead><tbody id="tb"></tbody></table></div>
<p class="src">전체 {n_all}건. 머리를 누르면 정렬됩니다. 파일별 목록: <code>data/corpus_genre_files.csv</code></p>
</main>
<script>
const D={data};
let key=null,dir=1;
const esc=s=>String(s).replace(/[&<>]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;'}})[c]);
function draw(){{
  const q=document.getElementById('fq').value.trim(),c=document.getElementById('fc').value;
  let r=D.filter(x=>(!c||x.말뭉치===c)&&(!q||[x.자료명,x.파일,x.대분류,x.중분류,x.근거,x.연도].join(' ').includes(q)));
  if(key)r=[...r].sort((a,b)=>(key==='어절'?a[key]-b[key]:String(a[key]).localeCompare(String(b[key]),'ko'))*dir);
  document.getElementById('tb').innerHTML=r.map(x=>`<tr><td>${{x.말뭉치}}</td><td>${{x.파일}}</td><td>${{esc(x.자료명)}}</td><td>${{esc(x.연도)}}</td><td>${{x.대분류}}</td><td>${{x.중분류}}</td><td>${{x.근거}}</td><td class="n">${{x.어절.toLocaleString()}}</td></tr>`).join('');
  document.getElementById('cnt').textContent=r.length.toLocaleString()+'건';
}}
document.querySelectorAll('#list th').forEach(th=>th.onclick=()=>{{
  dir=key===th.dataset.k?-dir:1;key=th.dataset.k;
  document.querySelectorAll('#list th').forEach(t=>t.removeAttribute('data-dir'));
  th.dataset.dir=dir>0?'asc':'desc';draw();
}});
document.querySelectorAll('.tabs').forEach(t=>t.querySelectorAll('button').forEach(b=>b.onclick=()=>{{
  t.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b));
  ['w','n'].forEach(v=>document.getElementById(t.dataset.for+'-'+v).hidden=v!==b.dataset.v);
}}));
document.getElementById('fq').oninput=draw;document.getElementById('fc').onchange=draw;draw();
</script></body></html>""".replace("{opts}", "".join(f"<option>{c}</option>" for c in CORPORA))

if __name__ == "__main__":
    main()
