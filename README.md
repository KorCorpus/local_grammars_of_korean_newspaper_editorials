# Local Grammars of Korean Newspaper Editorials

1896~2026년 한국어 신문 논설의 국지 문법(평가, 인과, 책임 귀속, 당위) 주석과 단기 통시적 변화 연구의 재현 자료이다.

**모든 판정은 LLM의 판정이며 사람의 검토 전이다.** 골드 스탠다드 데이터셋(전체 표본의 30%, 연구자 3명)과 LLM 주석의 10% 검수는 앞으로 할 작업이다.

## 저장소에 없는 것

신문 원문은 저작권 때문에 올리지 않는다. 판정 파일에는 문서 번호, 줄 번호, 코드, 짧은 표지만 있다. 같은 원문 파일을 가지고 있는지는 `data/raw_manifest.sha256`으로 확인한다.

| 자료 | 범위 | 자리 |
|---|---|---|
| 네이버 뉴스 라이브러리 | 동아일보 1920~1940, 1945~1999 | `raw/NNL.parquet` |
| 네이버 뉴스 | 동아일보 2000~2026 | `raw/NN_020.parquet` |
| 근대 신문 말뭉치 | 1896~1910 | `raw/nikl_*`, `raw/sejong_2020`, `raw/external_20261228` |

## 구성

| 파일 | 내용 |
|---|---|
| `data/pilot/close/CODEBOOK.md` | 형태 G01~G12의 정의 |
| `data/pilot/census/BRIEF.md`, `resp/BRIEF.md` | 형태 판정 규칙, 장르와 책임 귀속의 정의 |
| `data/pilot/census/balanced_full/BRIEF.md` | 확대 균형 표본의 프롬프트(경계 규칙과 출력 형식) |
| `data/pilot/census/balanced_full/key.csv` | 표본 12,576편의 출처 ID, 날짜, 시기, 글자 수 |
| `data/pilot/census/balanced_full/both/P*.tsv` | 판정 결과. 표본 12,576편 전체이며 모두 표지 검사를 통과했다 |
| `data/pilot/census/balanced_full/recall/`, `precision/` | 누락률과 정밀도의 점검 |
| `data/pilot/census/*.tsv`, `resp/*.tsv`, `aggregate_docs.csv` | 표본 추출의 바탕이 된 전수 판정 |
| `reports/` | 집계 결과 |

판정 파일의 한 줄은 `D 문서 장르`, `G 줄 코드 표지 화자`, `R 줄 유형 대상 화자` 가운데 하나이며 탭으로 구분한다.

## 절차

1. 표본: 네 시기에서 각각 3,144편(500~2,500자)을 추출하고 날짜와 신문을 숨긴 채 섞는다. 시드 20261231.
   `uv run --with duckdb python -I scripts/census_balanced_full.py 3144`
2. 판정: `claude-opus-5-6` 에이전트가 묶음의 전문을 읽고 `balanced_full/BRIEF.md`에 따라 판정한다. 에이전트마다 두 묶음을 맡으며 지시문은 다음과 같다.
   > `data/pilot/census/balanced_full/BRIEF.md`를 끝까지 읽고 그대로 따른다. 배정 묶음: P001 P002. 모두 both_split OK가 되어야 끝이다.
3. 검사: 표지가 해당 줄의 원문에 있는지 대조한다. `python3 scripts/both_split.py P001`
4. 누락 점검: 28묶음을 다시 읽어 시기별 배율을 구한다. `python3 scripts/recall_check.py`
5. 집계: 필자 발화의 1만 자당 빈도와 글 단위 부트스트랩 95% 구간(1,000회, 시드 20261230). `python3 scripts/balanced_aggregate.py`
6. 비율: 전체 주석 사례의 구성비와 논설 단위의 출현율(%). `python3 scripts/balanced_share.py`

## 알려진 한계

- 같은 모형도 판정이 매번 같지는 않으므로 2단계는 완전히 재현되지 않는다. 판정 결과 자체를 보존하는 이유이다.
- 한 번의 판정에서 사례가 누락되며, 인과의 누락은 이른 시기에 더 많다(배율 1.49, 1.43, 1.29, 1.28). `reports/balanced_summary_v0.1.md`의 값은 이 배율로 보정하기 전이다.
- `의문이다`, `금치 못하다`, 문두의 `따라서`는 묶음마다 처리가 다를 수 있다.
- 전수 판정의 일부 묶음은 다른 모형(Claude Sonnet)이 판정하였다.
- 1921~1928년 동아일보는 표본에 없고, 1920~1940년 표본의 대부분은 1931년 이후이다.
