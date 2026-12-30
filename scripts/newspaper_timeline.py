"""신문 자료의 호별 발행일을 추출해 월별 히트맵 보고서를 만든다.

실행: python3 -I scripts/newspaper_timeline.py   (프로젝트 루트에서)
- 세종 3쇄: 독립신문, 협성회회보, 매일신문, 경향신문. 본문을 <pb n='1'> 단위(한 호의 첫 면)로 나누고
  그 안의 첫 발행일을 읽는다. 경향신문은 '양력' 날짜를 쓴다(明治 날짜는 모든 호에 같은 값이 반복됨).
- 국립국어원 2025: 제국신문. 파일 하나가 한 호이며 titleStmt/date를 쓴다.
- 같은 신문, 같은 발행일은 한 호로 센다(세종의 사본 파일, 형태 분석 파일과의 중복 제거).
- 어절 수: 태그를 지운 본문을 공백으로 나눈 수.
"""
import collections, csv, html, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SJ = ROOT / "raw/sejong_2020"
NK = ROOT / "raw/nikl_2025_v1.0/xml"
OUT = ROOT / "reports/newspaper_timeline_20261215.html"
CSV = ROOT / "data/newspaper_issues.csv"

PAPERS = ["독립신문", "협성회회보", "매일신문", "제국신문", "경향신문"]
NOTE = {"협성회회보": "주간 회보. 매일신문의 전신"}
PUA = {"": "사"}  # 옛한글 ‘ᄉᆞ’가 사용자 정의 영역 글자로 입력됨. 일자 순서(13, ?, 15일)로 확인
KN = {"일": 1, "이": 2, "삼": 3, "사": 4, "오": 5, "륙": 6, "육": 6, "칠": 7, "팔": 8, "구": 9}
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def num(s, digits):
    """'이십칠', '二十六', '一千九百六' 같은 수사를 정수로."""
    ten, hund, thou = ("십", "백", "천") if digits is KN else ("十", "百", "千")
    total, cur = 0, 0
    for ch in s:
        if ch in digits:
            cur = digits[ch]
        elif ch in (ten, hund, thou):
            total += (cur or 1) * {ten: 10, hund: 100, thou: 1000}[ch]
            cur = 0
        else:
            return None
    return total + cur or None


