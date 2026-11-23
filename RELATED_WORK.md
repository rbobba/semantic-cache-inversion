# Related work and positioning

How this study relates to prior work, and what it does and does not add.
Each work's description and every quoted sentence was checked against its
source page (arXiv, ACL Anthology or the publisher) on 2026-10-29 and again on
2026-11-22. Numbers are each paper's own. This is a targeted search, not a
systematic review. The paper's related-work section
([paper/main.pdf](paper/main.pdf), section 10) is the short version.

---

## The closest work

### Bindschaedler 2026: exact intent signatures for OLAP

*Semantic Caching for OLAP via LLM-Based Query Canonicalization (Extended
Version)*. L. Bindschaedler. arXiv:2602.19811. Extended version of a short
paper at DOLAP 2026 (with EDBT/ICDT 2026).

- Maps SQL and natural language to an "OLAP Intent Signature" (measures,
  grouping levels, filters, time windows), produced by an LLM as strict
  JSON. Reuse needs an exact match; low-confidence signatures bypass the
  cache.
- Reports an 82% hit rate with zero false hits on 1,395 queries (TPC-DS, SSB,
  NYC TLC), against 28% for text keys and 56% for AST keys. Its natural-language
  queries are manually authored paraphrases plus BIRD dev questions.
- Its adversarial error categories include time references; they do not
  include exclusion or negation.
- It argues, without running one, that embedding caches "cannot distinguish"
  a total from an average.

**Relation.** Its design is close to the full-signature cache we test. We
add the measurement it argues for, held-out and human-written wording,
four domains, two extractor vendors and pre-registered decision rules.

### Rathore et al. 2026: COGNI, a gated cache in production BI

*Conversational Query Engine for Mixed-Modality Heterogeneous Enterprise Data
Sources*. D. Rathore, V. Kumar, V. Singal, A. V. Singh, A. Moitra.
arXiv:2606.28370. Agent4IR Workshop, KDD 2026.

- Gates a hit on "conjunctive checks on embedding similarity, entity overlap,
  intent, polarity, and freshness", and treats similarity as "a necessary but
  insufficient pre-filter".
- States that queries differing only in period "often exceed 0.95 cosine
  similarity"; no measurement is given.
- Reports zero false hits on 200 queries built adversarially from 50 seeds,
  and says it has "not run GPTCache as a direct baseline".

**Relation.** Our guarded designs follow the same idea; we do not claim the
design. We measure the failure it asserts, and test such gates with real
extractors on wording their authors did not write.

### Jivani, Maheshwari and Sarawagi 2026: TeCoD

*Reliable Answers for Recurring Questions: Boosting Text-to-SQL Accuracy with
Template Constrained Decoding*. PACMMOD 3(6), 2026. doi:10.1145/3769822.
arXiv:2604.28028.

- Uses templates from past question–SQL pairs to constrain *generation*: the
  model still runs for every question, so it is not a cache.
- Its cosine-similarity baseline selects the right template for 63.5% of BIRD
  questions where one exists, and it finds that "the bulk of the error is due
  to the wrong literal generation even after matching with the correct
  template".

**Relation.** It measured similarity-based template selection before us.
Our results agree with it: once an extracted signature fixes the template,
the values, above all periods, carry the remaining error.

### Brukau, Rudolph and Bhat 2026: AWS parameterized query templates

*Reducing Text2SQL Latency with Parameterized Query Templates*. AWS
Architecture Blog, August 2026. Industry practice, not peer-reviewed.

- Matches cached SQL templates by embedding similarity above a confidence
  threshold, extracts values with a small model and checks their format.
- Reports latency and hit-rate gains, not accuracy or a false-match rate.

**Relation.** This is the template-cache design class. We measure its
false-reuse rate.

### Singh 2026: a production analytics cache (natural language to pandas)

*Semantic Caching and Intent-Driven Context Optimization for Multi-Agent
Natural Language to Code Systems*. H. Singh. arXiv:2601.11687.

- Turns analytics questions into Python (pandas) code, not SQL.
- Uses two thresholds: at or above 0.995 the cached result is returned; from
  0.50 to 0.995 it is injected as a reference; below 0.50 the system generates
  fresh. Reports a 67% hit rate.

