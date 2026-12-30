# Local Grammars of Korean Newspaper Editorials

Version 1.0.0

- **Topic:** local grammars of evaluation, causation, responsibility attribution and obligation, and their change over time
- **Sample:** 12,576 editorials, 1896–2026 (3,144 per period)
- **Annotation:** LLM (`claude-opus-5-6`), not yet reviewed by humans
- **Newspaper texts:** not included (copyright). Only intermediate outputs and code are published

## Files

| File | Content |
|---|---|
| `guideline.md` | Categories and annotation rules |
| `data/annotations.csv` | Metadata, annotations and 6-gram examples |
| `code/draw_sample.py` | Sampling * |
| `code/check_annotations.py` | Check of the annotations against the texts * |
| `code/build_table.py` | Building of `annotations.csv` * |
| `code/compute_shares.py` | Shares and occurrence by period |
| `code/compute_omissions.py` | Omissions found in a second reading * |

\* Needs the newspaper texts or unpublished working files.

```
python3 code/compute_shares.py
```

## Columns of `annotations.csv`

One row per annotated instance. Missing values are empty.

| Column | Content |
|---|---|
| `editorial_id` | Editorial ID |
| `source_article_id` | Naver article number (from 1931), project number (1896–1930) |
| `publication_date` | Date |
| `period` | 1896–1910, 1920–1940, 1945–1987, 1988–2026 |
| `newspaper` | Newspaper |
| `character_count` | Length of the editorial |
| `genre` | Genre |
| `sentence_id` | Sentence ID |
| `category` | Code (see `guideline.md`) |
| `text` | Marker, or target held responsible |
| `speaker` | `writer`, `quoted`, `reported` |
| `six_gram` | Six-word example, at most one per editorial |

## Limitations

- LLM annotations vary between runs.
- One reading misses some instances, especially causation in earlier periods (ratios after a second reading: 1.49, 1.43, 1.29, 1.28). Not corrected.
- No Dong-A Ilbo editorials from 1921–1928.
- 1896–1910: several newspapers. From 1920: Dong-A Ilbo only.

## To do

- Gold-standard dataset: 30% of the sample, three researchers
- Human check: 10% of the LLM annotations
