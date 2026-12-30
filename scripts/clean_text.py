"""units.csv의 text에서 최소 정제문(text_clean)을 만든다. 현대역이 아니다.

실행: uv run --with pandas python -I scripts/clean_text.py   (프로젝트 루트에서, build_datasets.py 다음)
입력: data/{poetry,newspaper}/units.csv의 text, resources/libhangul/hanja.txt (libhangul, LGPL-2.1)
출력: 같은 units.csv에 text_clean, clean_ops 열을 덧붙임. 독음 검토 목록 data/{name}/hanja_review.csv.

정제 범위(이것만 한다)
1. 옛한글 자모 정규화: 홀로 쓰인 자모를 KS X 1026-1의 채움 문자 형식으로 통일한다.
   - 모음 뒤 주격, 서술격 'ㅣ': 고립 중성 ᅵ, 호환 자모 ㅣ → U+115F(첫소리 채움) + U+1175
   - 사이시옷, 된소리 표기의 홀 첫소리(ᄀ, ᄃ, ᄉ 등)와 호환 자모(ㅅ 등) → 첫소리 + U+1160(가운뎃소리 채움)
   - 공백 사이의 호환 자모(예: 'ㄱㄴㄷㄹ 諺文')는 자모 이름이므로 그대로 둔다.
   - 아래아 등 옛한글 음절은 이미 첫가끝 자모열(한 음절)이므로 바꾸지 않는다.
2. 한자 병기: 형식은 漢字(한글).
   - 기존 병기 통일: 한글(漢字), 한글{漢字}, 한글[漢字], 한글〔漢字〕 → 漢字(한글). 漢字[한글], 漢字{한글} → 漢字(한글).
     기존 병기의 한글은 원문의 독음 표기(예: ᄉᆞ경)를 그대로 쓴다.
   - 병기가 없는 한자어에 독음 추가. 독음은 libhangul 단어 사전(가장 긴 단어 우선)으로 정하고,
     두음 법칙은 적용하지 않는다(李→리, 女子→녀자). 사전에 없는 글자는 글자 독음 가운데 단어 사전에서 가장 자주 쓰인 것.
     호환 한자(U+F900~)는 KS X 1001에서 독음별로 따로 둔 글자이므로 KS X 1001 순서에서 그 독음을 찾는다.
   - 괄호 없는 기존 병기(한글漢字, 예: 미타정토彌陀淨土, 민업民業)도 漢字(한글)로 바꾼다. 앞 한글 음절 수가 한자 수와 같고
     첫소리가 사전 독음과 절반 이상 맞을 때만.
   - 병기하지 않는 것: lang="chi" 문장, 한문 구절(한자로만 된 어절이 셋 이상 이어지거나 다섯 자 이상인 어절),
     숫자 한자(七월, 二百호), 괄호 안의 한자.
   - 상식 규칙: 不은 ㄷ, ㅈ 앞에서 '부'. 사전에 없는 세 글자 金○○는 사람 이름으로 보아 '김'. 戔→전, 叅→참, 体→체, 홀로 쓰인 則→즉, 十月→시월, 六月→유월.
   - 자동 판정이 갈린 곳은 hanja_review.csv에 남긴다(다음 단어, 다음자, 미등재 글자).
3. HTML 엔티티(&amp; &gt; &lt;)와 남은 태그 조각을 푼다.
원문의 문장부호, 교정 괄호(예: 부(불)상), 편자 번호, 판독 불가 표시, 호환 한자 글자 자체는 바꾸지 않는다.
"""
import collections, html, re, sys, unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DICT = ROOT / "resources/libhangul/hanja.txt"

HAN = r"㐀-䶿一-鿿豈-﫿"
L, V, T = r"ᄀ-ᅟꥠ-꥿", r"ᅠ-ᆧힰ-ퟆ", r"ᆨ-ᇿퟋ-ퟻ"
SYL = rf"(?:[가-힣][{T}]?|[{L}]+[{V}]+[{T}]*)"  # 현대 음절 또는 첫가끝 옛한글 음절
GUL = rf"[가-힣{L}{V}{T}]"
HCF, HJF = "ᅟ", "ᅠ"


# ---------- 독음 사전 ----------

