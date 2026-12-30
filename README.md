# Local Grammars of Korean Newspaper Editorials

Version 1.0.0

Data, code and annotation guideline for a study of local grammars (evaluation, causation, responsibility attribution, obligation) in 12,576 Korean newspaper editorials, 1896–2026, and of how they change over time.

**The newspaper texts are not included, because they are under copyright.** This repository contains only the intermediate outputs of the study (metadata, annotations, examples) and the code. The annotations quote only short markers and targets, and the examples are limited to one six-word sequence per editorial, so the texts cannot be reconstructed.

**All annotations were made by an LLM (`claude-opus-5-6`) and have not yet been reviewed by humans.** The gold-standard dataset (30% of the sample, three researchers) and the human check of 10% of the LLM annotations are still to be done.

## Structure

| File | Content |
|---|---|
| `data/annotations.csv` | All data in one table, one row per annotated instance |
| `guideline.md` | Categories, definitions and boundary rules |
| `code/draw_sample.py` | Draws the sample |
| `code/check_annotations.py` | Checks the LLM's annotations against the source sentences |
| `code/build_table.py` | Builds `data/annotations.csv` from the LLM's annotation files |
| `code/compute_shares.py` | Shares and occurrence of each category by period |
| `code/compute_omissions.py` | Omissions found in the second reading |

`python3 code/compute_shares.py` runs with the files in this repository (Python 3, no other packages). The other scripts document the procedure and need the newspaper texts or working files that contain them, which are not published. All random seeds are fixed.

## Columns of `data/annotations.csv`

| Column | Content |
|---|---|
| `editorial_id` | ID of the editorial in this study |
| `source_article_id` | Article number of Naver News Library or Naver News from 1931 onwards, the project's own number for 1896–1930 |
| `publication_date`, `period`, `newspaper` | Date, period and newspaper |
| `character_count` | Length of the editorial |
| `genre` | Genre assigned by the LLM |
| `sentence_id` | ID of the editorial followed by the sentence number |
| `category` | Code defined in `guideline.md` |
| `text` | Marker, or the target held responsible. Empty if the target is not named in the sentence |
| `speaker` | `writer`, `quoted` or `reported` |
| `six_gram` | Six-word example, given for at most one instance per editorial and otherwise empty |

An editorial without annotations has one row in which the annotation columns are empty.

## Notes on the data

- Sample: 3,144 editorials of 500–2,500 characters per period, balanced across newspapers (1896–1910) or years (from 1920).

## Known limitations

- The LLM does not give identical annotations on every run. The annotations themselves are therefore published.
- One reading misses some instances. When 995 editorials were read a second time, omissions of causation were more frequent in earlier periods (ratios 1.49, 1.43, 1.29, 1.28). The results are not corrected for this.
- The sample has no Dong-A Ilbo editorials from 1921–1928, and most of the 1920–1940 sample dates from 1931 onwards.
- The 1896–1910 sample comes from several newspapers, the later periods from Dong-A Ilbo only.
