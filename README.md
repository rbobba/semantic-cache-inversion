# Similarity Cannot Tell a Rewording from a Period Change

A pre-registered study of semantic caching for text-to-SQL: when it is safe to
reuse a stored query because a new question looks like an old one, and when
it is not.

**Paper:** [paper/main.pdf](paper/main.pdf) (version 2; [what changed from
version 1](paper/ERRATA.md)) · **Data and every model output:** this
repository · **Check every number:** `python verify_claims.py`

---

## The problem

A semantic cache embeds each new question, finds the closest stored one, and
reuses its SQL if the similarity clears a threshold. That assumes a question
close in embedding space asks the same thing. In analytics it often does not:
the words that change the answer are short spans inside otherwise identical
wording, such as "this year" and "last year", a sum and a count, or
"everything except travel".

![One cached question in 15 embedding configurations: the one-word period swap scores above the best correct rewording in every one](figures/fig1_inversion_concept.svg)

*One cached question from the templated finance data. In every configuration,
the period swap, which needs different SQL, scores above the best correct
rewording, so any threshold that accepts the rewording accepts the swap first.
One example, not an average.*

## What we tested

- **14 embedding models in 15 configurations**, from 9 publishers, released
  2021–2026: a convenience sample of open and commercial models, not all
  models.
- **Two low-cost extractors** (gemini-3.1-flash-lite and gpt-6-luna), each run
  three times.
- **Four analytics domains**: finance, retail, healthcare and IT support.
- **480 questions written by three people** who never saw our templates,
  from a sheet of goals, values and periods.
- **Decision rules fixed before each run.** Every confirmatory hypothesis was
  committed before its run, three stages recorded SHA-256 hashes of their
  text, and wrong predictions are kept in the record.

Correctness is judged by labels of intent and parameter values; the study
generates no SQL and executes none.

## Findings

**1. On people's wording, similarity barely separates a rewording from a
period change.** The AUC was 0.52–0.58 in the four pre-registered embedders
and 0.52–0.60 in the other eleven configurations, far below the
pre-registered bar of 0.80. In IT support, 12 of 15 configurations score
below 0.5.

![AUC with 95% intervals for 15 configurations, all near 0.5](figures/fig3_auc_coin_toss.svg)

**2. A single threshold reuses almost nothing safely.** At zero false reuse,
one global threshold reused at most 7.5% of queries in every configuration
and domain, where 50–61% could be reused. A per-entry threshold chosen with
perfect knowledge, the ceiling for per-entry methods at zero error, reached
6–20% on templated wording and 11–39% on held-out wording.

![Global threshold against the per-entry oracle, by dataset](figures/fig5_oracle_bound.svg)

**3. Taking the values out of the embedding is not enough.** On held-out
wording, with the correct parameters given, a template cache reused 0–29% of
queries at zero false reuse. The false matches are operator near-misses: a
sum against a count, "spend on a category" against "everything except" it.

**4. An extracted full signature removes wrong-template reuse on people's
wording.** The cache extracts the values and a signature (operation,
measure, grouping, exclusion, over a closed per-domain vocabulary) in one
call, and reuses a cached template only when everything agrees. It reused
80–97% of people's questions correctly (an exact-key cache: 1–33%) and never
reused the wrong template on the 468 questions that kept their meaning. This
design is prior art; we measured it.

![Correct and wrong reuses of the full-signature cache, by domain and extractor](figures/fig4_guard_effect.svg)

**5. What remains is time.** The guard met the pre-registered safety rule in
only 1 or 2 of four domains, depending on the extractor. Apart from three
questions whose writers changed the meaning, every wrong reuse came from a
misread period: "the past year" read as the calendar year, and explicit date
ranges the period labels cannot express. On synthetic wording, labelling the
period and computing its dates in code gave 0 errors in 15,411 extractions;
on people's wording, period errors affected 4.2–4.4% of questions with one
extractor and 13.3–14.2% with the other.