def cho(s):
    """음절의 첫소리 번호(현대 음절) 또는 첫 자모(옛한글)."""
    if "가" <= s[0] <= "힣":
        return (ord(s[0]) - 0xAC00) // 588
    return s[0]


def dueum(s):
    """두음 법칙을 적용한 첫 음절 (락→낙, 리→이, 녀→여)."""
    c = ord(s) - 0xAC00
    if not 0 <= c < 11172:
        return s
    i, v, t = c // 588, (c % 588) // 28, c % 28
    if i == 5:  # ㄹ
        i = 11 if v in (2, 6, 7, 12, 17, 20) else 2  # ㅑㅕㅖㅛㅠㅣ → ㅇ, 나머지 → ㄴ
    elif i == 2 and v in (6, 12, 17, 20):  # ㄴ + ㅕㅛㅠㅣ → ㅇ
        i = 11
    return chr(0xAC00 + i * 588 + v * 28 + t)


def load_dict():
    words, chars = collections.defaultdict(list), collections.defaultdict(list)
    for line in DICT.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or line.count(":") < 2:
            continue
        r, h = line.split(":")[:2]
        if not h or not re.fullmatch(f"[{HAN}]+", h) or len(r) != len(h):
            continue
        (chars if len(h) == 1 else words)[h].append(r)
    # 글자별 독음 빈도: 단어 사전에서 각 글자가 어떤 독음으로 쓰였나(첫 글자는 두음 법칙을 되돌림)
    freq = collections.defaultdict(collections.Counter)
    for h, rs in words.items():
        for r in rs:
            for k, (c, s) in enumerate(zip(h, r)):
                if k == 0:
                    s = next((b for b in chars.get(c, []) if dueum(b) == s and b != s), s)
                freq[c][s] += 1
    return words, chars, freq


def compat_readings(chars):
    """호환 한자 → 독음. KS X 1001 한자는 독음 순이므로 앞뒤 통합 한자의 독음과 겹치는 독음을 쓴다."""
    seq = []
    for hi in range(0xCA, 0xFE):
        for lo in range(0xA1, 0xFF):
            try:
                seq.append(bytes([hi, lo]).decode("euc-kr"))
            except UnicodeDecodeError:
                pass
    out = {}
    for i, c in enumerate(seq):
        if 0xF900 <= ord(c) <= 0xFAFF:
            base = unicodedata.normalize("NFKC", c)
            own = set(chars.get(base, []))
            near = [set(chars.get(unicodedata.normalize("NFKC", seq[j]), [])) for j in (i - 1, i + 1) if 0 <= j < len(seq)]
            hit = [r for r in own if any(r in n for n in near)]
            if len(hit) == 1:  # KS X 1001은 두음 법칙 독음 자리(李→이)에도 호환 한자를 두었으므로 본음으로 되돌린다
                out[c] = next((b for b in own if dueum(b) == hit[0] and b != hit[0]), hit[0])
    return out


WORDS, CHARS, FREQ = load_dict()
COMPAT = compat_readings(CHARS)


OVERRIDE = {"戔": "전",  # 신문 광고에서 錢의 약자
            "叅": "참", "体": "체",  # 參, 體의 이체자
            "則": "즉"}  # 홀로 쓰인 則은 접속의 '즉'
WORD_OVERRIDE = {"十月": "시월", "六月": "유월"}  # 사전 후보 가운데 빈도 점수로 뽑히지 않는 관용 독음


def read_char(c, review):
    if c in OVERRIDE:
        return OVERRIDE[c]
    if c in COMPAT:
        return COMPAT[c]
    b = unicodedata.normalize("NFKC", c)
    rs = [r for r in dict.fromkeys(CHARS.get(b, []))]
    base = list(dict.fromkeys(next((x for x in rs if dueum(x) == r and x != r), r) for r in rs))  # 두음 되돌림
    if not base:
        review.append(("미등재 글자", c, ""))
        return "?"
    if len(base) > 1:
        best = max(base, key=lambda r: FREQ[b][r])
        review.append(("다음자", c, "/".join(base) + f" → {best}"))
        return best
    return base[0]