**Relation.** Our 0.50 shortlist floor is the lower bound of its reference
band. Two frozen study-log sections call it an NL-to-SQL cache; section 17
of the log corrects that.

---

## Semantic caching in general

| Work | What matters here |
|---|---|
| GPTCache. F. Bang. NLP-OSS 2023 (ACL). doi:10.18653/v1/2023.nlposs-1.24 | The embed–search–reuse-above-a-threshold design: our global-threshold baseline. |
| MeanCache. W. Gill et al. IPDPS 2025. arXiv:2403.02694 | Reports "unacceptable false hit-and-miss rates" in existing caches. |
| vCache. L. G. Schroeder et al. ICLR 2026. arXiv:2502.03771 | Learns a threshold per cached prompt under a user-set error bound. |
| Krites. A. K. Singh et al. arXiv:2602.13165 | An asynchronous LLM judge that reads the new prompt, the cached prompt and the cached answer before promoting near-threshold matches. |
| Category-aware caching. C. Wang et al. arXiv:2510.26835 (position paper) | Proposes a threshold per query category. |
| Domain-specific embeddings. W. Gill et al. arXiv:2504.02268 | Fine-tuned small embedders for caching. |
| Baral et al. EMNLP 2026 Industry Track. arXiv:2606.19719 | "Models with the highest PR-AUC are often the worst in operation." |
| Key collision attack. Z. Zhang et al. ICML 2026. arXiv:2601.23088 | Similarity locality makes caches open to deliberate collisions (an 86% hit rate in response hijacking). |
| Similarity Is Not Validity. Z. Zhang et al. arXiv:2609.35908 | Argues that query embeddings can discard what is needed to tell valid hits from invalid ones. |

**How these bear on our results.**

- **Per-entry and per-category thresholds (vCache, category-aware).** Our
  per-entry oracle, chosen with the labels, bounds any per-entry threshold at
  zero false reuse. It reached 6–20% of all queries on templated wording and
  11–39% on held-out wording, where 50–61% could be reused. It does not
  bound these methods at a non-zero error rate, which is how vCache
  operates; we did not test that.
- **LLM judges (Krites).** A judge reads text, not a score, so the oracle
  does not bound it. We did not test one.
- **Baral et al.** show that threshold-free ranking metrics hide whether
  scores are usable at the operating threshold. We report correct reuse at
  fixed false-reuse budgets alongside AUC.
- **Adversarial work.** The collision and validity papers show the failure
  under attack; our results show the same structural failure in ordinary
  questions.

---

## Embedding blind spots

H. Cao. *Semantic Adapter for Universal Text Embeddings: Diagnosing and
Mitigating Negation Blindness to Enhance Universality*. ECAI 2025.
arXiv:2504.00584. Universal text embeddings often treat negated pairs as
similar.

**Relation.** This explains our similarity-side near-misses ("spend on a
category" against "spend on everything except" it). The exclusion *drop* we
report happens in a generative extractor, a different failure; we did not
study its mechanism.

---

## What is and is not new here

**Not new; cited, not claimed:**
- That embedding similarity confuses near-identical questions with different
  parameters (asserted by COGNI, argued by Bindschaedler; template selection
  measured by TeCoD).
- Gating reuse on extracted structure (COGNI, Bindschaedler, AWS).
- Per-entry thresholds (vCache) and labelling relative dates for code to
  resolve (common practice).

**What this study adds:**
1. A pre-registered measurement on human-written questions: similarity barely
   separates a person's rewording from their period change (AUC 0.52–0.60 in
   15 configurations of 14 models).
2. The ceiling a per-entry threshold reaches at zero false reuse, on templated
   and held-out wording.
3. The full-signature design tested on wording its authors never saw, with
   two extractor vendors: no wrong-template reuse on the questions that kept
   their meaning, and an account of what still fails (period semantics).
4. An extraction-side exclusion drop that depends on the prompt and is mainly
   a small-model effect. Prior work treats negation as a similarity failure;
   to our knowledge, none reports this asymmetry.
5. A public dataset of 480 human-written analytics questions with their
   specifications, and every model output.

The study does not propose a new caching method.

---

## References

Full entries are in [paper/references.bib](paper/references.bib).
Text-to-SQL benchmarks cited for context: Spider (Yu et al., EMNLP 2018) and
BIRD (Li et al., NeurIPS 2023).
