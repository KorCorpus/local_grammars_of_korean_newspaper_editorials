# Local Grammars of Korean Newspaper Editorials

Version 1.0.0

Data, code and annotation guidelines for a study of local grammars (evaluation, causation, responsibility attribution, obligation) in 12,576 Korean newspaper editorials, 1896–2026, and of how they change over time.

**The newspaper texts are not included, because they are under copyright.** This repository contains only the intermediate outputs of the study (sample list, annotations, checks, results) and the code. The annotations quote only short markers and targets, not sentences or passages.

**All annotations were made by an LLM (`claude-opus-5-6`) and have not yet been reviewed by humans.** The gold-standard dataset (30% of the sample, three researchers) and the human check of 10% of the LLM annotations are still to be done.

## Structure

```
data/        tables, one row per item (CSV, UTF-8)
code/        sampling, checks and calculation of the results
guidelines/  codebook and prompts given to the LLM (in Korean, as used)
results/     output of code/
```

### data/

| File | One row is | Content |
|---|---|---|
| `editorials.csv` | an editorial | Source ID, date, period, newspaper, length, genre. 3,144 editorials per period |
| `annotations.csv` | an annotated instance | Sentence, category, marker or target, speaker (writer, quoted, reported) |
| `categories.csv` | a category | English and Korean names of the codes, and the function each belongs to |
| `sampling_pool_1896_1930.csv` | a candidate article | Articles from which the 1896–1910 and 1920–1930 editorials were drawn |
| `second_reading_scope.csv` | an editorial and a set of categories | What was read a second time to estimate omissions |
| `second_reading_changes.csv` | a change | Instances added or removed in the second reading |
| `validity_check.csv` | a checked instance | Verdict of a separate LLM check on causation (G06) and responsibility attribution |
| `source_checksums.sha256` | a source file | Checksums of the two Dong-A Ilbo source files |

Notes on columns:

- `annotation_layer`: `form` (G01–G12) or `responsibility` (R1–R12, H). Codes that begin with `other:` are proposals outside the scheme (17 instances).
- `marker_or_target_text`: the marker for forms, the target held responsible for responsibility attribution. It is empty if the target is not named in the sentence.
- `is_sentence_initial_conjunction_only`: 1 if a G08 instance is only a sentence-initial conjunction. These are left out of the frequencies but kept in the shares.
- `character_count`: counted without line breaks in `editorials.csv`, and without any spaces or non-editorial lines in `sampling_pool_1896_1930.csv`.
- `changed_after_sampling`: `removed` if a later re-reading found that the article is not an editorial, `added` if it met the length criterion only after re-reading.

### code/

| File | Purpose |
|---|---|
| `draw_sample.py` | Redraws the sample and confirms that it is identical to `editorials.csv`. Needs the source files |
| `check_annotations.py` | Checks that the tables are complete and well formed |
| `compute_period_shares.py` | Share of each category and share of editorials that contain it |
| `compute_period_frequencies.py` | Instances per 10,000 characters |
| `compute_second_reading_ratios.py` | Omissions found in the second reading |

```
python3 code/check_annotations.py
python3 code/compute_period_shares.py
python3 code/compute_period_frequencies.py
python3 code/compute_second_reading_ratios.py
uv run --with duckdb python code/draw_sample.py
```

All but the last need only Python 3 and the tables in `data/`. Random seeds are fixed.

### guidelines/

| File | Content |
|---|---|
| `codebook_forms_ko.md` | Definitions of G01–G12 |
| `prompt_form_annotation_ko.md` | Rules for annotating forms |
| `prompt_genre_and_responsibility_ko.md` | Definitions of genres and of responsibility attribution |
| `prompt_main_annotation_ko.md` | Main prompt for the 12,576 editorials: boundary rules and output format |
| `prompt_g04_g08_recheck_ko.md` | Prompt for rechecking G04 and G08 |
| `prompt_second_reading_ko.md` | Prompt for the second reading |

The prompts are kept as they were used, so the file paths in them refer to the original working folder.

## Source texts

The newspaper texts cannot be redistributed for copyright reasons. Researchers who have obtained them from the providers can match them to the tables by `source_article_id` from 1931 onwards. For 1896–1930 this column holds the project's own numbers, so date and newspaper have to be used instead. `draw_sample.py` expects these files in `raw/`:

| Source | Coverage | File |
|---|---|---|
| Naver News Library | Dong-A Ilbo 1931–1999 | `raw/NNL.parquet` |
| Naver News | Dong-A Ilbo 2000–2026 | `raw/NN_020.parquet` |

## Method

1. Sampling: 3,144 editorials of 500–2,500 characters per period, balanced across newspapers (1896–1910) or years (from 1920), with dates and newspapers hidden from the annotator.
2. Annotation: the LLM read each editorial in full and recorded every instance with its marker.
3. Checking: each marker was matched against the source sentence.
4. Second reading: 995 editorials were read again to estimate omissions.
5. Results: only the writer's own voice is counted. Intervals are 95% bootstrap intervals over editorials (1,000 resamples).

## Known limitations

- The LLM does not give identical annotations on every run. The annotations themselves are therefore published.
- One reading misses some instances. Omissions of causation are more frequent in earlier periods (ratios 1.49, 1.43, 1.29, 1.28). The results are not corrected for this.
- Part of the genre classification behind `sampling_pool_1896_1930.csv` was done with a different model (Claude Sonnet).
- The sample has no Dong-A Ilbo editorials from 1921–1928, and most of the 1920–1940 sample dates from 1931 onwards.
- The 1896–1910 sample comes from several newspapers, the later periods from Dong-A Ilbo only.