def read_run(run, review):
    """한자 연쇄의 독음. 가장 긴 사전 단어 우선, 단어 첫 글자는 두음 법칙을 되돌린다."""
    out, i, n = [], 0, len(run)
    norm = unicodedata.normalize("NFKC", run)
    while i < n:
        for j in range(min(n, i + 8), i + 1, -1):
            rs = [WORD_OVERRIDE[norm[i:j]]] if norm[i:j] in WORD_OVERRIDE else WORDS.get(norm[i:j])
            if rs:
                fixed = list(dict.fromkeys(
                    next((b for b in CHARS.get(norm[i], []) if dueum(b) == r[0] and b != r[0]), r[0]) + r[1:] for r in rs))
                # 호환 한자가 있으면 그 독음과 맞는 후보를 고른다
                fixed = [r for r in fixed if all(run[i + k] not in COMPAT or COMPAT[run[i + k]] == r[k] for k in range(j - i))] or fixed
                # 사전에 이형 독음(平生 펭생, 天地 텬디)이 섞여 있으므로 글자별 독음 빈도가 높은 후보를 고른다
                fixed.sort(key=lambda r: -sum(FREQ[norm[i + k]][x] for k, x in enumerate(r)))
                if len(fixed) > 1:
                    review.append(("다음 단어", run[i:j], "/".join(fixed) + f" → {fixed[0]}"))
                out.append(fixed[0])
                i = j
                break
        else:
            out.append(read_char(run[i], review))
            i += 1
    r = list("".join(out))
    if len(r) == n:
        if n == 3 and norm[0] == "金" and norm not in WORDS and norm[:2] not in WORDS:
            r[0] = "김"  # 사전에 없는 세 글자 金○○는 사람 이름
        for k in range(n - 1):  # 不은 ㄷ, ㅈ 앞에서 '부'
            if norm[k] == "不" and r[k + 1] != "?":
                r[k] = "부" if cho(r[k + 1]) in (3, 12) else "불"
    return "".join(r)


# ---------- 정제 ----------


def fix_jamo(t, ops):
    n0 = t
    t = re.sub(rf"(?<=[^\s{L}{V}])[{V}]", lambda m: HCF + m.group(), t)  # 고립 중성(앞이 중성이면 겹모음 자모열이므로 제외)
    t = re.sub(r"(?<=\S)ㅣ", HCF + "ᅵ", t)  # 호환 ㅣ (공백 뒤 단독은 자모 이름이므로 제외)
    t = re.sub(rf"[{L}](?![{V}])", lambda m: m.group() + HJF, t)  # 고립 첫소리
    comp = {"ㄱ": "ᄀ", "ㄴ": "ᄂ", "ㄷ": "ᄃ", "ㄹ": "ᄅ", "ㅁ": "ᄆ", "ㅂ": "ᄇ", "ㅅ": "ᄉ", "ㅇ": "ᄋ"}
    t = re.sub(r"(?<=[^\sㄱ-ㆎ])([ㄱㄴㄷㄹㅁㅂㅅㅇ])(?![ㄱ-ㆎ])", lambda m: comp[m.group(1)] + HJF, t)  # 사이시옷 등
    if t != n0:
        ops["자모"] += 1
    return t


OPEN, CLOSE = "([{〔", ")]}〕"
NUM = "[一二三四五六七八九十百千萬〇零兩半]+"  # 숫자 한자는 병기하지 않는다
PAIR = rf"[\(\[\{{〔]([{HAN}]+)[\)\]\}}〕]"


def reorder(t, ops, review):
    """한글(漢字) 류 → 漢字(한글). 앞 한글 음절 수가 한자 수와 같을 때만(공백은 건너뜀)."""
    def rep(m):
        han = m.group(2)
        syls = re.findall(f"{SYL}|\\s", m.group(1))
        k, taken = len(han), []
        while syls and k:
            s = syls.pop()
            taken.insert(0, s)
            if not s.isspace():
                k -= 1
        if k:  # 음절이 모자람
            review.append(("병기 순서 미변경", m.group(0), ""))
            return m.group(0)
        ops["병기 순서"] += 1
        return "".join(syls) + f"{han}({''.join(taken).strip()})"
    t = re.sub(rf"((?:{SYL}|\s)+?){PAIR}", lambda m: rep(m) if re.search(SYL + "$", m.group(1)) else m.group(0), t)
    def bare(m):  # 한글漢字 (괄호 없음)
        han = m.group(2)
        syls = re.findall(SYL, m.group(1))
        if len(syls) < len(han) or (m.group(3) and m.group(3) in OPEN) or re.fullmatch(NUM, han):
            return m.group(0)
        take = syls[-len(han):]
        ref = read_run(han, [])
        same = sum(cho(a) == cho(b) for a, b in zip(take, ref))
        if same * 2 < len(han):
            return m.group(0)
        ops["병기 순서"] += 1
        return "".join(syls[:-len(han)]) + f"{han}({''.join(take)})" + m.group(3)
    t = re.sub(rf"((?:{SYL})+)([{HAN}]+)(.?)", bare, t)
    t2 = re.sub(rf"([{HAN}]+)[\[\{{〔]({GUL}+)[\]\}}〕]", r"\1(\2)", t)
    if t2 != t:
        ops["괄호 통일"] += 1
    return t2


