# Errata: version 1 to version 2

**Version 1** of the paper, *No Threshold Is Safe: Oracle Bounds on
Similarity-Based Caching for Text-to-SQL*, was committed here on 2026-11-09
and posted as a preprint on SSRN. **Version 2**, *Similarity Cannot Tell a
Rewording from a Period Change: A Pre-Registered Study of Semantic Caching
for Text-to-SQL*, replaces it.

Version 1 was checked number by number against the study log and the
committed files. The errors below are in the paper, not in the study: the
pre-registered results and verdicts in `STUDY_LOG.md` are unchanged. Version
2 writes every result as a key that `paper_claims.py` recomputes from the
committed files, and `python verify_claims.py --paper` fails if any number in
the paper differs from the data.

The direction of the findings stands. Similarity does not separate a
person's rewording from their period change; a single threshold reuses
almost nothing safely; an extracted full signature removes wrong-template
reuse on people's wording; and period semantics remain the open problem.
What changed is the size and scope of some claims, and one table that came
from the wrong experiment.

---

## Material corrections

**1. The human-question guard results came from a different experiment.**
Under the heading of the 480 human-written questions, version 1 reported the
results of an earlier guard design (operation, exclusion and money flow, with
measure and grouping left to similarity) on synthetic held-out questions:
the abstract's "77–100% correct reuse", Table 4, the leak analysis ("units
sold", "inbound", "top teams") and the conclusion. Its exact-key baseline
("0–4%") came from the same synthetic run. Version 2 reports the
pre-registered human-question results for the full-signature guard:

| Extractor | Finance | Retail | Healthcare | IT support |
|---|---|---|---|---|
| gemini-3.1-flash-lite | 0.93 | 0.97 | 0.88–0.89 | 0.85–0.86 |
| gpt-6-luna | 0.81–0.83 | 0.84–0.85 | 0.80–0.81 | 0.81–0.82 |

Correct reuse 0.80–0.97 overall, against 0.01–0.33 for an exact-key cache;
no wrong-template reuse on the 468 questions that kept their meaning. The
primary hypothesis (HQ-F) held partially: in one domain with flash-lite and
two with gpt-6-luna. On people's wording the remaining wrong reuses are
misread periods and three questions whose writers changed the meaning, not
domain-specific template confusions, so version 1's "domain-specific failure
modes" is withdrawn.

**2. The oracle bound was a share of all queries, not of reusable ones.**
Version 1 said the per-entry oracle "recovers at most 6–17% of reusable
queries". The figures are shares of all queries: 6.4–16.8% on finance v1,
where 53.2% could be reused, which is 12–32% of the reusable queries.

**3. The oracle's formal definition was reversed.** Version 1 defined the
per-entry threshold as the highest threshold with zero false reuse. The code
uses the lowest: just above the highest-scoring wrong query routed to the
entry. The reported values were computed correctly.

**4. The oracle bound's scope was overstated, and the title is changed.**
Version 1 reported the bound only on templated wording, where a period swap
is a near-copy of the cached question, and presented it as a ceiling that
"closes the threshold-tuning direction, including learned methods such as
vCache". Computed by the same code on held-out wording, the oracle reaches
11–39% of all queries (18–73% of reusable ones); on templated wording it is
6–20%. The bound holds only at zero false reuse; per-entry methods at a
non-zero error rate, which is how vCache operates, were not tested. Version
2 narrows these claims and takes a title that the human-question result
supports directly. The held-out analysis is exploratory and is recorded in
study log section 23.

**5. A template-cache result that the study log calls an artefact.**
Version 1's Table 1 and Figure 2 showed template matching with the correct
parameters recovering about 97% of queries. The study log identifies that
figure as inflated by construction, because v1's queries reuse their cached
question's wording; on held-out wording the same design reused 0–29%.
Version 2 reports the held-out figures (section 5).

**6. An invented example.** Version 1's residual-risk section illustrated
explicit date ranges with "From January 15 to March 1", which is not in the
data, and stated the synthetic "zero errors in 15,411 extractions" without
the human-question result. Version 2 uses the questions people wrote, with
what each extractor returned, and reports that the period hypothesis (HQ-D)
failed on people's wording: period errors in 4.2–4.4% of questions with
flash-lite and 13.3–14.2% with gpt-6-luna.

## Smaller corrections

- **Models.** "15 embedding models" is 14 models in 15 configurations
  (text-embedding-004 is run with and without its similarity task type).
- **Comparison A.** Version 1 attributed the four-domain range (78–100%) to
  finance alone. On finance v1 it is 82–98%; across the four domains,
  78–100%. Version 2 also states that comparison A was defined after seeing
  finance v1, then pre-registered and confirmed on new data.
- **Included values** were not extracted correctly "100% of the time": IT
  support had 3 wrong of 122.
- **Exclusion drop.** Version 1 presented the drop without its measured
  mitigations: a negation-cue check removed the exclusion-driven wrong reuses
  on synthetic wording, asking for the operator signature in the same call
  nearly removed the drop, and on people's wording both extractors'
  exclusion field agreed with the reference on 99.2–100% of questions. It is
  mainly a small-model effect. Table 3's caption said "pooled across three
  runs"; the rows are per run.
- **Citations.** Krites was described as scoring similarity and placed under
  the oracle bound; its judge reads the prompts and the cached answer. Cao
  (2025) was given as the mechanism of the extraction drop; it studies negation
  in embedding models, and the drop happens in a generative extractor, whose
  mechanism we did not study. Baral et al.'s recommendation was misstated.
  Singh was cited as a text-to-SQL system; it generates Python. Four
  bibliography titles were corrected and a DOI added.
- **Wording.** "Every hypothesis … was committed before its run" now reads
  "every confirmatory hypothesis", and the exploratory analyses are named.
  The extractors are described as low-cost models, not frontier models.
- **Omissions now included.** The similarity result on people's wording
  (HQ-P, the strongest result), all five human-question verdicts and their
  sensitivity analyses, the datasets and which result uses which, the
  extractors' differing settings, threats to validity, the limits of the
  human questions, and the cost break-even that was registered and not
  reported.
- **Reproducibility.** Version 1 said the verifier "recomputes every number
  cited in the study log". It covers the results tables and headline
  sentences of seven sections; on a fresh clone it also failed seven
  file-hash checks because eight files had lost their recorded line endings.
  Both are fixed (study log section 23), and the verifier now checks the
  paper itself.

## Disclosures added

Version 2 states how AI tools were used in the study, including that the
meaning check was labelled with an AI assistant and reviewed by the author,
and states that the language and embedding models evaluated are the study's
subjects.

## Figures

The repository's figures were hand-drawn in version 1, and two were wrong
(Figure 1 reversed the cached question and its period swap; Figure 4 combined
two extractors and used the invented example). All figures are now generated
from the committed results by `figures/make_figures.py`, and the verifier
checks them.

## Repository history

Before version 2 was published, the repository's history was rewritten once
to remove personal and environment details from old versions of files and
from commit metadata. No result, dataset or pre-registration text changed;
commit hashes did. [COMMIT_MAP.md](../COMMIT_MAP.md) lists the old and new
hashes and what was removed.
