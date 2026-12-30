"""고전시가, 신문 두 연구용 데이터셋을 만든다. 한 행은 본문의 한 단위(행, 단락, 문장)다.

실행: uv run --with pandas --with hypua2jamo python -I scripts/build_datasets.py   (프로젝트 루트에서)
입력: raw/ 아래 원본, data/corpus_genre_files.csv (corpus_genre_scale.py의 분류 결과)
출력: data/poetry/{units,documents}.csv, data/newspaper/{units,documents}.csv

원칙
- 원천: 세종은 미정제 원시만 쓴다(정제 원시에는 해당 자료가 없고, 형태 분석은 미정제 원시의 일부를 다시 가공한 것).
- 옛한글: 세종과 국립국어원 2023은 한양 PUA, 2024와 2025는 유니코드 첫가끝 자모로 입력되어 있다.
  hypua2jamo로 PUA를 자모로 바꾸어 통일한다. 호환 한자(U+F900~)는 NFKC로 통일하지 않는다(원문 보존).
- 단위: 세종은 <l>(시가 행), <p>(단락), <head>(제목), <date>. 국립국어원은 <sent>(구, 절 단위 분절).
  두 단위는 크기가 다르므로 unit_type으로 구분한다.
- 중복: 국립국어원(교정, 정제된 판)을 우선한다.
  dedup(): 국립국어원 > 세종, 큰 문서 먼저 보며, 앞서 받아들인 문서와 본문이 DUP_COV(시가 0.5, 신문 0.8) 이상 겹치면 is_primary=False.
  시가 가운데 가집은 같은 시조가 여러 가집에 실리므로 같은 가집(이본, 영인본)끼리만 비교한다.
  신문은 같은 신문 안에서만 비교한다. 발행일로 판정하지 않는 것은 원문의 날짜 오기로 서로 다른 호가 같은 날짜를 가진 예가
  있기 때문이다(예: 매일신문 1898-04-19의 8호와 9호).
"""
import collections, re, sys, unicodedata, zlib
from pathlib import Path

import hypua2jamo
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from newspaper_timeline import KN, num, paper_of, parse  # noqa: E402

SJ = ROOT / "raw/sejong_2020/raw_unrefined/txt"
NK = {"nikl_2023": ROOT / "raw/nikl_2023_v2.0/xml", "nikl_2025": ROOT / "raw/nikl_2025_v1.0/xml"}
GENRE = ROOT / "data/corpus_genre_files.csv"
OUT = ROOT / "data"
K = 12
# 중복 기준: 시가는 판본이 달라도 같은 작품이면 중복(0.5). 신문은 연재물, 광고, 관보가 호마다 되풀이되므로 0.8.
DUP_COV = {"poetry": 0.5, "newspaper": 0.8}

# 고전시가에서 뺄 것: 세종 코드가 시가류(BA, CA)이지만 시가가 아닌 자료, 한시 언해
POETRY_EXCLUDE = r"구전설화|민속극|능엄경|楞嚴經|법보단경|法寶壇經|두시|杜詩|杜工部"
# 갈래: 가집(시조, 가곡) > 악장 > 나머지는 가사. 제목 첫머리로 판정(작품명 뒤에 수록 가집명이 붙은 제목이 있음).
ANTHOLOGY = r"^(?:청구영언|靑丘永言|해동가요|海東歌謠|가곡원류|歌曲源流|歌曲原流|악학습령|樂學拾零|고금가곡|古今歌曲|아악부가집|악부|樂府[上下]|가집)"
AKJANG = r"^(?:용비어천가|龍飛御天歌|樂章歌詞|월인천강지곡)"  # 『화청』의 月印千江曲은 불교가사
# 가집은 같은 시조가 여러 가집에 실리므로 같은 가집(이본, 영인본)끼리만 중복을 판정한다.
ANTHOLOGY_KEY = {"청구영언": r"청구영언|靑丘永言", "해동가요": r"해동가요|海東歌謠", "가곡원류": r"가곡원류|歌曲源流|歌曲原流",
                 "악학습령": r"악학습령|樂學拾零", "고금가곡": r"고금가곡|古今歌曲", "아악부가집": r"아악부가집",
                 "악부": r"악부|樂府[上下]", "가집": r"가집"}  # re.match: 제목 첫머리
CENTURY = {"1": 11, "2": 12, "3": 13, "4": 14, "5": 15, "6": 16, "7": 17, "8": 18, "9": 19, "A": 20}

BLOCK = re.compile(r"<pb\s+n=['\"]?([^'\"> ]+)['\"]?\s*/?>|<(head|p|l|date)\b[^>]*>|</?(?:head|p|l|date|lg|body|text|group|div\w*)\b[^>]*>")