def add_readings(t, ops, review):
    toks = re.split(r"(\s+)", t)
    pure = [bool(re.fullmatch(f"[{HAN}]+[^\\w\\s]*", x)) for x in toks]
    skip = [False] * len(toks)
    i = 0
    while i < len(toks):  # 한자로만 된 어절의 연쇄
        if pure[i]:
            j, seq = i, []
            while j < len(toks) and (pure[j] or toks[j].isspace()):
                if pure[j]:
                    seq.append(j)
                j += 1
            if len(seq) >= 3 or any(len(re.sub(f"[^{HAN}]", "", toks[k])) >= 5 for k in seq):
                for k in seq:
                    skip[k] = True
            i = j
        else:
            i += 1
    out = []
    for k, tok in enumerate(toks):
        if skip[k] or tok.isspace():
            out.append(tok)
            continue
        depth, buf, pos = 0, [], 0
        for m in re.finditer(f"[{HAN}]+", tok):
            pre = tok[pos:m.start()]
            depth += sum(pre.count(c) for c in OPEN) - sum(pre.count(c) for c in CLOSE)
            buf.append(pre)
            after = tok[m.end():m.end() + 1]
            if depth > 0 or (after and after in OPEN) or re.fullmatch(NUM, m.group()):  # 괄호 안, 이미 병기됨, 숫자
                buf.append(m.group())
            else:
                buf.append(f"{m.group()}({read_run(m.group(), review)})")
                ops["독음 추가"] += 1
            pos = m.end()
        buf.append(tok[pos:])
        out.append("".join(buf))
    return "".join(out)


def clean(text, lang, review):
    ops = collections.Counter()
    t = str(text)
    if "&" in t or "&gt;" in t:
        t2 = re.sub(r'\w+="">', "", html.unescape(t))
        if t2 != t:
            ops["엔티티"] += 1
        t = t2
    t = fix_jamo(t, ops)
    t = reorder(t, ops, review)
    if lang != "chi":
        t = add_readings(t, ops, review)
    return t, ";".join(f"{k}:{v}" for k, v in ops.items())


def main():
    assert read_run("平生", []) == "평생" and read_run("不足", []) == "부족" and read_run("金壽長", []) == "김수장"
    assert read_run("音樂", []) == "음악" and read_run("李在華", []) == "리재화" and read_run("女子", []) == "녀자"
    assert reorder("ᄉᆞ경(死境)을", collections.Counter(), []) == "死境(ᄉᆞ경)을"
    for name in ["poetry", "newspaper"]:
        f = ROOT / "data" / name / "units.csv"
        u = pd.read_csv(f, dtype=str, keep_default_na=False)
        review = []
        res = [clean(t, l, review) for t, l in zip(u.text, u.lang)]
        u["text_clean"], u["clean_ops"] = [r[0] for r in res], [r[1] for r in res]
        u.to_csv(f, index=False, encoding="utf-8-sig")
        rv = pd.DataFrame(review, columns=["유형", "대상", "후보와 선택"]).value_counts().reset_index(name="빈도")
        rv.to_csv(ROOT / "data" / name / "hanja_review.csv", index=False, encoding="utf-8-sig")
        ops = collections.Counter()
        for s in u.clean_ops:
            for kv in filter(None, s.split(";")):
                k, v = kv.split(":")
                ops[k] += int(v)
        print(name, "units changed", (u.text != u.text_clean).sum(), dict(ops), "review rows", len(rv), file=sys.stderr)


if __name__ == "__main__":
    main()