def parse(seg):
    """한 호의 본문 조각에서 (연, 월, 일)을 찾는다. 실패하면 None."""
    cands = re.findall(r"<date>(.*?)</date>", seg) or [re.sub(r"<[^>]+>", " ", seg)[:120]]  # 형태 분석 파일은 <date> 태그 없음
    for d in cands:
        d = unicodedata.normalize("NFKC", "".join(PUA.get(c, c) for c in d))  # 호환 한자(U+F9D1 六 등) 정규화
        m = re.search(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일", d)
        if m:
            return tuple(map(int, m.groups()))
        m = re.search(r"양력\s*(\S+)年\s*(\S+)月\s*(\S+)日", d)
        if m:
            v = [num(x, CN) for x in m.groups()]
            if all(v):
                return tuple(v)
        m = re.search(r"광무\s*(\S+?)년\s*(\S+?)월+\s*(\S+?)일", d)
        if m:
            v = [num(x, KN) for x in m.groups()]
            if all(v):
                return (1896 + v[0], v[1], v[2])
    return None


def words(seg):
    return len(re.sub(r"<[^>]+>", " ", seg).split())


def paper_of(title):
    for p in ("독립신문", "협성회회보", "경향신문"):
        if p in title:
            return p
    if "일신문" in title:  # '매일신문'의 ‘ᄆᆡ’가 깨져 '일신문'으로 남음
        return "매일신문"
    return None


def sejong():
    issues, fails = [], []
    files = sorted((SJ / "raw_unrefined/txt").glob("*.txt")) + sorted((SJ / "morph/txt").glob("*.txt"))
    for f in files:
        s = f.read_bytes().decode("utf-16")
        t = re.search(r"<title>(.*?)</title>", s)
        p = paper_of(t.group(1)) if t else None
        if not p:
            continue
        sub = "형태 분석" if "/morph/" in str(f) else "미정제 원시"
        body = s.split("</teiHeader>", 1)[1]
        if sub == "형태 분석":  # 줄마다 '번호<TAB>어절<TAB>형태 분석' 형식: 어절 열만 남긴다
            body = "\n".join(l.split("\t")[1] if "\t" in l else l for l in body.splitlines())
        for seg in re.split(r"<pb n=['\"]1['\"]\s*/?>", body)[1:]:
            ymd = parse(seg)
            if ymd is None:
                fails.append((p, f.stem, sub, (re.findall(r"<date>(.*?)</date>", seg) or ["날짜 없음"])[0]))
                continue
            issues.append({"신문": p, "날짜": "%04d.%02d.%02d" % ymd, "어절": words(seg), "파일": f.stem, "말뭉치": "세종 " + sub})
    return issues, fails


def nikl():
    out = []
    for f in sorted(NK.glob("*.xml")):
        s = f.read_text(encoding="utf-8")
        if '<title lang="kor">제국신문</title>' not in s:
            continue
        y, m, d = map(int, re.search(r"<titleStmt>.*?<date>(\d{4})-(\d{1,2})-(\d{1,2})", s, re.S).groups())
        body = s.split("</teiHeader>", 1)[1]
        txt = " ".join(re.findall(r"<sent\b[^>]*>(.*?)</sent>", body, re.S))
        out.append({"신문": "제국신문", "날짜": "%04d.%02d.%02d" % (y, m, d), "어절": words(txt), "파일": f.stem, "말뭉치": "국립국어원 2025"})
    return out


def main():
    sj, fails = sejong()
    nk = nikl()
    assert len(nk) == 506, len(nk)
    # 중복 제거: 같은 신문, 같은 날짜는 한 호. 미정제 원시를 먼저 둔다.
    uniq, dup = {}, 0
    for r in nk + sj:
        k = (r["신문"], r["날짜"])
        if k in uniq:
            dup += 1
            uniq[k]["파일"] += ", " + r["파일"]
            if r["말뭉치"] not in uniq[k]["말뭉치"]:
                uniq[k]["말뭉치"] += ", " + r["말뭉치"]
        else:
            uniq[k] = dict(r)
    rows = sorted(uniq.values(), key=lambda r: (PAPERS.index(r["신문"]), r["날짜"]))
    with CSV.open("w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=["신문", "날짜", "어절", "파일", "말뭉치"])
        w.writeheader()
        w.writerows(rows)

    # 월별 집계
    cell = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        k = (r["신문"], r["날짜"][:7])
        cell[k][0] += 1
        cell[k][1] += r["어절"]
    y0 = min(int(r["날짜"][:4]) for r in rows)
    y1 = max(int(r["날짜"][:4]) for r in rows)
    months = ["%04d.%02d" % (y, m) for y in range(y0, y1 + 1) for m in range(1, 13)]

    summ = []
    for p in PAPERS:
        g = [r for r in rows if r["신문"] == p]
        srcs = sorted({s for r in g for s in r["말뭉치"].split(", ")})
        summ.append({"신문": p, "비고": NOTE.get(p, ""), "처음": g[0]["날짜"], "끝": g[-1]["날짜"], "호": len(g),
                     "월": len({r["날짜"][:7] for r in g}), "어절": sum(r["어절"] for r in g), "출처": ", ".join(srcs)})

    data = {"papers": PAPERS, "months": months,
            "cells": {f"{p}|{m}": v for (p, m), v in cell.items()},
            "note": NOTE}
    t_sum = "".join(
        f"<tr><td>{s['신문']}</td><td>{html.escape(s['비고'])}</td><td>{s['처음']} ~ {s['끝']}</td>"
        f"<td class='n'>{s['호']:,}</td><td class='n'>{s['월']:,}</td><td class='n'>{s['어절']:,}</td><td>{s['출처']}</td></tr>"
        for s in summ)
    tot = f"<tr><td>합계</td><td></td><td></td><td class='n'>{len(rows):,}</td><td></td><td class='n'>{sum(r['어절'] for r in rows):,}</td><td></td></tr>"
    t_fail = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{html.escape(d)}</td></tr>" for a, b, c, d in fails) \
        or "<tr><td colspan='4'>없음</td></tr>"
    page = TEMPLATE.format(data=json.dumps(data, ensure_ascii=False), t_sum=t_sum + tot, t_fail=t_fail,
                           n_fail=len(fails), n_dup=dup, y0=y0, y1=y1)
    OUT.write_text(page, encoding="utf-8")
    print(OUT, {"호": len(rows), "중복": dup, "날짜 실패": len(fails)}, file=sys.stderr)


TEMPLATE = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>신문 자료 연대</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard/dist/web/static/pretendard.css">
<style>
:root{{--ink:#3d3f42;--sub:#4b5d6b;--line:#d9d8d2;--warm:#efeee9;--empty:#f4f3ef}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:Pretendard,system-ui,sans-serif;color:var(--ink);background:#fff;line-height:1.6}}
main{{max-width:1180px;margin:0 auto;padding:40px 24px 80px}}
h1{{font-size:26px;margin:0 0 4px}}
.meta{{color:var(--sub);font-size:14px;margin:0 0 28px}}
h2{{font-size:19px;margin:40px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}}
p,li{{font-size:15px}} ul{{padding-left:20px;margin:8px 0}}
.src{{color:var(--sub);font-size:13px;margin:8px 0 0}}
.wrap{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}
th{{background:var(--ink);color:#fff;font-weight:600;padding:8px 10px;text-align:center;vertical-align:middle;white-space:nowrap}}
td{{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:middle;white-space:nowrap}}
td.n{{text-align:right}}
#sum tbody tr:last-child td{{font-weight:700;background:var(--warm)}}
.hm{{display:grid;gap:2px;align-items:center;font-variant-numeric:tabular-nums;min-width:980px}}
.hm .lab{{font-size:14px;font-weight:600;padding-right:10px;white-space:nowrap;text-align:right}}
.hm .yr{{font-size:12px;color:var(--sub);text-align:left;white-space:nowrap;border-left:1px solid var(--line);padding-left:3px}}
.hm .c{{height:30px;border-radius:2px;background:var(--empty)}}
.hm .c.y{{margin-left:3px}}
.legend{{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin:14px 0 0;font-size:13px;color:var(--sub)}}
.legend i{{display:inline-block;width:18px;height:14px;border-radius:2px;vertical-align:middle;margin-right:5px}}
#tip{{position:fixed;pointer-events:none;background:#fff;border:1px solid var(--line);border-radius:4px;padding:8px 10px;font-size:13px;box-shadow:0 2px 8px rgba(0,0,0,.08);display:none;z-index:9;white-space:nowrap}}
#tip b{{font-size:14px}}
</style></head><body><main>
<h1>신문 자료 연대</h1>
<p class="meta">2026.12.15 작성. 대상: 세종 3쇄 역사 자료 말뭉치(미정제 원시, 형태 분석), 국립국어원 국어 역사 자료 말뭉치 2025</p>

<h2>1. 월별 수록 호 수</h2>
<div class="wrap"><div class="hm" id="hm"></div></div>
<div class="legend" id="lg"></div>
<p class="src">칸 하나가 한 달입니다. 색이 진할수록 그달에 수록된 호가 많습니다. 칸에 마우스를 올리면 호 수와 어절 수가 나옵니다.</p>

<h2>2. 신문별 규모</h2>
<div class="wrap"><table id="sum"><thead><tr><th>신문</th><th>비고</th><th>수록 기간</th><th>호 수</th><th>수록 월 수</th><th>어절 수</th><th>출처</th></tr></thead><tbody>{t_sum}</tbody></table></div>
<ul>
<li>발행일은 각 호 첫 면의 날짜에서 읽었습니다. 같은 신문의 같은 발행일은 한 호로 셌습니다(중복 {n_dup}건 제거).</li>
<li>날짜만으로 중복을 판정하므로 발행일이 같게 입력된 서로 다른 호는 하나로 합쳐집니다. 제국신문은 파일 506개가 504개 발행일로, 경향신문은 52개 호가 49개 발행일로 집계되었습니다(경향신문 제38호의 양력 날짜가 제32호와 같게 입력된 사례 등).</li>
<li>세종 목록의 ‘출판 연도’와 본문의 발행일이 다른 파일이 있습니다. 예를 들어 목록에 1896년으로 적힌 독립신문 파일(P9BC0002_02~P9BC0007_02)의 본문은 1897년 7~12월 호입니다. 이 보고서는 본문의 발행일을 따랐습니다.</li>
<li>경향신문의 ‘明治 三十九年 十月 十九日’은 모든 호에 반복되어 있어 ‘양력’ 날짜를 사용했습니다. 매일신문과 협성회회보에서 숫자 ‘사’가 사용자 정의 영역 글자(U+E97D)로 입력된 곳은 ‘사’로 읽었습니다.</li>
<li>호별 목록: <code>data/newspaper_issues.csv</code></li>
</ul>

<h2>3. 신문의 성격을 띠는 그 밖의 자료</h2>
<ul>
<li><b>협성회회보</b>(1898.01~04, 14호): 배재학당 협성회의 주간 회보입니다. 매일신문 창간호(1898.04.09) 논설에 협성회 회원들이 1월 1일부터 토요일마다 회보를 발간해 왔다는 내용이 있습니다. 위 히트맵과 표에 포함했습니다.</li>
<li><b>대죠션독립협회회보</b>(1896.12, P9BC0001_01): 독립협회의 기관지로 반월간 잡지에 가깝습니다. 포함하지 않았습니다.</li>
<li><b>신학월보</b>(1900~1910, P0BD0001~P0BD0007): 월간 기독교 잡지입니다. 포함하지 않았습니다.</li>
<li>국립국어원의 학술지 『한글』은 학술지이므로 포함하지 않았습니다.</li>
</ul>

<h2>4. 발행일을 읽지 못한 조각 ({n_fail}건)</h2>
<div class="wrap"><table><thead><tr><th>신문</th><th>파일</th><th>말뭉치</th><th>날짜 표기</th></tr></thead><tbody>{t_fail}</tbody></table></div>
</main>
<div id="tip"></div>
<script>
const D={data};
const BINS=[[1,4,'#84b9f3'],[5,9,'#519ced'],[10,14,'#2370cd'],[15,19,'#1757ac'],[20,99,'#0e3d7e']];
const col=n=>(BINS.find(b=>n>=b[0]&&n<=b[1])||BINS[4])[2];
const hm=document.getElementById('hm'),tip=document.getElementById('tip');
hm.style.gridTemplateColumns='auto repeat('+D.months.length+',minmax(5px,1fr))';
hm.appendChild(document.createElement('div'));
D.months.forEach(m=>{{const e=document.createElement('div');if(m.endsWith('.01')){{e.className='yr';e.textContent=m.slice(0,4);e.style.gridColumn='span 12';hm.appendChild(e);}}}});
D.papers.forEach(p=>{{
  const l=document.createElement('div');l.className='lab';l.textContent=p;hm.appendChild(l);
  D.months.forEach(m=>{{
    const e=document.createElement('div'),v=D.cells[p+'|'+m];e.className='c'+(m.endsWith('.01')?' y':'');
    if(v)e.style.background=col(v[0]);
    e.onmousemove=ev=>{{tip.style.display='block';tip.innerHTML='<b>'+p+'</b> '+m+'<br>'+(v?v[0]+'호, '+v[1].toLocaleString()+'어절':'수록 호 없음');
      const x=Math.min(ev.clientX+14,innerWidth-tip.offsetWidth-8);tip.style.left=x+'px';tip.style.top=(ev.clientY+14)+'px';}};
    e.onmouseleave=()=>tip.style.display='none';
    hm.appendChild(e);
  }});
}});
document.getElementById('lg').innerHTML='<span><i style="background:var(--empty);border:1px solid var(--line)"></i>없음</span>'+BINS.map(b=>'<span><i style="background:'+b[2]+'"></i>'+(b[1]==99?b[0]+'호 이상':b[0]+'~'+b[1]+'호')+'</span>').join('');
</script></body></html>"""

if __name__ == "__main__":
    main()
