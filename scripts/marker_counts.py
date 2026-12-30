"""근대 신문(1896~1907)에서 귀속, 증거성, 인과 후보 표지의 빈도를 센다.

실행: python3 -I scripts/marker_counts.py   (프로젝트 루트에서)
- 대상: newspaper_timeline.py가 만든 data/newspaper_issues.csv의 신문 5종.
  세종은 미정제 원시 TXT만 쓴다(형태 분석 파일은 같은 호의 중복이므로 제외).
  같은 신문의 같은 발행일은 한 호로 센다(첫 파일만 사용).
- 난(欄): 본문의 난 제목 줄(논설, 잡보, 관보, 외보 등)로 나눈다. 제목을 찾지 못한 부분은 '미상'.
- 세종 파일의 옛한글 음절(ᄒᆞ 등)은 사용자 정의 영역 글자로 입력되어 있다. 그래서 표지는
  현대 한글 음절로 끝나는 부분(다더라, 고로 등)만 찾는다. 옛한글이 든 표지(ᄒᆞ니 등)는 세지 않는다.
- 결과: data/marker_counts.csv (신문, 난, 표지, 빈도, 어절 수)
- 표지는 후보이다. 용례를 읽기 전에는 축 값을 확정하지 않는다.
"""
import collections, csv, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from newspaper_timeline import NK, SJ, paper_of, parse  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/marker_counts.csv"

# 표지 이름 -> 정규식. 이름은 보고서의 표와 같다.
# Q: 세종의 옛한글 음절 한 글자(사용자 정의 영역). 'ᄒᆞ'나 'ᄯᆡ'가 이 자리에 온다고 보고 센다.
Q = "[\ue000-\uf8ff]"
H = f"(?:하|ᄒᆞ|{Q})"  # 하/ᄒᆞ
MARKERS = {
    "다더라/라더라(전언 종결)": r"[다라]더라",
    "더라(전언 종결 제외)": r"(?<![다라])더라",
    "다 하니/라 하니": rf"[다라]\s*{H}니",
    "들은즉/드른즉": r"(들은즉|드른즉|드르니|들으니)",
    "에 의하면/의한즉": rf"에\s*의(?:{H}(?:면|ᆫ즉)|한즉|{Q}즉)",  # '불여의ᄒᆞ면' 같은 오검출을 막으려고 '에'를 요구
    "말하기를": rf"말{H}기를",
    "고로(인과)": r"고로",
    "인하여/인하야(인과)": rf"인{H}[야여]",
    "까닭/연고(인과)": rf"(연고|까닭|ᄭᆞ닭|{Q}닭)",
    "때문(인과)": r"(때문|ᄯᆡ문)",
}
SECTIONS = ["논설", "논셜", "론셜", "잡보", "관보", "외보", "광고", "긔셔", "기서", "젼보", "전보", "통신"]
SEC_RE = re.compile(r"^\s*○?\s*(" + "|".join(SECTIONS) + r")(\s|$)")
CANON = {"논셜": "논설", "론셜": "논설", "기서": "긔셔", "전보": "젼보"}


def sejong_issues():
    """세종 미정제 원시: (신문, 날짜, 본문) — <pb n='1'>로 호를 나눈다."""
    for f in sorted((SJ / "raw_unrefined/txt").glob("*.txt")):
        s = f.read_bytes().decode("utf-16")
        t = re.search(r"<title>(.*?)</title>", s)
        p = paper_of(t.group(1) if t else "")
        if not p:
            continue
        body = s.split("</teiHeader>", 1)[-1]
        for seg in re.split(r"<pb n=['\"]1['\"]\s*/?>", body)[1:]:
            d = parse(seg)
            if d:
                yield p, d, seg


def nikl_issues():
    """국립국어원 제국신문: 난은 <sent page="01_논설">의 밑줄 뒤 부분."""
    for f in sorted(NK.glob("*.xml")):
        s = f.read_text(encoding="utf-8")
        if '<title lang="kor">제국신문</title>' not in s:
            continue
        d = tuple(map(int, re.search(r"<titleStmt>.*?<date>(\d{4})-(\d{1,2})-(\d{1,2})", s, re.S).groups()))
        parts = collections.defaultdict(list)
        for page, txt in re.findall(r'<sent\b[^>]*page="([^"]*)"[^>]*>(.*?)</sent>', s, re.S):
            sec = page.split("_", 1)[-1] if "_" in page else "미상"
            parts[CANON.get(sec, sec)].append(txt)
        yield "제국신문", d, [(k, " ".join(v)) for k, v in parts.items()]


def split_sections(text):
    """줄 단위로 난 제목을 찾아 (난, 본문) 조각을 낸다."""
    text = re.sub(r"<(?!/?p\b)[^>]+>", " ", text)
    lines = re.split(r"\n|</?p[^>]*>", text)
    cur, buf = "미상", []
    for ln in lines:
        m = SEC_RE.match(ln)
        if m:
            if buf:
                yield cur, " ".join(buf)
            cur, buf = CANON.get(m.group(1), m.group(1)), [ln[m.end():]]
        else:
            buf.append(ln)
    if buf:
        yield cur, " ".join(buf)


def main():
    counts = collections.Counter()
    words = collections.Counter()
    seen = set()
    issues = [(p, d, list(split_sections(t))) for p, d, t in sejong_issues()] + list(nikl_issues())
    for p, d, chunks in issues:
        if (p, d) in seen:
            continue
        seen.add((p, d))
        for sec, chunk in chunks:
            words[(p, sec)] += len(chunk.split())
            for name, rx in MARKERS.items():
                counts[(p, sec, name)] += len(re.findall(rx, chunk))
    with OUT.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["신문", "난", "표지", "빈도", "어절 수"])
        for (p, sec), n in sorted(words.items()):
            for name in MARKERS:
                w.writerow([p, sec, name, counts[(p, sec, name)], n])
    print(f"호 {len(seen)}개, 어절 {sum(words.values()):,}", file=sys.stderr)
    return len(seen)


if __name__ == "__main__":
    n = main()
    assert n > 900, f"호 수가 예상보다 적음: {n}"  # 신문 자료 연대 보고서의 1,008호와 대조