def jamo(s):
    return hypua2jamo.translate(s)


def clean(s):
    return re.sub(r"\s+", " ", jamo(re.sub(r"<[^>]+>", " ", s))).strip()


def year_of(s):
    m = re.search(r"(1[0-9]{3})", str(s))
    return int(m.group(1)) if m and int(m.group(1)) <= 1945 else None


# ---------- 원자료 읽기 ----------

def sejong_units(path):
    """세종 TXT 본문을 (unit_type, page, text) 목록으로. 블록 태그 사이의 글자를 한 단위로 본다."""
    body = path.read_text(encoding="utf-16", errors="ignore").split("</teiHeader>", 1)[1]
    out, page, cur, pos = [], "", None, 0
    for m in BLOCK.finditer(body):
        if cur:
            t = clean(body[pos:m.start()])
            if t:
                out.append((cur, page, t))
        if m.group(1):
            page = m.group(1)
            if cur:  # 단락 중간의 쪽 바뀜: 같은 단위를 이어 간다
                pos = m.end()
                continue
        cur = m.group(2)  # 여는 블록 태그면 단위 시작, 닫는 태그면 None
        pos = m.end()
    if cur:
        t = clean(body[pos:])
        if t:
            out.append((cur, page, t))
    return out


def sejong_header(path):
    s = path.read_text(encoding="utf-16", errors="ignore").split("</teiHeader>", 1)[0]
    g = lambda pat: (re.search(pat, s, re.S).group(1).strip() if re.search(pat, s, re.S) else "")
    return {"title": jamo(g(r"<title>(.*?)</title>")), "author": jamo(g(r"<author>(.*?)</author>")),
            "date_text": jamo(g(r"<sourceDesc>.*?<date>(.*?)</date>"))}


def nikl_doc(path):
    s = path.read_text(encoding="utf-8")
    head, body = s.split("</teiHeader>", 1)
    g = lambda pat: re.sub(r"<!--.*?-->", "", re.search(pat, head, re.S).group(1)).strip() if re.search(pat, head, re.S) else ""
    meta = {"title": jamo(g(r"<titleStmt>.*?<title(?:\s[^>]*)?>(.*?)</title>")),
            "author": jamo(g(r"<titleStmt>.*?<author>(.*?)</author>")),
            "date_text": jamo(g(r"<titleStmt>.*?<date>(.*?)</date>"))}
    sents = [dict(re.findall(r'(\w+)="([^"]*)"', a), text=clean(x))
             for a, x in re.findall(r"<sent\b([^>]*)>(.*?)</sent>", body, re.S)]
    return meta, [x for x in sents if x["text"]]


# ---------- 중복 판정 ----------

def dedup(docs, units, group, order, min_cov):
    """본문 대조로 중복을 판정한다. order 순서(우선 원천, 큰 문서 먼저)로 문서를 보며, 이미 받아들인 문서의 본문에
    자기 표본 12자 연쇄의 min_cov 이상이 있으면 중복(dup_of = 가장 많이 겹친 문서)으로, 아니면 대표 문서로 받아들인다.
    표본은 해시 값으로 고르므로(내용 기준 표본) 두 문서에서 같은 연쇄가 같이 뽑힌다."""
    text = units.groupby("doc_id")["text"].apply(" ".join)
    index, cov, by = {}, {}, {}
    for d, g in zip(docs.sort_values(order).doc_id, docs.sort_values(order)[group]):
        t = "".join(re.findall(r"[가-힣\u4e00-\u9fff]", unicodedata.normalize("NFKC", text.get(d, ""))))
        gs = {x for x in (t[i:i + K] for i in range(len(t) - K)) if zlib.crc32(x.encode()) % 4 == 0}
        hit = collections.Counter(index[(g, x)] for x in gs if (g, x) in index)
        cov[d] = sum(hit.values()) / max(len(gs), 1)
        if cov[d] >= min_cov:
            by[d] = hit.most_common(1)[0][0]
        else:
            for x in gs:
                index.setdefault((g, x), d)
    docs["dup_coverage"] = docs.doc_id.map(cov).round(3)
    docs["is_primary"] = ~docs.doc_id.isin(by)
    docs["dup_of"] = docs.doc_id.map(by).fillna("")
    return docs


# ---------- 고전시가 ----------