**6. Excluded values are a prompt-dependent extraction hazard.** On synthetic
questions, the small extractor dropped excluded values ("everything except
travel") in 35–40% of cases in three of four domains under one prompt, and in
no more than 4 of 105–116 per domain when the same call also asked for the
operator signature. A negation-cue check caught 27 of 36 (75%) of the ways
people wrote exclusions.

The period swap outscores every rewording on synthetic wording as well, for
78–100% of cached questions across the four domains:

![Comparison A by domain, one dot per configuration](figures/fig2_comparison_a_heatmap.svg)

## The designs compared

| Design | How it decides to reuse | Result |
|---|---|---|
| Global threshold (GPTCache-style) | Similarity above one threshold | At most 7.5% correct reuse at zero false reuse, where 50–61% could be reused |
| Per-entry oracle (not deployable) | A threshold per cached entry, chosen with the labels | 6–20% (templated), 11–39% (held-out) |
| Template cache | Similarity of the masked question; values refilled | 0–29% on held-out wording, even with the correct values |
| Exact-key cache | Extracted values and masked question match exactly | 1–33% on people's wording |
| Full-signature guard | Same slots, same signature, negation cue; similarity only shortlists | 80–97% correct on people's wording; wrong reuses come from misread periods |

## Recommendations

1. **Do not gate SQL reuse on a similarity threshold.**
2. **Match on an extracted operator signature over a semantic layer, and use
   similarity only to shortlist.**
3. **Treat periods as structured values.** Let the model label the period and
   compute the dates in code; give the schema a kind for explicit ranges;
   decide and state how "the past year" is read; resolve a month without a
   year deliberately.
4. **Ask for exclusions explicitly, and keep a negation-cue check.**
5. **Test with questions written by people who did not write your
   templates.** The failures on people's wording differed from those on
   synthetic wording.

## Limits

- Labels, not executed SQL; the cache was not compared with fresh generation.
- One author wrote every template; one schema and one reference date per
  domain; single-intent analytical questions.
- Three writers working from a sheet that showed exact dates; the meaning
  check was not blind and was lenient on "the past year"; every question has
  a cached match.
- Per-entry methods at a non-zero error rate, LLM judges, trained matchers and
  fine-tuned embedders were not tested; the registered cost break-even was not
  reported.
- At about 100 reuses per domain, a 1% bar resolves to a single question.

How this relates to prior work: [RELATED_WORK.md](RELATED_WORK.md).

## Checking the results

| Level | What | Needs | Time |
|---|---|---|---|
| **1. Check** | Recomputes the study log's results tables and every number in the paper from the committed files | Python | minutes |
| **2. Recompute** | Rebuilds the reports from the saved model outputs | Python, a CPU, model downloads | hours |
| **3. Replay** | Calls the extraction and embedding APIs again | API keys, money | hours |

```bash
pip install -r requirements.txt
python verify_claims.py           # level 1: data integrity, frozen pre-registrations, results tables
python verify_claims.py --paper   # every number, figure and generated table in the paper
python verify_claims.py --deep    # also re-resolve every saved model answer
```

Every result in the paper is written `\cl{key}{text}` and recomputed by
`paper_claims.py`; the figures and the paper's generated tables come from
`figures/make_figures.py`. [REPRODUCE.md](REPRODUCE.md) is the full runbook.

## What is in this repository

| Path | Contents |
|---|---|
| [`paper/`](paper/) | The paper (LaTeX source, PDF), its generated tables and figure data, and the [errata](paper/ERRATA.md) |
| [`data_human/`](data_human/) | The 480 human-written questions, the meaning check, and the [dataset card](data_human/DATASET.md) |
| `data/`, `data_v2/`, `data_md/` | Synthetic datasets: finance v1, finance with a held-out split, and the four domains |
| `results*/` | Every model response (`raw.jsonl`), extraction, accuracy file and evaluation report |
| `generate_dataset.py`, `domains.py` | Deterministic dataset generator and domain definitions |
| `extract.py`, `evaluate.py`, `guards.py` | Parameter extraction, cache simulation and the guards |
| `human*.py`, `md_verdicts.py`, `run_*` | Human-question pipeline, verdict scripts and runners |
| `verify_claims.py`, `paper_claims.py` | The checks |
| [`figures/`](figures/) | The figures above, generated by `make_figures.py` |
| [`STUDY_LOG.md`](STUDY_LOG.md) | The full chronological record: pre-registrations, results, mistakes and corrections |

### About the study log

`STUDY_LOG.md` is a lab notebook, kept in order because the order is the
evidence that each pre-registration came before its results. Frozen sections
are never edited; later sections correct them, and section 23 records the
corrections made for version 2. Some frozen sections mention paths from the
application the study came from, and "the agent", which is the AI coding
assistant used throughout (see [Use of AI tools](#use-of-ai-tools)). Commit
hashes cited in the log are from that application's repository;
[COMMIT_MAP.md](COMMIT_MAP.md) maps them to this one.

## Use of AI tools

The author used Claude Code (Anthropic), an AI coding assistant, throughout:
to write the data-generation, extraction and evaluation code, run the
open-model evaluations, help search the literature, label the writers'
questions for meaning (the author reviewed the labels), and draft the study
log and the paper. The hypotheses and decision rules were developed with the
assistant and frozen before each run. The author ran all paid model calls,
recruited the question writers, and reviewed and verified the work;
`verify_claims.py` recomputes every reported number from the released files.
The models evaluated in the study are its subjects, not assistants.

## Citation

```bibtex
@misc{bobba2026semantic,
  author = {Bobba, Ramakrishna},
  title  = {Similarity Cannot Tell a Rewording from a Period Change:
            A Pre-Registered Study of Semantic Caching for Text-to-SQL},
  year   = {2026},
  note   = {Version 2. Dataset, code and all model outputs},
  url    = {https://github.com/rbobba/semantic-cache-inversion}
}
```

## License

Code: [MIT](LICENSE). Datasets: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