def build_poetry(genre):
    g = genre[(genre["중분류"] == "시가류") & genre["말뭉치"].isin(["세종 미정제 원시", "국립국어원 2023"])]
    g = g[~g["자료명"].astype(str).str.contains(POETRY_EXCLUDE)]
    rows, docs = [], []
    for r in g.itertuples():
        src = "sejong_2020" if r.말뭉치.startswith("세종") else "nikl_2023"
        code = str(r.코드)
        if src == "sejong_2020":
            path = SJ / f"{r.파일}.txt"
            meta, units = sejong_header(path), sejong_units(path)
            century = CENTURY.get(str(r.파일)[1].upper())
            seq = [{"unit_type": t, "page": p, "lang": "", "sent_type": "", "text": x} for t, p, x in units]
        else:
            meta, sents = nikl_doc(NK["nikl_2023"] / f"{r.파일}.xml")
            century = None
            seq = [{"unit_type": "sent", "page": s.get("page", ""), "lang": s.get("lang", ""),
                    "sent_type": s.get("type", ""), "text": s["text"]} for s in sents]
        work = jamo(str(r.자료명))
        year = year_of(meta["date_text"]) if src == "nikl_2023" else None  # 세종 날짜는 대개 현대 간행본 연도
        century = century or ((year - 1) // 100 + 1 if year else None)
        w_ = unicodedata.normalize("NFKC", work)  # 호환 한자(龍 등) 때문에 정규화해서 비교
        genre_ = "가집(시조, 가곡)" if re.search(ANTHOLOGY, w_) else "악장" if re.search(AKJANG, w_) else "가사"
        doc_id = f"{src}:{r.파일}"
        section = ""
        for i, u in enumerate(seq, 1):
            if u["unit_type"] == "head" or u["sent_type"].startswith("title"):
                section = u["text"]
            rows.append({"doc_id": doc_id, "unit_no": i, **u, "section": section, "n_eojeol": len(u["text"].split())})
        docs.append({"doc_id": doc_id, "source": src, "file": r.파일, "work": work, "genre": genre_,
                     "sejong_code": code, "author": meta["author"], "date_text": meta["date_text"], "year": year,
                     "century": century, "n_units": len(seq), "n_eojeol": sum(len(u["text"].split()) for u in seq)})
    docs = pd.DataFrame(docs)
    units = pd.DataFrame(rows)

    docs["_r"] = docs.source.map({"nikl_2023": 0, "sejong_2020": 1})
    docs["_g"] = [next((k for k, pat in ANTHOLOGY_KEY.items() if re.match(pat, unicodedata.normalize("NFKC", w))), "가사, 악장")
                  for w in docs.work]
    docs["_n"] = -docs.n_eojeol
    docs = dedup(docs, units, "_g", ["_r", "_n"], DUP_COV["poetry"]).drop(columns=["_r", "_g", "_n"])
    return units, docs


# ---------- 신문 ----------

GEONYANG = re.compile(r"건양\s*(\S+?)년\s*(\S+?)월\s*(\S+?)일")


def issue_date(text, header=""):
    """발행일 (연, 월, 일). 머리 정보의 '1897년 7월 17일' > newspaper_timeline.parse > 건양 연호."""
    m = re.search(r"(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일", header)
    if m:
        return tuple(map(int, m.groups()))
    t = text.replace("ᄉᆞ", "사")  # 옛한글 ‘ᄉᆞ’로 적힌 수사 ‘사’
    ymd = parse(f"<date>{t[:200]}</date>")
    if ymd:
        return ymd
    m = GEONYANG.search(unicodedata.normalize("NFKC", t))
    if m:
        v = [num(x, KN) for x in m.groups()]
        if all(v):
            return (1895 + v[0], v[1], v[2])
    return None


def build_newspaper():
    issues, fails = [], []  # issue: dict(paper, date, source, file, label, units[list])
    # 세종 미정제 원시: <pb n='1'>로 호를 나눈다(newspaper_timeline과 같은 기준)
    for f in sorted(SJ.glob("*.txt")):
        meta = sejong_header(f)
        p = paper_of(meta["title"])
        if not p:
            continue
        cur = None
        for t, pg, x in sejong_units(f):
            if pg == "1" and (cur is None or cur["last_page"] != "1"):
                cur = {"paper": p, "source": "sejong_2020", "file": f.stem, "units": [], "last_page": "1"}
                issues.append(cur)
            if cur is None:
                continue
            cur["last_page"] = pg
            cur["units"].append({"unit_type": t, "page": pg, "lang": "", "sent_type": "", "text": x})
    # 국립국어원 2023: 신문 4종. 연호나 연도가 든 n="1"의 date, title 문장에서 새 호가 시작한다(n은 면마다 다시 1이 되기도 함).
    for f in sorted(NK["nikl_2023"].glob("*.xml")):
        meta, sents = nikl_doc(f)
        p = next((q for q in ("독립신문", "매일신문", "협성회회보") if q in meta["title"]), None) or \
            ("경향신문" if "京鄕新聞" in meta["title"] else None)
        if not p:
            continue
        cur = None
        for s in sents:
            if cur is None or (s.get("n") == "1" and s.get("type") in ("date", "title")
                               and re.search(r"광무|건양|明治|양력|\d{4}", s["text"])):
                cur = {"paper": p, "source": "nikl_2023", "file": f.stem, "units": [], "header": meta["date_text"]}
                issues.append(cur)
            cur["units"].append({"unit_type": "sent", "page": s.get("page", ""), "lang": s.get("lang", ""),
                                 "sent_type": s.get("type", ""), "text": s["text"]})
        if sum(i["file"] == f.stem for i in issues) > 1:  # 여러 호를 담은 파일은 머리 날짜를 쓰지 않는다
            for i in issues:
                if i["file"] == f.stem:
                    i["header"] = ""
    # 국립국어원 2025: 제국신문. 파일 하나가 한 호. page="02_잡보"에 면과 난이 들어 있다.
    for f in sorted(NK["nikl_2025"].glob("*.xml")):
        meta, sents = nikl_doc(f)
        if meta["title"] != "제국신문":
            continue
        y, m, d = map(int, re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", meta["date_text"]).groups())
        issues.append({"paper": "제국신문", "source": "nikl_2025", "file": f.stem, "ymd": (y, m, d),
                       "units": [{"unit_type": "sent", "page": s.get("page", ""), "lang": s.get("lang", ""),
                                  "sent_type": s.get("type", ""), "text": s["text"]} for s in sents]})

    rows, docs = [], []
    seq = collections.Counter()
    for i in issues:
        ymd = i.get("ymd") or issue_date(" ".join(u["text"] for u in i["units"][:6]), i.get("header", ""))
        if not ymd:
            fails.append((i["paper"], i["source"], i["file"], i["units"][0]["text"][:40] if i["units"] else ""))
            continue
        date = "%04d-%02d-%02d" % ymd
        seq[(i["source"], i["file"], date)] += 1
        doc_id = f"{i['source']}:{i['file']}:{date}" + (f"#{seq[(i['source'], i['file'], date)]}" if seq[(i["source"], i["file"], date)] > 1 else "")
        section = ""
        for n, u in enumerate(i["units"], 1):
            if i["source"] == "nikl_2025":
                section = u["page"].split("_", 1)[1] if "_" in u["page"] else ""
            elif u["unit_type"] == "head" or u["sent_type"] in ("title2", "title3"):
                section = re.sub(r"^[▲○◎●\s]+", "", u["text"])
            rows.append({"doc_id": doc_id, "unit_no": n, **u, "section": section, "n_eojeol": len(u["text"].split())})
        docs.append({"doc_id": doc_id, "paper": i["paper"], "date": date, "year": ymd[0], "source": i["source"],
                     "file": i["file"], "label": next((u["text"] for u in i["units"] if u["sent_type"] == "title" or u["unit_type"] == "head"), "")[:60],
                     "n_units": len(i["units"]), "n_eojeol": sum(len(u["text"].split()) for u in i["units"])})
    docs = pd.DataFrame(docs)
    docs["_r"] = docs.source.map({"nikl_2025": 0, "nikl_2023": 1, "sejong_2020": 2})
    docs["_n"] = -docs.n_eojeol
    docs = dedup(docs, pd.DataFrame(rows), "paper", ["_r", "_n"], DUP_COV["newspaper"]).drop(columns=["_r", "_n"])
    docs = docs.sort_values(["paper", "date", "doc_id"])
    return pd.DataFrame(rows), docs, fails


def save(name, units, docs):
    d = OUT / name
    d.mkdir(exist_ok=True)
    units = units.merge(docs[["doc_id", "is_primary"]], on="doc_id", how="inner")
    units.to_csv(d / "units.csv", index=False, encoding="utf-8-sig")
    docs.to_csv(d / "documents.csv", index=False, encoding="utf-8-sig")
    p = docs[docs.is_primary]
    print(name, "docs", len(docs), "primary", len(p), "units", len(units), "eojeol(primary)", int(p.n_eojeol.sum()), file=sys.stderr)


def main():
    genre = pd.read_csv(GENRE)
    pu, pd_ = build_poetry(genre)
    save("poetry", pu, pd_)
    nu, nd, fails = build_newspaper()
    save("newspaper", nu, nd)
    for x in fails:
        print("date parse fail:", x, file=sys.stderr)
    # 자체 점검
    assert pd_.doc_id.is_unique and nd.doc_id.is_unique
    assert not re.search(r"[-]", " ".join(pu.text.head(5000))), "PUA left"
    assert set(nd.paper) == {"독립신문", "매일신문", "협성회회보", "경향신문", "제국신문"}, set(nd.paper)


if __name__ == "__main__":
    main()
