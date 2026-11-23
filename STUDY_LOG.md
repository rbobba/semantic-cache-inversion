# Parameter near-misses in semantic caching for text-to-SQL

A study plan, a labelled dataset, and an evaluation harness for one question:
**when a semantic cache reuses generated SQL, do questions that differ only in a
parameter look more alike than questions that mean the same thing?**

---

## How to read this document

This is a **chronological lab notebook**, not a polished paper. Its value is the
pre-registration evidence: hypotheses, decision rules and predictions were
committed before their results, and three stages recorded SHA-256 hashes of
their pre-registration text. The chronological order is the proof.

**If you want the headline results**, start here:
- [Section 21](#21-results-of-section-18-the-human-written-questions-2026-10-30) — the human-question results (the strongest findings)
- [Section 19](#19-results-of-sections-1416-and-mistakes-found-after-the-runs-2026-10-29) — four-domain results on synthetic questions
- [Section 7](#7-gate-result--2026-10-28-go) — the initial go/no-go gate

> **Start with the figures below** if you want the visual story in two minutes.

**If you want the method**, read sections 1 (problem statement), 9
(extraction pre-registration) and 18 (human-question pre-registration).

**If you want the figures**, five figures summarise the key results:
- [Figure 1](figures/fig1_inversion_concept.svg) — what "inversion" means, in one picture
- [Figure 2](figures/fig2_comparison_a_heatmap.svg) — comparison A across 15 embedding configurations and 4 domains
- [Figure 3](figures/fig3_auc_coin_toss.svg) — human-question AUC: similarity is a coin toss
- [Figure 4](figures/fig4_guard_effect.svg) — the full-signature guard on people's wording: correct and wrong reuses
- [Figure 5](figures/fig5_oracle_bound.svg) — a global threshold against the per-entry oracle

Sections 1–6 are planning documents written before any neural model was run.
They are part of the pre-registration record and are kept for that reason.

---

## 1. The problem statement

The sentence we started from —

> *In text-to-SQL, near-misses on parameters such as dates, merchants and
> accounts score higher than correct rephrasings. No threshold, global or
> per-entry (vCache), can separate them. Only splitting the parameters out of
> the embedding can.*

— is **a hypothesis plus a conclusion, not a problem statement**, and two of
its three sentences overclaim:

- *"score higher"* is, so far, one measurement on one embedding model
  (text-embedding-004: 0.9953 for "this month" against "last month", 0.9780 for
  the best correct rephrasing, observed in the production configuration).
- *"No threshold … can"* is only provable **at zero false reuse**, and only
  against an oracle bound (section 4). vCache trades a user-set error rate for
  hits; at a non-zero error rate it can and will reuse.
- *"Only splitting … can"* is unfalsifiable as worded, and the baseline run
  below already shows it is incomplete: splitting out parameters does nothing
  for questions that share every parameter but compute something different
  (sum vs count, spend vs refunds, X vs everything except X).

### Problem statement (use this)

> Semantic caches for LLM-generated SQL reuse a stored query when a new
> question's embedding is close enough to a cached one. In analytical questions,
> the tokens that most change the answer — the time window, the merchant, the
> account, the threshold — are short spans inside otherwise identical wording.
> We ask whether sentence embeddings place such **parameter near-misses** closer
> to the cached question than genuine rephrasings; if so, how much safe reuse any
> similarity threshold can deliver, global or per cache entry; and how much a
> design that **separates parameters from the embedded text** recovers, and what
> it leaves unsolved.

### Research questions

| | Question | Measured by |
|---|---|---|
| RQ1 | How often does a parameter near-miss score at or above the best correct rephrasing of the same cached question, across embedding models and parameter types? | Strong/weak inversion rate per cached question (report section B) |
| RQ2 | At zero false reuse, what share of queries can a global threshold reuse correctly, and what is the ceiling for any per-entry threshold? | `raw_global`, `raw_oracle_entry` (report section C) |
| RQ3 | How much does parameter separation recover, under oracle and under real parameter extraction, and which near-misses remain? | `split_full`, `split_template`; residual by `intent_near_miss` dimension |

### Hypotheses — pre-registered 2026-10-28, before any neural model was run

These were committed before the first neural embedding was computed; that commit
is the evidence. A threshold chosen after seeing results is not a test.

- **H1 (inversion is general) — the go/no-go rule.**
  - **Metric:** the strong inversion rate in the `param_near_miss` row of
    report section B. It is the share of cached questions where some parameter
    near-miss scores ≥ the best correct question.
  - **GO** only if, in **all 4** open models below, the rate is ≥ **0.30** and
    the lower bound of its 95% bootstrap CI is > **0.20**.
  - **Otherwise NO-GO.** Narrowing to a single dimension (period only, say) after
    the fact counts as a new hypothesis, to be tested on fresh data, not as a pass.
  - **The 4 models:**
    - `sentence-transformers/all-MiniLM-L6-v2`
    - `sentence-transformers/all-mpnet-base-v2`
    - `BAAI/bge-base-en-v1.5`
    - `intfloat/e5-base-v2`, with the `"query: "` prefix
  - **text-embedding-004** (the production model) is reported alongside, but it
    does not count toward the rule. It is the model the observation came from,
    so it cannot also be the test of generality.
  - **The lexical TF-IDF control** does not count either.
  - **Dataset:** `pairs.jsonl` SHA-256 `2fbf585caab5daaa70283afbd96f1e960dd8abcf509d9969129cfd3cadfd75bb`,
    `questions.jsonl` SHA-256 `91f52c7c28f373ba5759982f1cddc3ca5fa031ca518f843ab1f493be65d446d3`
    (generator 1.0.0, seed 20261027).
  - **Deviation from the plan:** step 2, the blind label audit, is deferred so
    the gate can run first. If the audit changes any label, the gate is re-run on
    the corrected dataset, and both results are reported.
- **H2 (thresholds cannot recover it).** At zero false reuse, `raw_oracle_entry`
  reuses less than half of what `split_full` reuses. *Secondary; adopted as
  originally proposed. Not part of the go/no-go.*
- **H3 (separation is incomplete).** *Secondary; adopted as originally proposed.* Under parameter separation, intent
  near-misses (aggregation, direction, negation, measure, grouping) remain the
  dominant source of false reuse.

### The claim the paper can make if H1–H3 hold

> Parameter near-misses invert the similarity ordering that threshold-based
> semantic caches rely on. Where the inversion occurs, no per-entry threshold
> yields a correct reuse without a false one. Moving parameters into the cache
> key recovers X% safe reuse where thresholds recover Y%, and leaves intent
> near-misses as the open problem.

The argument that turns an observation into a result is the **oracle bound**
(section 4): it covers vCache and every other per-entry method at zero error,
without having to reimplement them.

---

## 2. What is in this folder

| File | Purpose |
|---|---|
| `generate_dataset.py` | Builds the dataset deterministically from a seed. Labels are computed from structure, never typed. |
| `data/questions.jsonl` | 1,358 questions. Each has `text`, `masked_text` (parameters replaced by `[PERIOD]`, `[MERCHANT]`, …), `intent`, normalised `params`, and `is_anchor`. |
| `data/pairs.jsonl` | 1,496 labelled pairs (cached question → new question) with `relation`, `dimension`, `kind`, `same_wording`, `same_sql`, `same_template`. |
| `data/review_sheet.csv` | The same pairs, shuffled, **labels removed** — for the blind second labeller (step 2). |
| `data/manifest.json` | Seed, reference date, counts by pair type, label rules, SHA-256 of every file. |
| `evaluate.py` | Embeds with one model, writes `results/<model>/report.md` and `report.json`. `--summarize` builds the cross-model table. |
| `requirements.txt` | numpy always; sentence-transformers or google-genai depending on the embedder. |

### How labels are defined

Every question is rendered from an intent (what is computed), a template (the
wording), and parameter values with a chosen surface form. Two questions are:

- **`same_sql`** when the intent and the normalised parameters are equal.
  Periods are normalised to absolute date ranges against a fixed reference date
  of **2026-10-27**, which is why "last month" and "in September 2026" are
  equivalent and "last month" and "in the last 30 days" are not.
- **`same_template`** when the intent is equal. This is the label for a design
  that reuses the SQL *template* and refills the parameters.

### What the pairs are

| Relation | `same_sql` | What it tests | Count |
|---|---|---|---:|
| `paraphrase` | ✔ | Different template, same intent and parameters | 384 |
| `equivalent_surface` | ✔ | Same template, one parameter reworded with the same value ("Costco" → "Costco Wholesale", "last month" → "in September 2026") | 262 |
| `param_near_miss` | ✘ | One parameter changed to a confusable value. Period: `adjacent` (this → last month) or `granularity` (last month → last 30 days). Also merchant, category, account, amount, top-N. Mostly the same template; one reworded version per slot | 637 |
| `intent_near_miss` | ✘ | Same parameters, different computation: aggregation, direction, negation, measure, grouping | 176 |
| `filter_change` | ✘ | A filter dropped or added | 37 |

`equivalent_surface` exists so that one-span negatives are always set against
one-span positives. Without it, a reviewer could say the near-misses win only
because they share a template with the cached question.

---

## 3. Running it

```bash
cd research/semantic-cache-inversion
python -m venv .venv && .venv/Scripts/activate      # Windows; source .venv/bin/activate elsewhere
pip install -r requirements.txt

python generate_dataset.py --out data               # deterministic; check the hashes match manifest.json
python evaluate.py --embedder tfidf                 # lexical control, no download
python evaluate.py --embedder st:sentence-transformers/all-MiniLM-L6-v2
python evaluate.py --embedder st:sentence-transformers/all-mpnet-base-v2
python evaluate.py --embedder st:BAAI/bge-base-en-v1.5
python evaluate.py --embedder st:intfloat/e5-base-v2 --prefix "query: "
python evaluate.py --summarize                      # writes results/SUMMARY.md
```

The model list is a starting point: two older general-purpose models and two
current retrieval models. Check each model card for its recommended input
prefix before running it — e5 requires `"query: "`, and a missing prefix is a
reviewer's easy objection.

**text-embedding-004 (the production model).** This calls Vertex AI with your
credentials, so run it yourself:

```bash
gcloud auth application-default login
python evaluate.py --embedder vertex:text-embedding-004 --project <your-project>
python evaluate.py --embedder vertex:text-embedding-004 --project <your-project> --task-type SEMANTIC_SIMILARITY
```

The first call mirrors the application exactly: 768 dimensions and no task
type, matching the production embedding configuration. The
second shows whether the task type changes the picture. About 1,500 short texts
cost a fraction of a cent.

**Any other model** (OpenAI, Cohere, a local server): write an `.npz` file with
two arrays, `texts` and `vectors`, covering every `text` and `masked_text` in
`questions.jsonl`, then run `--embedder npz:path/to/file.npz`.

---

## 4. How to read a report

**Section A — similarity by pair type.** The motivating table. The finding
holds for a model when `param_near_miss` sits at or above `paraphrase` and
`equivalent_surface`. Compare the `same wording=True` rows separately; they
answer "is it just template overlap?"

**Section B — inversion per cached question.**
- *Strong inversion*: the best-scoring wrong question scores ≥ the best correct
  one. At that cached entry, **no threshold of any kind** produces a correct
  reuse without first producing a false one.
- *Weak inversion*: it scores ≥ the worst correct one, so no threshold catches
  every correct rephrasing safely.
- Rows split the wrong questions into period, entity (merchant, category,
  account, amount, top-N) and intent near-misses. RQ1's answer is the
  `param_near_miss` row.

**Section C — cache simulation.** The 128 anchors are the cache; the 1,230 other
questions are incoming queries routed to their nearest cached entry.
- `correct reuse at 0% false reuse` — the share of all queries reused
  correctly at the best threshold that produces no false reuse.
- `raw_oracle_entry` chooses a separate threshold for every cached entry using
  the labels. That is cheating on purpose: it is the **ceiling** for vCache and
  any other per-entry method at zero error. If the ceiling is low, the
  per-entry argument is settled without reimplementing anything.
- `possible` — the share of queries for which a correct cached entry exists at
  all. It is the denominator that keeps the other numbers honest.
- Confidence intervals come from a cluster bootstrap: each cached question and
  the queries generated from it are resampled together, and the cache is held
  fixed.

### Baseline result (TF-IDF, lexical control)

Run 2026-10-27 on dataset `pairs.jsonl` SHA-256 `2fbf585c…`, 1,000 resamples:

| Design | Correct reuse at 0% false reuse [95% CI] | Possible |
|---|---|---:|
| raw_global | 0.000 [0.000, 0.000] | 0.532 |
| raw_oracle_entry | 0.002 [0.001, 0.011] | 0.532 |
| split_full (oracle params) | 0.225 [0.210, 0.242] | 0.532 |
| split_template (oracle params) | 0.952 [0.937, 0.965] → **0.957 [0.942, 0.970]** | 0.995 → **1.000** |

Strong inversion against parameter near-misses: 0.992 [0.977, 1.000].

*Correction, 2026-10-28:* `split_template` compared slot lists in template
order, so "…{period}, not counting {category}" and "…except {category}
{period}" counted as different slots and some valid reuses were skipped. It now
compares slot sets. The error was conservative: it never caused a false reuse.
It changed only the `split_template` column, by +0.005 in every model; every
other number was rerun and is identical. Found by the gold-extraction
sanity check in section 9.

**This proves nothing about embeddings** — a word-overlap model is bound to score
"this month" close to "last month". It is here to verify the harness, and as the
control that any neural model must be compared with. Two things in it are worth
noticing, though:

1. `split_full` reaches only 0.225 of a possible 0.532. With the parameters
   exact, what still forces the threshold up is intent near-misses: "How much did
   I spend at [MERCHANT] [PERIOD]?" against "How many transactions did I have at
   [MERCHANT] [PERIOD]?". That is H3, showing up in the control already.
2. `split_template` at 0.957 is **inflated by construction** — see threat 1.

---

## 5. Threats to validity — built into this dataset

Read these before trusting any number, and put them in the paper.

1. **Closed template vocabulary.** Every question comes from 4–6 templates per
   intent, so a query's masked text often exactly matches a cached entry's, and
   the `split_*` designs score well partly for that reason. Real users do not
   write from templates. Step 4a fixes this, and **no claim about `split_*`
   should be made until it has**.
2. **Rephrasings are templated too.** Lexical diversity among the positives is
   limited. That makes the raw inversion more likely in neural models than real
   traffic would, not less — another reason for step 4a.
3. **Reference-date semantics.** "This year" and "in 2026" are labelled
   equivalent because no transaction can be dated after the reference date.
   Someone could reasonably disagree. Step 4d replaces these definitions with
   execution results.
4. **Oracle extraction.** The `split_*` designs are given the gold parameters.
   Step 5 measures the cost of real extraction.
5. **One domain, one schema, English only.**
6. **Labels are equivalence of intent and parameters, not of query results.**
   Step 4d closes this.

---

## 6. Step-by-step plan

Each step ends in an artefact; don't start the next without it.

### Step 1 — Freeze the labels (½ day)
1. Regenerate and confirm the hashes in `data/manifest.json` match.
2. Write your H1–H3 thresholds into section 1 of this file.
3. Commit the dataset, the manifest and this README **before embedding with any
   neural model**. The commit is your evidence that labels and thresholds came
   first.

*Artefact: a commit hash that predates every neural result.*

### Step 2 — Audit the labels blind (1 day, needs a second person)
1. Give a colleague 150 random rows of `data/review_sheet.csv`. It has no labels
   and no relation types. Ask them to fill `reuse_sql_is_correct` with Y or N.
2. Compute agreement with `same_sql`:
   ```python
   import csv, json
   gold = {json.loads(l)["pair_id"]: json.loads(l)["same_sql"] for l in open("data/pairs.jsonl", encoding="utf-8")}
   rows = [r for r in csv.DictReader(open("filled_sheet.csv", encoding="utf-8")) if r["reuse_sql_is_correct (Y/N)"]]
   a = [gold[r["pair_id"]] for r in rows]; b = [r["reuse_sql_is_correct (Y/N)"].strip().upper() == "Y" for r in rows]
   po = sum(x == y for x, y in zip(a, b)) / len(a)
   pe = (sum(a) / len(a)) * (sum(b) / len(b)) + (1 - sum(a) / len(a)) * (1 - sum(b) / len(b))
   print(f"n={len(a)} agreement={po:.3f} kappa={(po - pe) / (1 - pe):.3f}")
   ```
3. Read every disagreement. If a whole class is disputed (for example "this
   year" against "in 2026"), change the rule in the generator, regenerate, and
   recommit — this is the one moment you may change labels.

*Artefact: kappa, plus a list of disagreements and how each was resolved.
Kappa ≥ 0.8 is a common bar for "the labels are not the problem".*

### Step 3 — The go/no-go run (1–2 days)
1. Run the lexical control and the four open models from section 3. Then run
   text-embedding-004 yourself, with and without `SEMANTIC_SIMILARITY`.
2. `python evaluate.py --summarize`, then compare the `param_near_miss`
   column with your H1 threshold.
3. **Decide:**
   - **Go** if H1 holds. The inversion is a property of embeddings, not of one
     model.
   - **Stop** if it shows only in text-embedding-004 or only in the lexical
     control. The claim then shrinks to "scores overlap", which vCache already
     reports. Move to the alternative topic (accounting identities as a
     label-free extraction check).
   - **Narrow** if it holds for periods but not for entities, or the reverse. A
     paper about temporal near-misses alone is still a paper.
4. Sanity check: the new data should reproduce the original production
   observation. In the text-embedding-004 report, look for a
   "this month"/"last month" merchant pair scoring above that anchor's best
   rephrasing.

*Artefact: `results/SUMMARY.md` and a written go/no-go decision.*

### Step 4 — Make the dataset defensible (1–2 weeks)
- **4a. Human-written queries (the most important step).** Give 2–3 people a
  list of specifications — intent plus parameters, never a template — and ask
  each to write 2–3 questions however they would naturally ask. For example: "you
  want the number of purchases at Target in September 2026". Aim for 300+
  questions. Label them from the specification, then use them as held-out
  queries against the generated cache. This addresses threats 1 and 2.
  Extending `generate_dataset.py` to read a CSV of `spec_id, intent, params,
  text` is a small change.
- **4b. Template hold-out.** Split each intent's templates into a cache half and
  a query half, so no query can match a cached template exactly. This is a
  generator option worth adding, and it is cheaper than 4a, though weaker.
- **4c. A second schema.** Re-run on a public text-to-SQL benchmark database.
  Verify which benchmarks include a finance-like database before choosing one;
  I have not checked BIRD's or Spider's contents.
- **4d. Execution-equivalence labels.** Write gold SQL for each intent, run each
  question's SQL against a small synthetic transactions table, and confirm that
  `same_sql` holds exactly when the result sets match. This removes threats 3
  and 6.

*Artefact: dataset v2 with its own manifest, plus a short labelling protocol.*

### Step 5 — Real parameter extraction (3–5 days)
1. Build an extractor that returns normalised parameters and the spans to mask:
   rules plus a date normaliser, or an LLM with a structured-output schema
   (the application already enforces response schemas for extraction).
2. Report slot accuracy on its own, by slot type.
3. Re-run the `split_*` designs with extracted parameters in place of gold ones
   (add a `--params-file` option to `evaluate.py`). Report the gap to the oracle.
   That gap is the honest cost of the design.

*Artefact: an extraction accuracy table and split-design results under real
extraction.*

### Step 6 — Stronger baselines (3–5 days)
Reviewers will ask "why not just verify before reusing?" Answer with numbers:
- **vCache itself** at its own error bounds, if the authors' code is public (check
  first). Report it at δ = 1% and 5% alongside the oracle bound at 0%.
- **A cross-encoder verifier** run on the top-1 match before reuse.
- **An LLM judge** run on the top-1 match. Record its cost and added latency per
  query, because a verification call can cost more than the generation the
  cache was meant to save.

*Artefact: one table of correct reuse, false reuse, added latency and cost per
query, by design.*

### Step 7 — Statistics that survive review (1–2 days)
- Keep the cluster bootstrap. Regenerate the dataset with 3 seeds and report
  how much the results vary between them.
- Report every number per dimension (period adjacent, period granularity,
  merchant, category, account, amount, top-N; and each intent relation).
- Report the thresholds that achieved each headline number. A reader should be
  able to deploy the result.

### Step 8 — Literature check before writing (½ day)
Already known, from 2026-10-27 searches:
- **vCache** (arXiv 2502.03771): a global threshold is insufficient, so it
  learns a threshold per entry under an error bound.
- **MeanCache** (arXiv 2403.02694): the false-hit versus missed-hit trade-off.
- **AWS architecture blog**: parameterised Text2SQL templates, with no false-reuse
  evaluation.
- **arXiv 2605.20630**: time-aware semantic caching for agent plans; proposes
  parameter-aware caching as future work.

Before drafting, search arXiv and the ACL Anthology for "NL2SQL cache", "text-to-SQL
semantic cache", "query template cache", "temporal expressions sentence
embeddings" and "numeracy embeddings". If someone has published an evaluated
parameter-separated Text2SQL cache, your contribution narrows to the inversion
measurement and the oracle bound. That is still publishable, but it changes the
framing.

### Step 9 — Write-up
Outline:
1. Introduction — the Costco "this month" / "last month" example and the
   production numbers.
2. Background — semantic caching, vCache, MeanCache, template caching.
3. Definitions — strong and weak inversion, and the oracle per-entry bound with
   its one-paragraph proof: if strong inversion holds at entry *e*, no
   threshold at *e* admits a correct reuse without a false one.
4. Dataset and labelling protocol, including kappa.
5. RQ1 — inversion across models and dimensions.
6. RQ2 — thresholds against the oracle bound.
7. RQ3 — parameter separation under oracle and real extraction; the intent
   near-misses that remain.
8. Threats to validity (section 5).
9. Release: dataset, generator and harness.

**Venue.** Aim realistically at an IEEE conference industry or practitioner
track, a workshop on LLM systems or data management, or a practitioner magazine
article. A top-tier research venue would need the 4a/4d dataset at larger scale
and a stronger novel method than parameter separation.

### When to stop

- H1 fails in step 3.
- Step 8 finds an evaluated parameter-separated Text2SQL cache, *and* someone
  has already reported the inversion.
- Kappa in step 2 stays below about 0.7 after one round of rule fixes. That
  means the task itself is ambiguous, which is a different paper.

---

## 7. Gate result — 2026-10-28: **GO**

Judged against the H1 rule pre-registered in commit `7ca986a`, on dataset
`pairs.jsonl` `2fbf585c…`, with 1,000 cluster-bootstrap resamples.

The table shows strong inversion against parameter near-misses. **Rule: ≥ 0.30,
with the CI lower bound > 0.20, in all 4 open models.**

| Model | Counts toward rule | Strong inversion [95% CI] | Passes |
|---|---|---|---|
| all-MiniLM-L6-v2 | yes | 0.469 [0.383, 0.555] | ✔ |
| all-mpnet-base-v2 | yes | 0.586 [0.508, 0.672] | ✔ |
| bge-base-en-v1.5 | yes | 0.562 [0.477, 0.648] | ✔ |
| e5-base-v2 (`query: `) | yes | 0.547 [0.461, 0.641] | ✔ |
| text-embedding-004 (production configuration) | no | 0.523 [0.438, 0.617] | — |
| text-embedding-004, `SEMANTIC_SIMILARITY` | no | 0.484 [0.398, 0.578] | — |
| TF-IDF (lexical control) | no | 0.992 [0.977, 1.000] | — |

H1 holds in all four. The production model and its similarity task type agree,
so the task type does not remove the effect.

### What the result is — and is not

**1. It is temporal, not "parameters" in general.**
- In every neural model, every strong inversion was caused by a **period**
  near-miss.
- Entity near-misses (merchant, category, account, amount, top-N) invert for
  only 0–2% of cached questions.
- Entities do still **overlap** with correct rephrasings. Their weak inversion is
  61–88%, so a threshold that keeps every rephrasing admits them. They are
  unsafe, but they are not inverted.
- The registered metric passed as registered. The paper's claim, however, must
  be about time expressions, not about "dates, merchants and accounts".

**2. Specifically, it is relative ("this" ↔ "last") time expressions.** The table
shows strong inversion by the cached question's period. Six of the seven periods
are shown; the seventh, `last_month`, ranges from 0.57 to 0.71.

| Cached period | MiniLM | mpnet | bge | e5 | text-emb-004 |
|---|---:|---:|---:|---:|---:|
| this_week | 0.38 | 0.71 | 0.81 | 0.81 | 0.81 |
| this_month | 0.59 | 0.76 | 0.76 | 0.82 | 0.76 |
| this_year | 0.42 | 0.63 | 0.84 | 0.84 | 0.74 |
| last_year | 0.88 | 0.76 | 0.76 | 0.82 | 0.76 |
| q3_2026 (neighbour Q2 2026) | 0.55 | 0.65 | 0.15 | 0.00 | 0.00 |
| last_3_months (only granularity neighbours) | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

- **Relative calendar periods invert in every model.**
- **Explicit quarters** ("Q3 2026" → "Q2 2026") are separated correctly by three
  of the five neural models.
- **Granularity changes** ("last 3 months" → "last 6 months" or "Q3 2026") never
  invert.

**3. The "embeddings can't know today's date" objection does not explain it.**
- 65 of the 646 correct pairs need the reference date to be equivalent, such as
  "last year" ↔ "during 2025".
- Recomputing inversion without them leaves every rate **unchanged**, in every
  model.
- So each inverted question's near-miss outscores even the rephrasings that need
  no date knowledge. For example: "What were my overall expenses **this** year?"
  scores 0.984 against "… **last** year?", while "What was my total spending last
  year?" scores 0.875 (mpnet).

![Figure 1: The inversion concept — a period swap outscores every rewording](figures/fig1_inversion_concept.svg)

**4. Secondary hypotheses, under the step-5 caveats** (oracle parameters,
templated wording):
- **H2 holds.** At zero false reuse, the per-entry oracle reuses 6.6–11.0% of
  queries; `split_full` reuses 21.3–27.3%. A global threshold reuses 0.5–1.8%.
- **H3 holds by construction of `split_full`.** With parameters exact, the only
  remaining false candidates are intent near-misses, and they hold `split_full`
  to about 0.22–0.27 of a possible 0.53.
- `split_template`'s 0.96 is the template artefact described in section 5
  (threat 1), and supports no claim. (After the slot-order correction in
  section 4, it is 0.96–1.00.)

### Consequence for the problem statement

> Relative time expressions ("this month" / "last month") invert the similarity
> ordering that threshold-based semantic caches rely on, in all six neural
> embedding configurations tested. For about half of cached questions, the
> wrong-period question scores at or above every correct rephrasing, so no
> threshold of any kind reuses them safely. Other parameters (merchants,
> categories, accounts) overlap with correct rephrasings but do not invert.

Next: step 2 (the blind label audit), then step 4a (human-written questions).
The period finding needs testing above all on questions people actually write.

---

## 8. Extended evaluation — 2026-10-28 (after the gate, not part of it)

Eleven more configurations were run on the same frozen dataset: Google's
`gemini-embedding-001`, three Voyage models (Voyage is the provider Anthropic's
documentation points to, since Anthropic has no embedding model of its own),
OpenAI's `text-embedding-3-small` and `text-embedding-3-large` (default
dimensions), and three recent open models. AWS models were not run.

### Results

The table shows the pre-registered metric (strong inversion against parameter
near-misses), plus correct reuse at zero false reuse.

| Model | Year | Strong inversion [95% CI] | Global threshold @0 | Oracle per-entry @0 | split_full @0 |
|---|---|---|---:|---:|---:|
| all-MiniLM-L6-v2 | 2021 | 0.469 [0.383, 0.555] | 0.008 | 0.071 | 0.213 |
| all-mpnet-base-v2 | 2021 | 0.586 [0.508, 0.672] | 0.018 | 0.066 | 0.215 |
| e5-base-v2 | 2023 | 0.547 [0.461, 0.641] | 0.009 | 0.081 | 0.214 |
| bge-base-en-v1.5 | 2023 | 0.562 [0.477, 0.648] | 0.005 | 0.081 | 0.218 |
| text-embedding-3-small | 2024 | 0.562 [0.477, 0.648] | 0.002 | 0.064 | 0.214 |
| text-embedding-3-large | 2024 | 0.414 [0.328, 0.508] | 0.012 | 0.098 | 0.225 |
| mxbai-embed-large-v1 | 2024 | 0.508 [0.422, 0.594] | 0.006 | 0.106 | 0.226 |
| snowflake-arctic-embed-l-v2.0 | 2024 | 0.508 [0.422, 0.594] | 0.021 | 0.107 | 0.224 |
| text-embedding-004 | 2024 | 0.523 [0.438, 0.617] | 0.005 | 0.093 | 0.242 |
| text-embedding-004, SEMANTIC_SIMILARITY | 2024 | 0.484 [0.398, 0.578] | 0.011 | 0.110 | 0.273 |
| voyage-3-large | 2025 | 0.297 [0.219, 0.375] | 0.011 | 0.144 | 0.272 |
| voyage-3.5 | 2025 | 0.445 [0.352, 0.539] | 0.006 | 0.114 | 0.249 |
| gemini-embedding-001 | 2025 | 0.438 [0.352, 0.531] | 0.002 | 0.102 | 0.320 |
| Qwen3-Embedding-0.6B | 2025 | 0.219 [0.156, 0.297] | 0.011 | 0.112 | 0.215 |
| voyage-4 | 2026 | **0.156 [0.102, 0.227]** | 0.063 | 0.168 | 0.300 |

Years are approximate release years.

Correct reuse is possible for 0.532 of queries in every row.

**Under the pre-registered rule, voyage-4, Qwen3 and voyage-3-large would not
pass.** Strong inversion falls in the newest models.

### What is actually falling — decomposed (exploratory, defined after seeing the data)

Strong inversion takes the best of **all** correct questions. Those come in two
kinds, and the newest models treat them differently. So the comparison was
split. In both, the period near-miss uses the same wording as the cached
question, with only the period changed.

- **A — period swap ≥ the best *reworded* correct question** (a different
  template, the same meaning). This is how users usually rephrase.
- **B — period swap ≥ the best *one-span* correct question** that needs no date
  knowledge ("this month" → "so far this month", "last month" → "in the previous
  month").

| Model | A: swap ≥ reworded [95% CI] | B: swap ≥ one-span [95% CI] |
|---|---|---|
| all-MiniLM-L6-v2 | 0.96 [0.93, 0.99] | 0.54 [0.45, 0.63] |
| all-mpnet-base-v2 | 0.97 [0.94, 0.99] | 0.69 [0.61, 0.77] |
| e5-base-v2 | 0.92 [0.88, 0.97] | 0.61 [0.52, 0.71] |
| bge-base-en-v1.5 | 0.88 [0.81, 0.93] | 0.70 [0.62, 0.78] |
| text-embedding-3-small | 0.98 [0.95, 1.00] | 0.75 [0.67, 0.83] |
| text-embedding-3-large | 0.95 [0.90, 0.98] | 0.56 [0.47, 0.65] |
| mxbai-embed-large-v1 | 0.87 [0.80, 0.92] | 0.56 [0.46, 0.65] |
| snowflake-arctic-embed-l-v2.0 | 0.84 [0.78, 0.90] | 0.56 [0.47, 0.65] |
| text-embedding-004 | 0.92 [0.88, 0.96] | 0.59 [0.50, 0.68] |
| text-embedding-004, SEMANTIC_SIMILARITY | 0.90 [0.84, 0.95] | 0.54 [0.45, 0.64] |
| voyage-3-large | 0.82 [0.75, 0.89] | 0.44 [0.35, 0.53] |
| voyage-3.5 | 0.91 [0.87, 0.96] | 0.50 [0.41, 0.60] |
| gemini-embedding-001 | 0.93 [0.88, 0.97] | 0.44 [0.35, 0.53] |
| Qwen3-Embedding-0.6B | 0.95 [0.91, 0.98] | 0.21 [0.14, 0.28] |
| voyage-4 | 0.84 [0.77, 0.90] | 0.14 [0.07, 0.21] |

Sample sizes: A has n = 128 cached questions, B has n = 111.

**Reading:**
- **A is stable across every model and year, at 0.82–0.98.** A one-word period
  swap of a cached question outscores every differently-worded correct question
  for most cached questions, in the newest models too.
- **B is what is improving.** The newest models increasingly rank "so far this
  month" above "last month" when the rest of the wording is identical. This is
  what moves the strong-inversion rate.
- **Operationally, A is the one that matters.** A cache's value is catching
  rewordings, and a threshold low enough to accept a reworded question accepts
  the period swap first for 82–98% of cached questions.
- **OpenAI fits the same pattern.** Both 2024 models invert A (0.95, 0.98).
  `text-embedding-3-small` has the highest B of any model (0.75), and the larger
  `text-embedding-3-large` is lower (0.56). Size alone does not explain B across
  vendors (mpnet is larger than MiniLM and scores higher). B declines roughly
  with release date: 0.54–0.75 for 2021–2024 models, 0.21–0.50 for 2025, 0.14
  for 2026. That is 15 uncontrolled models, so it is a trend, not a finding.
  Neither OpenAI model separates the reworded case.
- **The cache simulation agrees.** Even the best model (voyage-4) reuses only
  6.3% of queries safely with a global threshold, against 53% possible.

### A confound this exposed (fix in dataset v2)

`last_year` has no one-span correct question that avoids a date, because its
only aliases are "in 2025" and "during 2025". So its 17 cached questions are
missing from comparison B. They also keep strong inversion high (0.71–0.76) in
every model, newest included. That persistence is a gap in the dataset, not a
finding.

Dataset v2 should give every period a one-span alias that needs no date (for
`last_year`: "the previous year", "the prior year"). Changing the frozen v1
dataset is not allowed.

### Revised claim (exploratory until confirmed on fresh data)

> When a cached analytical question is repeated with only its time period
> changed ("this month" → "last month"), the new question scores higher than
> differently-worded questions with the same meaning, for 82–98% of cached
> questions, in all 15 embedding configurations tested (2021–2026): three
> commercial APIs (Google, Voyage, OpenAI) and six open-model publishers.
> Newer models increasingly separate period swaps from minimally edited
> equivalents, but not from reworded ones. So a global similarity threshold
> cannot accept rewordings without also accepting wrong-period reuse.

Comparisons A and B were defined after seeing results. They are exploratory, and
the paper must present them that way. Confirm them on dataset v2 with
human-written questions (step 4a), with A and B pre-registered before that run.

---

## 9. Step 5 pre-registration — real parameter extraction (frozen 2026-10-28)

Written and committed before any LLM extractor was run on any dataset question.
The one exception, Duckling on the period wordings, is disclosed below.

### Question

How often does the template cache reuse SQL wrongly, and why, when the
parameters come from a real extractor rather than the gold labels? This is the
second half of RQ3. Industry practice has moved to this design (see the sources
below), but none of the sources found reports a false-reuse rate for it.

### Extractors (`extract.py`)

| Arm | Role | What it is |
|---|---|---|
| `gemini:gemini-3.1-flash-lite` | **primary** | The application's query-path model (`rewriter_model`, `backend/src/fin_insights/config.py:123`), called the way the app calls Gemini: temperature 0, `response_json_schema` enforced (`vertex_client.py:1618-1625`), location `global` (`config.py:105`). |
| `gemini:gemini-3.5-flash` | secondary | The application's `nlq_model` (`config.py:121`), called the same way. |
| `duckling` | secondary | Rule-based. Image `rasa/duckling@sha256:459e6033f87b0f3f525ed0d0066ae89cfe31d512f32ac1d469431fa6ce1bdef5` (built 2022-04-21). Handles period, amount and top-N; it is not told the dataset's conventions. Merchants, categories and accounts come from a gazetteer of the dataset's own wordings, which is an **entity oracle**, so this arm measures temporal and numeric extraction only. |
| `gold` | sanity check | The labels. It must reproduce the oracle designs exactly, and it does (bge, every number identical). |

**What the Gemini prompt states:**
- the reference date
- the dataset's date conventions, as a production prompt states its own
- the canonical ids of merchants, categories and accounts, since an app knows its own taxonomy and the user's accounts

Aliases ("Costco Wholesale", "fuel", "American Express card") are **not** listed;
mapping them is part of the task.

### Metrics

**Extraction**
- Slot precision, recall and F1 on exact normalised values, plus frame
  accuracy (every slot of a question right). These are the standard pair for
  slot filling on ATIS and SNIPS ([survey, arXiv 2103.03095](https://arxiv.org/pdf/2103.03095)).
- A wrong value counts as one false positive and one false negative.
- Cluster-bootstrap 95% CIs.

**Cache (`evaluate.py --extracted`)**
- `split_full_extracted` and `split_template_extracted` route on extracted
  values and extracted masked text only. Correctness is judged against gold.
- A template reuse is correct only if two things hold: the cached entry has the
  query's intent, **and** the query's own values were extracted exactly.

**Operating point**
- The threshold at which the design's oracle twin had zero false reuse. It is
  calibrated once on gold and then frozen: what a team would calibrate in the
  lab and then deploy.
- Reported at that threshold:
  - the false share of reuses
  - correct reuse
  - the cause of every false reuse: wrong template, wrong values, or both

**Embedders**
- The four open gate models (MiniLM, mpnet, bge, and e5 with `query: `) decide.
- text-embedding-004 (production) is reported but does not count toward the
  decision.

### Where the 1% bar comes from

- Portkey (Swetha Sridhar, 18 Apr 2026) recommends backtesting on about 5,000
  real queries and tuning "until accuracy consistently stays above 99%"
  ([source](https://portkey.ai/blog/semantic-caching-thresholds/)).
- A production NL-to-SQL cache reports 98.7% accuracy on direct cache returns,
  i.e. 1.3% wrong ([arXiv 2601.11687](https://arxiv.org/html/2601.11687v1)).

A false share of at most 1% is at least as strict as both.

### Decision rule

Let F be the calibrated false share of `split_template_extracted` under the
primary extractor. The outcomes are checked in this order, and each must hold
for all four open embedders.

| Outcome | Condition | Claim |
|---|---|---|
| **O3: no advantage** | `split_template_extracted`'s correct reuse at ≤1% false reuse is not above `raw_global`'s at ≤1% | Neither design reuses this kind of question safely. |
| **O1: extraction adds no measurable risk** | F ≤ 1% | The parameter-split design survives real extraction on this data. |
| **O2: the risk moves to extraction** | otherwise | Named by the dominant cause in the breakdown and the slots and periods behind it. |

### How each outcome may be read (fixed in advance)

The v1 questions come from 4–6 templates per intent with a closed vocabulary
(threat 1). That makes **both** extraction and template matching easier than
they are in real traffic. So the outcomes are not symmetric:

- **O2 or O3 on v1 is strong evidence.** The design fails even on easy input.
- **O1 on v1 is weak evidence.** It shows extraction did not break on templated
  questions, and says nothing about real ones. "Template caching is safe" may
  not be claimed until step 4a (human-written questions) or 4b (template
  hold-out).

### Disclosed before freezing

**Duckling was probed** on the dataset's 28 period wordings (not on full
questions) while `extract.py` was being designed, so its period behaviour is
known in advance:
- "year to date", "in Q3 2026" and "in Q2 2026" are not parsed.
- "last N months" becomes whole calendar months ending last month. For example,
  "last 3 months" is 07-01 to 09-30, where the dataset uses the rolling
  07-28 to 10-27.
- "last 30 days" becomes 09-27 to 10-26, which excludes today; the dataset uses
  09-28 to 10-27.
- "this month" and "this year" become the whole month or year, which
  `extract.py` clips to the reference date.

Duckling's period accuracy is therefore largely predictable, which is why it is
secondary.

**Other disclosures:**
- No Gemini model has been run on any dataset question.
- The gold sanity check found the slot-order bug corrected in section 4.
- The routing and cause attribution were checked on a synthetic extraction with
  5% of periods corrupted (run in a scratch directory, not committed). It
  produced 62 false template reuses, all attributed to wrong values. The
  full-SQL design stayed at 0 false reuses, because a corrupted key simply
  misses.

### Out of scope here

- **Date conventions are genuinely ambiguous.** "Last 3 months" can be calendar
  or rolling: Duckling and the dataset disagree, and both are defensible. The
  Gemini prompt states the dataset's convention.
- **Relative SQL is not tested.** The production NLQ writes relative SQL
  (`CURRENT_DATE`, `backend/src/fin_insights/adapters/llm/prompts/v1/nlq/_examples.py:29`).
  A cache keyed on relative tokens ("last_month") instead of absolute ranges is
  an alternative design not tested here.

### Commands

```
docker run -d --name duckling-research -p 8010:8000 rasa/duckling@sha256:459e6033f87b0f3f525ed0d0066ae89cfe31d512f32ac1d469431fa6ce1bdef5
python extract.py --extractor duckling
python extract.py --extractor gemini:gemini-3.1-flash-lite --project <gcp-project>
python extract.py --extractor gemini:gemini-3.5-flash --project <gcp-project>
# for each extractor x {MiniLM, mpnet, bge, e5 --prefix "query: "}:
python evaluate.py --embedder <embedder> --extracted results/extraction/<extractor>/extracted.jsonl
python evaluate.py --summarize-extraction
```

---

## 10. Step 5 results — 2026-10-28

### Decision: O2, the risk moves to extraction

The rule from section 9 was applied in the order it was written, to the
primary extractor (`gemini-3.1-flash-lite`).

| Embedder | O3: template @≤1% > raw @≤1%? | O1: F ≤ 1%? |
|---|---|---|
| MiniLM | 0.020 > 0.008, yes | F = 5.69% [3.70, 8.21], no |
| mpnet | 0.000 > 0.018, no | F = 5.97% [3.91, 8.49], no |
| bge | 0.022 > 0.005, yes | F = 5.82% [3.78, 8.40], no |
| e5 | 0.000 > 0.009, no | F = 5.83% [3.82, 8.37], no |

- O3 is not met, because it needs all four embedders.
- O1 fails in all four.
- **So the outcome is O2.**

In every embedder, all 66–68 false reuses were caused by wrong extracted
values. None came from a wrong template.

Per section 9, O2 on templated v1 data is **strong** evidence: the design fails
on input easier than real traffic.

### Extraction accuracy

| Extractor | Frame accuracy [95% CI] | Slot micro-F1 | Cost (from logged tokens, `pricing.py` rates) |
|---|---|---:|---|
| gemini-3.5-flash | 0.987 [0.979, 0.993] | 0.995 | ≈ $9; mean 444 thinking tokens per call |
| **gemini-3.1-flash-lite** (primary) | **0.934 [0.909, 0.957]** | 0.977 | well under $1; 0 thinking tokens |
| Duckling + entity oracle | 0.606 [0.532, 0.677] | 0.783 | free, local |

### The template cache at the threshold calibrated on gold

All four embedders agree to within 0.3 points.

| Extractor | False share of reuses | Correct reuse | Full-SQL false share |
|---|---|---|---|
| gold | 0% | 0.97 | 0% |
| gemini-3.5-flash | 0.68% [0.26, 1.22] | 0.94–0.95 | 0% |
| gemini-3.1-flash-lite | 5.7–6.0% | 0.87–0.90 | 0% |
| Duckling | 33% | 0.53–0.56 | 7–10% |

### What the errors are (every one inspected)

**gemini-3.1-flash-lite: 89 wrong questions**
- 45 add "top 1" to "biggest single thing I bought" or "most expensive
  transaction".
- 27 compute "last 30 days" as 31 days (09-27 instead of 09-28). That is every
  "last 30 days" question, although the prompt stated "the N days ending today".
- 18 drop the excluded category in "…excluding travel" or "everything but fuel".

**gemini-3.5-flash: 18 wrong questions**
- 12 add "top 1", as above.
- 5 start "last 3/12 months" one day late (today − 90 instead of today − 91),
  although the prompt gave the exact rule.
- 1 drops an excluded category.

**Duckling: 535 wrong questions**
- 47% are its own convention for rolling windows: "last 3 months" means whole
  calendar months, Jul 1 – Sep 30.
- 39% are periods it does not recognise ("Q3 2026", "year to date").
- 11% are amounts absorbed into a time: "$500 last month" becomes 05:00 on
  Sep 1.

### The finding that matters: extraction errors are invisible to similarity

For flash-lite and bge, **66 of the 68 false reuses had similarity ≥ 0.999**,
and the lowest was 0.940.

The masked question matches the cached one exactly. Only the values under the
placeholders are wrong, and similarity never sees them. So no threshold, global
or per-entry, can filter these errors; the gate they pass through is the
extractor alone.

That is the template-design counterpart of the raw-cache result. There, the
wrong question scores *above* right ones. Here, it scores *identically*.

> **Correction (2026-10-28, later the same day).** "Invisible" and "no
> threshold can filter them" overstate it. A direct test was added: among
> matches of the right intent, the AUC of similarity for separating
> value-error reuses from correct ones is **0.36–0.41**, with confidence
> intervals reaching about 0.50, across the four embedders. AUC 0.5 would mean
> no signal.
>
> - **What the signal is:** value errors score slightly *lower* on average.
>   Some errors leave words unmasked — "excluding travel" stays in the text when
>   the category is dropped — and that lowers similarity.
> - **What it is not:** a usable filter. Both medians are 1.0. In
>   `split_template_extracted`, cutting false reuses to 1% or less with a
>   label-chosen threshold leaves only 0–2.2% correct reuse, under strict and
>   template-slot scoring alike (section 10 table).
>
> The accurate claim: similarity carries only a weak signal about extraction
> errors, and no threshold separates them without discarding almost all reuse.
>
> Two further caveats:
> - On v1, most queries share an exact cached wording, which is why so many
>   matches sit at 1.0. Dataset v2's held-out split tests this (section 11).
> - The "≥ 0.999" figure in the paragraph above is partly that artefact.

### Full-SQL reuse on exact extracted keys was safe for both Gemini models

Both Gemini extractors produced 0 false reuses, at 0.19–0.21 correct reuse. A
consistent extraction error such as "30 days → 31 days" produces a key that no
other question shares, so it misses instead of matching wrongly.

It is **not** safe against an extractor whose convention merges two different
periods. Duckling maps "last 3 months" and "Q3 2026" to the same range. 20 of
its keys merge `last_3_months` with `q3_2026`, which is where its 7–10% comes
from.

### Sensitivity analyses (post-hoc, labelled as such)

**1. The "top 1" class is arguably not an error.** It is extracted the same way
for the cached and the new question, so the refilled SQL is likely identical.
Even so, a refilled template with a slot the template lacks is not well defined.
Treating these as correct:
- flash-lite (bge): 30 of 1,169 reuses remain false, **2.6%**, still above 1%.
- 3.5-flash: 4 remain, all off-by-one date errors, about **0.34%**.

**O2 does not depend on this class.**

**2. Duckling's overlap order** (time before amount) caused the 11% amount
errors. It was not changed after seeing the results.

### Deviations from section 9, all infrastructure only

- The Duckling parser crashed on interval amounts ("over $100" is an open
  interval). It was fixed to read the interval's bound before the Duckling
  results were produced.
- The first flash-lite run hit 789 Vertex 429s, because the retry did not back
  off. Backoff and `--workers` were added, and the run was resumed with 2
  workers.
  - The prompt, schema, model and settings did not change.
  - The 569 responses already received were kept.
- `--limit` was added as a smoke-test mode. It writes no results.

### What this does and does not show

**Shown, on v1:**
- Parameter-split caching moves the safety problem out of the embedding and into
  the extractor.
- A threshold cannot catch extractor errors.
- The cheap model you would put on the query path errs on 5.8% of reuses, which
  exceeds both published bars.
- The errors are date arithmetic ("30 days", "3 months") and implicit or negated
  parameters ("excluding X", "single").

**Not shown:**
- Whether the cache *adds* error compared with fresh generation. The
  production NLQ writes relative SQL (`CURRENT_DATE - INTERVAL`) and may not make
  the same arithmetic mistakes. Measuring that needs step 4d (execution
  equivalence).
- Anything about human-written questions (step 4a), which should make every
  extractor worse.

---

## 11. Pre-registration: the relative-date arm and dataset v2 (frozen 2026-10-28)

Written before any run it covers. No Gemini model has been run in relative mode
or on v2, and no embedder has been run on v2.

### Why this step

Section 10's template-slot errors from the primary extractor were mostly date
arithmetic: 26 of bge's 30 were "last 30 days" computed as 31 days. The
application never asks a model for dates; its SQL leaves them to
`CURRENT_DATE`. So it is open whether the template cache's risk is **LLM
extraction** in general or **LLM date arithmetic** in particular. A reviewer
from industry would raise this first.

### Part 1: the relative-date arm (v1, the same 1,358 questions as section 10)

**What changes, and what does not:**
- `extract.py --extractor gemini-rel:<model>`. The model *labels* the period
  (`last_n_days`, n = 30; `calendar_quarter`, 2026, 3; …) instead of computing
  it. `resolve_relative()` turns the label into dates in code.
- Verified before freezing:
  - `resolve_relative()` reproduces the dataset's ranges for all 13 periods and
    the 4 named equivalents ("October 2026" = this month, and so on).
  - The prompt outside the period section is byte-identical between the two
    arms.
  - The absolute prompt and schema are byte-identical to the section 10 run
    (commit `c79d064`).
- **The period is the only thing that differs.**

**Arms:**
- `gemini-rel:gemini-3.1-flash-lite`: primary.
- `gemini-rel:gemini-3.5-flash`: secondary and optional, not part of the
  decision.

**Primary metric: F_slots.** The calibrated false share of reuses for
`split_template_extracted_slots`.
- That design uses **template-slot scoring**: a reuse is correct if the cached
  intent matches and every slot of the template was extracted exactly. Values
  the template has no slot for are ignored, because the refilled SQL never uses
  them.
- This rule was defined after section 10's "top 1" cases. It is fixed here,
  before the relative run.
- Strict scoring is reported alongside.

**Known before freezing (disclosed):**
- F_slots for the *absolute* run (section 10) is 2.50–2.72% across the four
  embedders.
- Its strict values are 5.69–5.97%.

**Comparison:** `evaluate.py --compare` gives the paired difference, relative
minus absolute, with one cluster bootstrap over the same query groups.

**Decision.** The four open embedders must all agree.

| Outcome | Condition | Claim |
|---|---|---|
| **R1: the risk was date arithmetic** | F_slots(relative) ≤ 1% **and** the paired difference's 95% CI lies entirely below 0 | Keep date arithmetic out of the model (label it, resolve in code or SQL), and template reuse meets the 1% bar on this data. The residual risk is implicit and negated parameters. |
| **R2: the risk is broader than dates** | F_slots(relative) > 1% | Extraction is unsafe beyond date arithmetic. |
| **R3: mixed** | anything else | Report as is; no claim either way. |

**Prediction, written down but not part of the rule:** R1.
- The relative arm should remove the 26 "last 30 days" errors.
- It should leave about 4 category-drop errors, roughly 0.3%.
- If R1 fails, that prediction was wrong, and the README will say so.

### Part 2: dataset v2

**Generated with:**
- `python generate_dataset.py --v2 --out data_v2`, generator 2.0.0, seed 20261027.
- 1,295 questions, 128 cached, 1,406 pairs, 527 held-out queries.
- SHA-256 hashes:
  - `questions.jsonl`: `7eabef42…a032`
  - `pairs.jsonl`: `8b64ae31…6b10`
  - `human_spec_sheet.csv`: `32b292b5…8398`
- v1 still regenerates byte-for-byte; all three of its files were verified.

**What changed from v1:**
- "Last year" gains a date-free alias ("in the previous year"), so it now has
  13 one-span, date-free aliases.
- All aliases are used, not just the first two.
- Each intent's templates are split into a cache half and a query half.
  - Cached questions use only the cache half.
  - Paraphrases, the reworded near-miss, intent near-misses and filter changes
    use only the query half.
- Verified properties:
  - 0 held-out queries use a cached wording.
  - All 128 cached questions have a held-out paraphrase.

**Runs on v2, and what each must show:**

| Run | Rule |
|---|---|
| (a) Inversion plus comparisons A and B, on the four open models | **H-A (confirmatory):** A's 95% CI lower bound > 0.5 in all four. A is the share of cached questions whose same-wording period swap scores at or above the best reworded correct question. B is descriptive only; it now covers "last year". |
| (b) `gemini:` and `gemini-rel:` flash-lite on v2, evaluated with `--holdout` on the four open models | **Replication:** Part 1's outcome replicates if its condition also holds here for all four. F_slots, strict F and the similarity AUC are reported either way. |
| (c) Human-written questions (`human_spec_sheet.csv`, 128 specs: 64 same meaning, 64 neighbouring period) | Analysed only after its own pre-registration, written before the filled sheets are opened. |

### Commands

```
# Part 1 (needs GCP credentials)
python extract.py --extractor gemini-rel:gemini-3.1-flash-lite --project <project> --workers 2
python extract.py --extractor gemini-rel:gemini-3.5-flash --project <project> --workers 2   # optional

# Part 2b (needs GCP credentials)
python extract.py --data data_v2 --out results_v2/extraction --extractor gemini:gemini-3.1-flash-lite --project <project> --workers 2
python extract.py --data data_v2 --out results_v2/extraction --extractor gemini-rel:gemini-3.1-flash-lite --project <project> --workers 2

# Local: evaluation, comparison, v2 inversion
python evaluate.py --embedder <e> --extracted results/extraction/<x>/extracted.jsonl
python evaluate.py --compare <absolute report.json> <relative report.json>
python evaluate.py --data data_v2 --out results_v2 --embedder <e> [--holdout --extracted ...]
```

The SHA-256 of this section, from its heading to the end of the commands
block, was recorded in the working session before any run it covers:
`544f3d7e0da7af7f66747d44878177fbc370322728a9d89bcb47062bef4f3d0d`.

---

## 12. Section 11 results, so far (2026-10-28)

### Part 2a: H-A is confirmed on v2

These are the four open models, on 128 cached questions each.

| Model | A [95% CI] | B [95% CI] | Strong inversion [95% CI] |
|---|---|---|---|
| MiniLM | 0.984 [0.961, 1.000] | 0.625 [0.547, 0.711] | 0.516 [0.430, 0.602] |
| mpnet | 0.992 [0.977, 1.000] | 0.727 [0.656, 0.789] | 0.539 [0.453, 0.625] |
| bge | 0.875 [0.813, 0.930] | 0.672 [0.594, 0.750] | 0.555 [0.469, 0.641] |
| e5 | 0.922 [0.875, 0.969] | 0.633 [0.547, 0.719] | 0.562 [0.477, 0.648] |

- Every lower bound for A is above 0.5, so **H-A holds as registered**.
- B now covers all 128 cached questions, up from 111, because "last year" has
  a date-free alias.
- The A/B split was exploratory on v1 and is now confirmed on a dataset built
  after it was defined.

### Observed in the v2 gold check (not a registered hypothesis)

On held-out wording, the template cache fails even with perfect extraction.
The `--holdout` run covers 527 queries, each worded with a template no cached
entry uses. It was given the gold parameters.

| Model | raw_global @0 | split_full @0 | split_template @0 (v1: 0.97) |
|---|---:|---:|---:|
| MiniLM | 0.000 | 0.000 | **0.000** |
| mpnet | 0.008 | 0.004 | 0.294 |
| bge | 0.002 | 0.015 | 0.260 |
| e5 | 0.004 | 0.038 | 0.167 |

- v1's 0.97 was the template artefact flagged as threat 1.
- The false matches that set the threshold are **intent near-misses**:
  - aggregation: "**Sum** of my purchases at [MERCHANT]" against "**Number** of
    purchases at [MERCHANT]", 0.927 for bge
  - negation: "spend on [CATEGORY]" against "spend on everything **except**
    [CATEGORY]", 0.955 for MiniLM
  - direction: refunds against spending
- On held-out wording, the top match has the wrong intent for **92 of 527**
  queries (bge) and **157 of 527** (MiniLM).

**What this changes.** Masking the values fixes the period problem but not the
intent problem.
- Similarity cannot reliably tell sum from count, "X" from "everything except
  X", or money in from money out, once the wording differs.
- Section 4 called this H3 and found it "by construction" on v1. On held-out
  wording it is the dominant failure.

Part 1 and Part 2b are waiting for the Gemini runs.

---

## 13. Section 11 results: Part 1 and Part 2b (2026-10-28)

**Timing disclosure.** The relative run began at 18:18:25. Commit `7888f1c`,
which froze section 11, landed at 18:18:37.
- Its section hash had been recorded earlier in the session.
- No output of the run was read before the commit.

### Part 1 decision: R2, the risk is broader than dates. The prediction (R1) was wrong.

F_slots is the template-slot false share at the calibrated threshold, for
flash-lite on v1. The difference is relative minus absolute, from a paired
cluster bootstrap.

| Embedder | Absolute | Relative | Difference [95% CI] |
|---|---:|---:|---|
| MiniLM | 2.50% | 2.26% | −0.24 [−1.76, +1.57] |
| mpnet | 2.72% | **1.09%** | −1.63 [−2.80, −0.46] |
| bge | 2.57% | **1.12%** | −1.45 [−2.61, −0.25] |
| e5 | 2.66% | 2.07% | −0.59 [−1.91, +0.94] |

- F_slots(relative) is above 1% in all four, so **R2 holds as registered**.
- The improvement is significant in mpnet and bge only.
- Strict F: 4.60, 3.17, 3.45 and 4.39%, against 5.69–5.97% for the absolute
  run.

### Why: relative labels fixed every date error, and negation got worse

Errors of the same extractor, on the same questions:

| Error class | v1 absolute | v1 relative | v2 absolute | v2 relative |
|---|---:|---:|---:|---:|
| Period wrong | 27 | **0** | 29 | **0** |
| Excluded category dropped ("…excluding travel", "not counting X") | 18 / 115 (16%) | **39 / 115 (34%)** | 22 / 111 (20%) | **40 / 111 (36%)** |
| Included category wrong ("spend on travel") | 0 / 117 | 0 / 117 | 0 / 111 | 0 / 111 |
| "Top 1" added (ignored by template-slot scoring) | 45 | 42 | 48 | 43 |

**1. Date arithmetic can be fixed by design.** When the model labels the
period and code computes it, period extraction is exact on both datasets: 0 of
1,358 and 0 of 1,295 wrong. That is how the application's own SQL already works
(`CURRENT_DATE`).

**2. Negation is the residual risk, and it is fragile.**
- The same category is extracted perfectly when the question is about it, and
  dropped in 16–36% of questions that *exclude* it.
- Changing only the prompt's period section doubled the drop rate. This
  effect was not predicted.
- gemini-3.5-flash drops it in 1 of 115 (absolute run).
- A dropped exclusion turns "spending except travel" into "all spending": a
  plausible-looking wrong answer.

### Part 2b: v2 held-out wording, flash-lite

| Embedder | Reuse | F_slots absolute | F_slots relative | Difference [95% CI] |
|---|---:|---:|---:|---|
| MiniLM | 0.000 | (nothing reused) | (nothing reused) | — |
| mpnet | 0.32–0.35 | 6.47% | 9.73% | +3.26 [−0.26, +6.94] |
| bge | 0.24 | 0.79% | 4.84% | +4.05 [−0.43, +9.71] |
| e5 | 0.14–0.15 | 0.00% | 6.67% | +6.67 [0.00, +15.5] |

- **R2 replicates in three of the four.** In MiniLM the calibrated threshold
  admits no held-out query at all, so F is undefined. The replication criterion
  ("all four") is therefore **not met as registered**.
- On held-out wording the relative arm is worse. That is consistent with the
  doubled negation errors: the negation intent is one of the few the cache
  still reuses there.
- Reuse is low in every case: 0–35% of held-out queries, even before
  extraction errors (section 12).

### What the whole study now supports

Every failure is on one of the small words that change the SQL. Each one fails
somewhere different.

| Small word | Where it fails | Can design fix it? |
|---|---|---|
| **this / last** (period) | Raw-question similarity: inverted in all 15 models (A ≥ 0.82, confirmed on v2). LLM date arithmetic: 2% of questions. | **Yes.** Mask it out of the similarity, and let code or SQL compute the dates (0 errors). |
| **sum / count / average** (aggregation) | Template similarity on unseen wording: 0.93 between "Sum of purchases" and "Number of purchases" | Not by similarity |
| **except** (negation) | Template similarity (0.955); extraction (16–36% dropped, prompt-sensitive) | Not by similarity; extraction needs a stronger model or a dedicated check |
| **refund / spend** (direction) | Template similarity on unseen wording | Not by similarity |

**Not yet shown:**
- human-written questions (step 4a, spec sheet ready)
- execution against fresh generation (step 4d)
- run-to-run variance of the LLM extractors
- a second schema

---

## 14. Pre-registration: four domains and repeated runs (frozen 2026-10-28)

### Why

Every result so far is personal finance, on one schema. The failure mechanisms
(relative time, aggregation, negation, direction) are not about money. This
step tests whether they **generalise**. It also measures run-to-run variance,
which has not been measured so far.

### Data (`python generate_dataset.py --multi-domain --out data_md`, generator 3.0.0)

| Domain | Questions | Cached | Held-out queries | Negation pair |
|---|---:|---:|---:|---|
| finance | 1,295 | 128 | 527 | spend on X / everything except X |
| retail | 1,241 | 128 | 479 | revenue in a region / every region except one |
| healthcare (outpatient clinics; synthetic) | 1,399 | 145 | 524 | visits at a clinic / every clinic except one |
| it_support | 1,202 | 125 | 414 | tickets of a priority / every priority except one |

**Structure.** Every domain has the same construction and the same v2 rules:
- 14–16 intents, each with 4–5 templates
- three entity slots with aliases and look-alike neighbours, plus a numeric
  threshold, a top N and the shared period vocabulary
- the intent relations: aggregation, direction, negation, measure and grouping
- filter changes
- a cache/query template split

**Hashes.** These are in `data_md/manifest.json`; `questions.jsonl` begins:

| Domain | SHA-256 prefix |
|---|---|
| finance | `7eabef42` |
| retail | `763ab2ec` |
| healthcare | `27e8541f` |
| it_support | `e2dc8503` |

**Verified before freezing:**
- `data_md/finance` is byte-identical to `data_v2`.
- After moving the domain definitions into `domains.py`, v1 and v2 still
  regenerate byte-for-byte.
- The finance extraction prompts and schemas, both arms, are byte-identical to
  the runs already made.
- The gold check reproduces the oracle exactly in each new domain.

**Disclosed:** the bge run inside that gold check also computed bge's inversion
and A/B numbers for the three new domains. Only the `split_template` rows were
printed; nothing else was read.

**Design choices made before any run, after reading generated wordings only:**
- "patients seen" became "visits", because one patient can visit twice.
- Ambiguous "make" and "what did we sell" were replaced with explicit revenue
  wording.
- Healthcare and IT use top-N of 2, 3 or 5, because there are only 6–8
  departments or teams.
- Self-pay was replaced by Medicare Advantage, which is a sharper look-alike for
  Medicare.

### Runs

**Extraction** (author runs; tags r1–r3; same model, prompt and settings each
time):
- `gemini:gemini-3.1-flash-lite` (absolute) and
  `gemini-rel:gemini-3.1-flash-lite` (relative).
- Three repeats each, in all four domains: 24 runs.
- Finance is rerun under `results_md` for uniformity. Its `results_v2` runs are
  an earlier, independent repeat.

**Secondary:** `gemini-rel:gemini-3.5-flash`, once per domain.

**Embedders (local):** MiniLM, mpnet, bge, and e5 with `query: `. Both
non-held-out and `--holdout` runs.

### Hypotheses

The three new domains are confirmatory. Finance is already known and is
reported for completeness.

| Id | Hypothesis | Holds in a domain when | Measured on |
|---|---|---|---|
| **G1** | The period inversion generalises | Comparison A's 95% CI lower bound > 0.5 in all four embedders | inversion runs |
| **G2** | Dates are fixable by design | Relative arm: period-slot errors ≤ 0.5% of questions, in each of r1–r3 | flash-lite relative |
| **G3** | Negation is asymmetric | Relative arm: excluded-value error rate minus included-value rate has a 95% CI lower bound > 0, in ≥ 2 of r1–r3 (`accuracy.json` → `negation`) | flash-lite relative |
| **G4** | The template-cache risk outlasts the date fix | F_slots (non-held-out, calibrated threshold) > 1% in all four embedders, in ≥ 2 of r1–r3 | flash-lite relative |

**Verdict per hypothesis:**
- **Generalises:** holds in all three new domains.
- **Partially:** holds in one or two.
- **Does not generalise:** holds in none.

**Reported without a hypothesis:**
- the absolute arm's period errors
- strong inversion and comparison B
- held-out gold template reuse and wrong-intent top-1 rates by relation
- the similarity AUC
- 3.5-flash negation rates
- the spread across r1–r3, as min and max of every headline number

**Predictions, written down and not part of any rule:**
- G1 holds in all three. The mechanism is the same period wording.
- G2 holds in all three. Date resolution is domain-independent code.
- G3 and G4: no confident prediction. The finance negation rate moved with an
  unrelated prompt change, so it may not transfer.

### Human questions (step 4a), revised

- **Supersedes** `data_v2/human_spec_sheet.csv` (finance-only, never sent).
- `data_md/human_spec_sheet.csv` has 160 rows: 40 per domain, every intent
  covered, 80 same-meaning and 80 neighbouring-period. Rows are shuffled across
  domains, and a `context` column says which "app" each question is for.
- Send it to three writers. The analysis gets its own pre-registration before
  the filled sheets are opened.

### Addendum A, before any run: secondary embedders (2026-10-28)

The other 11 embedding configurations from section 8 are added to every
domain. They are **secondary**: reported per domain, alongside G1's result.
They do not enter G1–G4, which are still decided on the four open models only.

| Run by | Configurations |
|---|---|
| The agent, locally | Qwen3-Embedding-0.6B; snowflake-arctic-embed-l-v2.0 (`query: `); mxbai-embed-large-v1 |
| The author (`run_embeddings.ps1`) | text-embedding-004, without and with `SEMANTIC_SIMILARITY`; gemini-embedding-001; text-embedding-3-small and -large; voyage-3-large, voyage-3.5, voyage-4 |

All 15 use the same settings as section 8.

For finance this is the first run on v2's data. The section 8 numbers are v1.

What will be reported for the 15 × 4 grid:
- comparison A and B
- strong inversion
- held-out gold template reuse

### Commands (the author, with credentials)

```
for d in finance retail healthcare it_support; do for t in r1 r2 r3; do
  python extract.py --data data_md/$d --out results_md/$d/extraction --extractor gemini:gemini-3.1-flash-lite --tag $t --project <project> --workers 2
  python extract.py --data data_md/$d --out results_md/$d/extraction --extractor gemini-rel:gemini-3.1-flash-lite --tag $t --project <project> --workers 2
done; python extract.py --data data_md/$d --out results_md/$d/extraction --extractor gemini-rel:gemini-3.5-flash --tag r1 --project <project> --workers 2; done
```

---

## 15. Pre-registration: a guarded hybrid cache, the proposed solution (frozen 2026-10-28)

### The design

The study's measurements point to one principle: **embeddings judge topic well
and operators badly.**
- They tell Amazon from Target, and visits from no-shows.
- They do not tell sum from count, "X" from "everything except X", or money in
  from money out (sections 12–13).

So the guarded cache divides the work:

```
question → extract values (period as a LABEL, dates resolved in code)
         + operator signature (operation, excludes, flow)  ← same extraction call
         → similarity on the masked question: SHORTLIST only (≥ 0.50)
         → reuse the best shortlisted template only if ALL guards pass:
              slots      same extracted slot set
              signature  same (operation, excludes, flow)
              negation   a negation cue in both questions or in neither; and a
                         question with a cue has a named value extracted
         → otherwise generate fresh. A miss costs one generation; a wrong
           reuse costs trust.
```

**What each guard means:**
- **Operations:** sum, count, average, maximum, rate, list, rank, difference.
- **Flow:** inbound, outbound, net, none.
- **Negation cue:** a generic English pattern in `guards.py` ("except",
  "excluding", "not counting", "other than", "apart from", "outside", "all /
  every… but").
- **The 0.50 shortlist floor** is the lower bound of the "guide" band in a
  published production NL-to-SQL cache (arXiv 2601.11687).
- **No part is tuned.** Every rule is fixed here.

**Code:**
- `guards.py` holds the guards.
- `extract.py --extractor gemini-relsig:<model>` produces the signature. Its
  prompt is the relative prompt plus one appended block, verified.
- `evaluate.py` adds the designs:
  - `split_template_negguard`: slots plus negation, at the calibrated threshold.
  - `split_template_guarded`: all guards, shortlist 0.50.
  - `split_template_guarded_goldsig`: the same with the author's reference
    signatures, an upper bound only.

### Development on finance (disclosed; finance is seen data)

The negation guard was motivated by section 13's finance errors. Checked on
finance after it was written, with flash-lite relative, bge, and template-slot
scoring:

| Design | Non-held-out: false reuses / correct reuse | Held-out |
|---|---|---|
| template, slots only | 17 / 0.632 | 6 / 0.224 |
| + negation guard | **0 / 0.632** | **0 / 0.224** |
| + reference signatures (upper bound) | 0 / 0.968 | 0 / 0.966 |

The cue pattern fires on all 444 generated "except" questions and on no other
question, in all four domains. That is expected: the same author wrote the
templates. **The decisive test of the cue list is the human-written
questions.**

No signature run (`gemini-relsig`) exists in any domain. The only extraction
folders at freezing time are finance's, from section 14 runs in progress. None
exist yet for retail, healthcare or IT support.

### Runs

Run by the author with `run_guard_extractions.ps1`:
- `gemini-relsig:gemini-3.1-flash-lite`, r1–r3, in all four domains: 12 runs,
  about $8.
- Evaluated by the agent on the four open embedders, non-held-out and held-out.

### Hypotheses

Each hypothesis is judged per domain, with all four embedders, in ≥ 2 of
r1–r3.

| Id | Hypothesis | Holds when | Test domains |
|---|---|---|---|
| **H-N** | The negation guard removes negation-driven wrong reuse at little cost | `split_template_negguard` F_slots ≤ 1% at the calibrated threshold **and** correct reuse ≥ the unguarded `split_template_extracted_slots` minus 0.02, both held-out and non-held-out | Retail, healthcare, IT support (finance is the development set). Uses section 14's flash-lite relative runs; no new run. |
| **H-S** | **The guarded cache is a working solution** | `split_template_guarded` on held-out wording: F_slots ≤ 1% **and** correct reuse ≥ exact-key `split_full_extracted` correct reuse + 0.10 | All four. No signature run exists anywhere yet. |

**Verdicts:**
- **Generalises:** holds in every test domain.
- **Partially:** holds in some.
- **Does not generalise:** holds in none.

**Reported without a hypothesis:**
- signature agreement with the reference signatures, per field
- the reference-signature upper bound
- non-held-out results for `split_template_guarded`
- causes of every remaining wrong reuse
- a break-even reuse rate, from the logged token counts: the extraction call
  every lookup pays, against the generation a hit saves

**Predictions, written down but not part of the rules:**
- H-N holds in every test domain: development showed zero cost.
- H-S: no confident prediction. It depends on whether the extractor gives a
  question and its rewording the *same* signature, which has never been
  measured.

### Human questions

When the filled sheets arrive, the same guarded designs are among the designs
tested on them. That analysis gets its own pre-registration, written before
the sheets are opened.

---

## 16. Pre-registration: a second extractor vendor and the shortlist floor (frozen 2026-10-29)

### Why

- **Every extraction result comes from one vendor.** All of them are Google
  Gemini models, and extraction errors already depend on the model: on
  finance, flash-lite drops an excluded value in 16–36% of questions and
  3.5-flash in 1% (section 13). H-S claims the guarded cache works whatever
  the extractor. One vendor cannot show that; two is the minimum.
- **The guarded designs' 0.50 floor is one number** applied to embedders that
  spread their scores differently.

### The extractor

- `openai-relsig:gpt-6-luna`, through OpenAI's Responses API.
- **Selection rule.** The lowest-priced of the four models that OpenAI's models
  page (developers.openai.com/api/docs/models) lists as current flagship
  models on 2026-10-29. That page describes it as "Our most efficient model
  for focused, high-volume tasks"; the pricing page on the same date gives
  $0.10 / $0.50 per 1M input / output tokens. It plays flash-lite's role:
  the low-cost model a cache would call on every lookup. Older generations
  still on the pricing page (for example gpt-5-nano) are not current models
  and were not considered.
- **The same prompt and schema as `gemini-relsig`.**
  - The instructions are byte-identical to the Gemini signature prompt.
  - The schema is translated to OpenAI's strict dialect and nothing else is
    changed: `additionalProperties: false` on every object, and a nullable
    object written as `anyOf [object, null]`.
  - Both were checked mechanically for all four domains and all three arms.
    The Gemini prompts and schemas are byte-identical to the previous commit.
- **Settings: each vendor's default for a structured-output call.**
  - OpenAI: no temperature and no reasoning effort are sent, so the model's
    default applies (medium, per its model page). `max_output_tokens` is
    16384, and `store` is false.
  - Gemini, unchanged: temperature 0 (the application's setting) and default
    thinking. Flash-lite logged 0 thinking tokens on finance.
  - So the settings are **not identical**. The paper says so.
- **Runs.** r1–r3 in all four domains, 12 runs, by the author with
  `run_openai_extractions.ps1`. A 20-question smoke test on finance (seen
  data) comes first and projects the cost from its own token counts. From
  Gemini's token counts, the estimate is about $3–15, depending on how many
  reasoning tokens the model uses.
- **Evaluation.** By the agent, on the four open embedders, held-out and
  non-held-out, exactly as in section 15.

### Hypotheses

The rules are section 15's, unchanged, applied to the new extractor.

| Id | Hypothesis | Holds when | Test domains |
|---|---|---|---|
| **H-N-O** | The negation guard works with the second vendor | H-N's rule, on `openai-relsig` parameters | Retail, healthcare, IT support |
| **H-S-O** | The guarded cache works with the second vendor | H-S's rule, on `openai-relsig` | All four |

**What may be claimed.** The guarded cache may be called
**extractor-independent** in a domain only when H-S holds there for **both**
vendors. Across domains, the verdict words are section 15's (generalises,
partially, does not generalise).

**Reported without a hypothesis:**
- extraction accuracy of both vendors' signature runs: slot F1, frame
  accuracy, the negation block, and a paired `--compare` on the same queries
- signature agreement with the reference signatures, per field, and between
  the two vendors
- format failures (unparseable output, spans not found in the question)
  counted apart from wrong answers
- tokens and cost per call, and the break-even reuse rate, per vendor

**Predictions, written down and not part of the rules:**
- H-N-O holds. The guard is a text rule; it only needs a named value
  extracted for a question with a cue.
- H-S-O: no confident prediction, as for H-S.

### Shortlist floor sweep

- Every report with a guarded design adds `shortlist_sweep`. For
  `split_template_guarded` and `split_template_guarded_goldsig`, it gives
  correct reuse, false reuses and false share at floors of none, 0.30, 0.40,
  0.50, 0.60 and 0.70. These are point estimates, with no intervals.
- "None" means no floor at all: similarity only ranks the candidates that
  pass the guards. That result cannot depend on how an embedder spreads its
  scores.
- **H-S is still judged at 0.50**, as registered.
- **Rule.** The guarded cache may be called **robust to the floor** in a
  domain only if its false share is ≤ 1% at every floor, including none, for
  every embedder, in ≥ 2 of r1–r3. Otherwise the paper names the floors where
  it fails.
- **Development, disclosed.** The sweep was run once on finance v2 (seen
  data): reference signatures, flash-lite relative, bge, held-out. Correct
  reuse was 0.966 with 0 false reuses at every floor, matching section 15.
  No signature extraction exists in any domain, so the sweep has never run
  on a real extractor's signatures.

### Disclosures for the paper (no new runs)

1. **Comparison A was defined after seeing the data** on finance v1 (section
   8). It was then pre-registered and confirmed on v2 (section 12), and is
   pre-registered for the new domains (section 14, G1). The paper states
   that order.
2. **The embedding models are a convenience sample**, chosen for coverage of
   vendors, sizes and years (2021–2026), including the production model and
   the newest models available. No formal rule chose them. Claims are stated
   as "N models from K publishers, tested in October 2026", never as "all
   models".
3. **The negation cue list is English only.**

### Considered and not added

| Item | Why not |
|---|---|
| More embedding vendors (Cohere, AWS) | Already 15 configurations of 14 models from nine publishers: three commercial APIs (Google, OpenAI, Voyage) and six open-model publishers (sentence-transformers, BAAI, intfloat, Mixedbread, Snowflake, Qwen). Comparison A is 0.82–0.98 across all of them; another row would not change a claim. |
| A formal (MTEB-based) embedder selection rule | Disclosure 2 states the selection honestly instead. |
| Executing SQL on a database | The gold templates define the correct SQL exactly. A different template is wrong SQL by definition. |
| A second labeller for the reference signatures | They feed only an upper bound and an agreement figure. The guarded design never sees them. |
| Running GPTCache or a similar product | Their default design is the raw-similarity design already tested. Cite their documentation, checked before quoting. |
| More extractor vendors (Anthropic, open-weight) | Two vendors is the minimum to test the extractor-independence claim. More would add rows, not a new claim. |

### Seen at freezing time

- Reports for the seven local embedders exist for all four domains (section
  14). None was opened; only the folder names were listed.
- Section 14's Gemini extractions are in progress. Finance and retail are
  complete; healthcare is partial. The agent opened none of their accuracy
  files or reports. It read token counts from finance's relative runs
  (finance is seen data), for the cost estimate. `extract.py` prints each
  run's accuracy summary to the author's terminal; none has been shared with
  the agent.
- No OpenAI extraction call has been made. The code was exercised with an
  offline stand-in client only.

### Commands

```
$env:OPENAI_API_KEY = "<key>"
.\run_openai_extractions.ps1 -SmokeOnly     # 20 finance questions, prints the projected cost
.\run_openai_extractions.ps1                # 12 runs; resumes if interrupted
python evaluate.py --data data_md/<d> --out results_md/<d> --embedder <e> --extracted results_md/<d>/extraction/openai-relsig_gpt-6-luna_<t>/extracted.jsonl [--holdout]
```

The SHA-256 of this section, from its heading to the end of the commands
block, was recorded in the working session before any run it covers:
`8d2c8f510b3ffbcccaedb2b754079a2b0477f96dae222f86c38ff356f57d4d17`.

---

## 17. Related work, and a citation correction (2026-10-29)

**Related work.** The literature check and the study's positioning are in
`RELATED_WORK.md`. Two findings change how the paper is framed:
- **The guarded cache of section 15 is not a new design.** A production BI
  system already gates cache hits on similarity plus entity, intent, polarity
  and freshness checks (Rathore et al. 2026, arXiv:2606.28370). An OLAP cache
  already reuses only on exact LLM-extracted intent signatures (Bindschaedler
  2026, arXiv:2602.19811). Section 15's hypotheses still stand as tests of
  that kind of design. The paper presents it as tested, not proposed.
- **The near-miss problem is asserted or argued in those works, not
  measured.** Comparison A is the measurement.

**Correction.** Sections 9 and 15 call arXiv:2601.11687 "a production
NL-to-SQL cache". It is a production cache for analytics questions that
**generates pandas code, not SQL**. Every figure taken from it was checked
against its full text on 2026-10-29:
- the 0.995 direct-return threshold;
- the 0.50 lower bound of its "guide" band;
- 98.7% accuracy on cached returns.

No rule or number changes. The frozen sections are left as written, so their
recorded hashes still hold, and this note corrects them.

---

## 18. Pre-registration: the human-written questions, and a full-signature guard (frozen 2026-10-30)

### Why

Every result so far was measured on wording the study generated itself. The
held-out split keeps a query's template away from the cache, which is the
nearest a generated dataset gets to new phrasing, but the templates were all
written by one author. The obvious objection to every claim in this README is
that real people do not talk like templates. This section answers that
objection, and it is decided before anyone reads what the writers wrote.

It also tests a corrected design. Sections 15 and 16 found that the guarded
cache leaks outside finance, with both extractor vendors (section 19 has the
numbers). The cause is the same everywhere: the signature records the
operation but leaves the measure (visits or referrals) and the grouping
(teams or services) to similarity, and similarity confuses them on unseen
wording. The fix is to stop leaving them to similarity. The writers'
questions are the only data neither the author nor the agent has seen, so
they are the only place left where that fix can be tested fairly.

### The writers

Three volunteers, none of them the author: an analytics director, a software
engineer and an architect. Each filled in their own copy of the same 160-row
sheet (`data_md/human_spec_sheet.csv`), following
`data_md/human_writer_instructions.md`, which asks them to work alone and not
to use an AI assistant. The sheets came back on 2026-10-29. Their SHA-256
hashes were recorded in `STATUS.md` before this section was written, and none
of them has been opened.

### The data

`human.py` turns the three sheets into one dataset per domain under
`data_human/`:
- the domain's cached questions from `data_md`, unchanged;
- each writer's questions as queries. A domain has 40 specs, 20 asking the
  same thing as a cached question and 20 asking it over a neighbouring
  period, so with three writers it has up to 120 queries.

A writer's question takes its gold parameters from its spec: the cached
question's parameters, with the period replaced where the spec changes it.
It is grouped with the cached question it was written from, so the bootstrap
resamples a spec's three versions together. Writers are labelled A, B and C;
their initials are not copied.

### The full-signature guard

The design is section 15's, with a different signature:

```
signature = (operation, measure, group_by, excludes)
```

- **measure** and **group_by** come from a closed list per domain, written
  from the domain's schema the way a semantic layer would define it
  (`guards.py`, `FULL_MEASURES` and `FULL_GROUPINGS`). Healthcare's measures,
  for example, are visits, wait time, charges, referrals received, referrals
  sent and no-shows.
- **flow is dropped.** The measure carries direction (refunds or spending,
  referrals received or sent), and section 15's "inbound" had two readings
  outside finance.
- **The operation definitions are clearer.** Section 15 left "units sold"
  between a sum and a count; it is now listed as a count. The pilots below
  tightened five more definitions.
- **Every value is shown with all its known wordings,** as a semantic layer's
  synonym list would be. Section 15's prompt showed only the first, so
  "critical" was never tied to p1.
- Everything else is unchanged: the same slot guard, negation guard and 0.50
  shortlist floor, with section 16's floor sweep reported.

The new arms are `gemini-relfull:gemini-3.1-flash-lite` and
`openai-relfull:gpt-6-luna`. Two things were checked: the existing arms'
prompts and schemas are byte-identical to their committed versions in all
four domains, and a report from section 15's runs reproduces exactly under
the changed `evaluate.py`.

**What the design can and cannot get wrong.** With the reference signatures,
the slot set plus the full signature tells every intent apart in all four
domains (14, 14, 16 and 14 distinct keys, checked mechanically). On
healthcare's held-out wording it then gives no false reuse and 100% correct
reuse, against 0.6% for an exact-key cache. Similarity is left only to break
ties between templates of the same intent, so the design can fail in one way:
the extractor reading a signature or a value wrong. That is what this test
measures.

### Development before freezing (disclosed)

The full-signature prompt was piloted on the synthetic data, which has
already been seen (`run_fullsig_pilot.ps1`). The pilots check that each
definition has one reading. They are development, not results, and nothing
in them counts towards a hypothesis below.

There were two pilots, each one run per vendor in all four domains. Every
question was answered exactly once, with no failed calls.

**Pilot 1** (commit `0c4edcf`). How often the full signature matched the
reference:

| Domain | gemini-3.1-flash-lite | gpt-6-luna |
|---|---|---|
| finance | 99.2% | 99.8% |
| retail | 89.1% | 93.0% |
| healthcare | 93.8% | 98.3% |
| IT support | 92.7% | 99.7% |

Most misses followed the wording, often the same way for both vendors, which
points to the definition rather than the model:
- "net sales", "net cash flow" and "after refunds" were read as a sum, not a
  difference;
- "Total visits" and "Total missed appointments" were read as a sum, not a
  count;
- "How often did patients miss appointments?" was read as a count, not a
  rate. That is total no-shows' signature;
- "Any orders above $X?" was read as a count, not a list;
- in threshold questions ("visits with waits over X"), the measure was read
  as the thing listed rather than the quantity compared.

On held-out wording the full-signature cache made no wrong reuse in any
domain, with either vendor or any embedder. On in-distribution wording
Gemini made 5 in healthcare (in each of the four embedders): "Total missed
appointments" was answered from the cached "How often did patients miss
appointments?". It took two misreadings at once: the cached "how often"
question was read as a count, and the cached "Total missed appointments" as
a sum, so the right entry no longer matched and the wrong one did.

**The changes** (commit `cd15afe`). One clarifying phrase each, in the
full-signature block only; no other arm's prompt changed:
- sum is money only: "A total of anything that is not money is a count";
- rate includes "how often something happens";
- list includes "whether any exist";
- difference includes "any net figure";
- for list and maximum, the measure is "the quantity compared with the
  threshold or maximised".

**Pilot 2** (tag `pilot2`) ran the changed prompt:

| Domain | gemini-3.1-flash-lite | gpt-6-luna |
|---|---|---|
| finance | 99.2% → 99.8% | 99.8% → 98.6% |
| retail | 89.1% → 90.7% | 93.0% → 96.5% |
| healthcare | 93.8% → 98.4% | 98.3% → 100% |
| IT support | 92.7% → 99.2% | 99.7% → 99.8% |

The full-signature cache on pilot 2, held-out wording, at the 0.50 floor
(ranges over the four open embedders):

| Domain | Wrong reuses (Gemini / OpenAI) | Correct reuse (Gemini / OpenAI) | Reference signatures | Exact-key cache |
|---|---|---|---|---|
| finance | 0 / 0 | 1.00 / 0.97 | 1.00 | 0.00–0.04 |
| retail | 0 / 0 | 0.90–0.91 / 0.91–0.92 | 0.99–1.00 | 0.00–0.03 |
| healthcare | 0 / 0 | 0.99 / 1.00 | 1.00 | 0.00–0.01 |
| IT support | 0 / 0 | 0.98–1.00 / 0.98–1.00 | 0.98–1.00 | 0.00–0.01 |

On in-distribution wording one wrong reuse remained. Gemini read one of the
49 "How often did patients miss appointments?" questions as a count, and
each embedder answered it from a cached total-no-shows question (1 of about
1,250 reuses per embedder). This is the one way the design can still fail:
an extractor misreading that lands exactly on another intent's signature.

Extraction itself stayed as good as or better than before in all eight runs:
no period error, slot F1 1.000, and 0 or 1 excluded value dropped per
domain. IT support's priorities are read correctly by both vendors now that
every wording is shown, which fixes the cause of section 19's mistake 4.

**One trade-off, kept on purpose.** The dataset uses "how often" both ways:
in finance "How often did I buy from X?" is a count, and in healthcare "How
often did patients miss appointments?" is a rate. No definition reads both
correctly. Reading it as a rate fails safe: finance has no rate question, so
a misread finance question only misses the cache, while a misread healthcare
question took total no-shows' signature and was answered wrongly. The rule
behind this, kept for the future: when a phrase has two readings, choose the
one whose mistake is a miss, not a wrong answer.

**What is left, and why it was not changed.** Gemini still reads "unit
sales" as a sum, and "best-selling products" is read as ranking by units by
both vendors while the reference ranks by revenue (a template ambiguity in
the dataset, which is frozen). No other intent has those signatures, so they
cost reuse, not correctness. Definitions were not changed after pilot 2.
More rounds on data already seen would turn development into fitting.

### Hypotheses

Each hypothesis is decided on all the writers' questions together. All of
them use section 14's four open embedders.

HQ-P is also computed with the other 11 configurations of section 14,
addendum A (three open models, run by the agent; text-embedding-004 with and
without `SEMANTIC_SIMILARITY`, gemini-embedding-001, text-embedding-3-small
and -large, voyage-3-large, voyage-3.5 and voyage-4, run by the author with
`run_human_embeddings.ps1`). They are **secondary**: reported beside HQ-P and
not part of its rule, as in section 14. The cache hypotheses are not run on
them.

| Id | Hypothesis | Holds when |
|---|---|---|
| **HQ-P** | Raw similarity cannot reliably tell a person's rewording from their period change | The AUC for "a same-meaning question is closer to its cached question than a period-changed question is to its own" has a 95% CI upper bound below 0.80, in each of the four embedders, all domains pooled. 0.80 is where the conventional "excellent" band begins (Hosmer and Lemeshow). |
| **HQ-D** | Period labels still remove date errors on people's wording | At most 0.5% of the writers' questions have a period error, in each of r1–r3, for both vendors' `relfull` runs. This is G2's rule. |
| **HQ-C** | The negation cue list covers how people phrase an exclusion | It catches at least 95% of the questions written for an "except" spec, and fires on at most 1% of the rest. |
| **HQ-S** | Section 15's guarded cache works on people's wording | H-S's rule on the `relsig` runs: false share ≤ 1% and correct reuse ≥ the exact-key cache + 0.10, in all four embedders, in ≥ 2 of r1–r3. Judged per domain and per vendor. |
| **HQ-F** | **The full-signature guard works on people's wording** | The same rule, for `split_template_fullsig` on the `relfull` runs. Judged per domain and per vendor. It may be called extractor-independent in a domain only where it holds for both vendors. |

HQ-F is the primary hypothesis. The verdict words are section 15's:
generalises, partially, does not generalise.

**Predictions, written down and not part of any rule:**
- HQ-P holds. People reword more freely than templates do, which lowers the
  similarity of genuine rewordings, while a period change still leaves most
  of a question's words in place.
- HQ-D holds. Dates are resolved in code.
- HQ-C: no confident prediction. The cue list has no "not including",
  "without" or "leaving out".
- HQ-S does not hold in retail, healthcare or IT support, for the reasons
  section 19 gives.
- HQ-F: no confident prediction. The pilots show the design holds when the
  extractor reads the question right, but they were run on the study's own
  templates. It depends on how often each extractor reads people's wording
  into the right measure and grouping, and on whether a misreading lands on
  another intent's signature, as "how often" did.

**Reported without a hypothesis:**
- results per writer;
- per-field agreement of each vendor's full signature with the reference;
- the reference-signature upper bound, and the floor sweep;
- every wrong reuse by `split_template_fullsig`, with its cause;
- every period error, and every exclusion question the cue list missed, with
  its text.

### Which rows count

- **Every non-empty row is analysed.** No row is dropped for its wording.
- A row whose spec columns differ from the blank sheet is scored against the
  blank spec, and listed.
- **The naturalness screen** (`human.py`, written before any sheet was
  opened):
  - a row is flagged as copied if it repeats five or more consecutive words
    of its spec's goal. Thirty-two of the 160 goals are shorter than five
    words, so those rows cannot be flagged;
  - a row is flagged as a duplicate if another writer wrote the same words
    for the same spec;
  - per writer: the median length in words and its interquartile range, the
    share of rows without a question mark, and the share starting in lower
    case.
- **A meaning check.** Before any extraction result is opened, the agent
  reads every question against its spec and marks whether it keeps the
  meaning (`data_human/meaning_check.csv`). The file is committed before the
  analysis runs.
- The hypotheses are decided on all rows. They are then re-run without the
  flagged rows, and again without the rows marked as changing the meaning. If
  a verdict changes, the paper reports both.

### Order of work

1. This section is frozen and committed.
2. The agent runs `human.py` on the three sheets, then writes and commits the
   meaning check.
3. The author runs `run_human_extractions.ps1` for each vendor, and
   `run_human_embeddings.ps1`.
4. The agent runs `human_eval.py` and reports.

### Commands

```
python human.py --sheet A=<sheet 1> --sheet B=<sheet 2> --sheet C=<sheet 3>
.\run_human_extractions.ps1 -Vendor gemini
.\run_human_extractions.ps1 -Vendor openai
.\run_human_embeddings.ps1
python human_eval.py --embedder <e> [--prefix "query: "] [--exclude copied|meaning]
python human_eval.py --embedder <e> [--prefix "query: "] --domain <d> --extracted results_human/<d>/extraction/<arm>_<tag>/extracted.jsonl [--exclude copied|meaning]
```

The SHA-256 of this section, from its heading to the end of the commands
block, was recorded in the working session before any writer's sheet was
opened:
`af42f97edea25fd351131da2238da81df8ac59b9f79f2998145cbce98b9e1327`.

---

## 19. Results of sections 14–16, and mistakes found after the runs (2026-10-29)

### The runs

All runs registered in sections 14–16 completed, and every one was checked
for completeness: each question answered exactly once, and no empty or failed
responses.
- **Extraction:** 28 Gemini runs (section 14), 12 Gemini signature runs
  (section 15) and 12 OpenAI signature runs (section 16). The OpenAI runs
  logged about $2.95 of tokens, close to the $2.84 the smoke test projected.
- **Evaluation:** 288 reports from the four open embedders on the extraction
  runs, plus 120 inversion reports from all 15 embedding configurations in
  four domains.
- Two runs hung after the PC went into standby: their connections were
  dropped and the clients had no timeout. Both were restarted and resumed
  from their saved responses, so nothing was lost or repeated. The extractors
  now time out and retry (section 18). Results are unaffected.

Repeat runs barely differ. Most counts are identical across r1–r3, and the
largest difference in any extraction count is two questions.

### Verdicts, as registered

| Id | Verdict | Notes |
|---|---|---|
| G1 | **Generalises** (3/3) | As predicted |
| G2 | **Generalises** (3/3) | As predicted |
| G3 | **Generalises** (3/3) | Small in healthcare |
| G4 | **Partially** (2/3: retail, IT support) | IT support's result is an artefact; see mistake 4 |
| H-N | **Generalises** (3/3) | As predicted |
| H-S | **Partially** (1/4: finance only) | Finance is the development domain |
| H-N-O | **Generalises** (3/3) | As predicted |
| H-S-O | **Partially** (1/4: finance only) | |
| Extractor-independent | Finance only | |
| Robust to the floor | Finance only, both vendors | |

### What the numbers say

**The period problem is real in every domain (G1).** Across all 15
embedding configurations and all four domains, comparison A runs from 0.78 to
1.00, and its lowest 95% lower bound is 0.70 (voyage-3-large, finance). The
range quoted earlier, 0.82–0.98, came from finance v1. **The figure to cite
is now 0.78–1.00, in 15 configurations and 4 domains.**

![Figure 2: Comparison A — period swap outscores every rewording, 15 models × 4 domains](figures/fig2_comparison_a_heatmap.svg)

**Period labels remove date errors (G2).** The relative arm made no period
error in any of 15,411 extractions. The absolute arm got 2.2–3.0% of
questions wrong, the same in every repeat. The count was checked twice: from
`accuracy.json`, and directly against the gold parameters.

**The negation drop is real, but its size varies a lot (G3).**

| Domain | Excluded value dropped | Included value wrong | Difference [95% CI] |
|---|---|---|---|
| finance | 39/111 | 0/111 | 0.35 [0.21, 0.49] |
| retail | 39–40/105 | 0/104 | 0.37–0.38 |
| healthcare | 5/112 | 0/114 | 0.045 [0.009, 0.080] |
| IT support | 45–46/116 | 3/122 | 0.36–0.37 [0.14, 0.57] |

gemini-3.5-flash dropped no excluded value in finance, retail or healthcare.

**The template cache's remaining risk is negation (G4).** Every false reuse
behind G4 was traced to its cause, in r1 for finance and retail and in all
three repeats for IT support:
- finance (0.8–3.6%) and retail (3.9–4.7%): all of them are "everything
  except X" questions whose X was dropped, which is G3's failure;
- IT support (3.4–5.0%): all of them are priority values read wrong, which is
  mistake 4 below. Without it, IT support has no false reuse;
- healthcare: none.

The negation guard removes exactly these errors, with no loss of correct
reuse, in every domain and with both vendors (H-N, H-N-O).

**The guarded cache reuses far more, but not safely (H-S, H-S-O).** On
held-out wording, across r1–r3 and the four embedders:

| Domain | Vendor | Wrong reuses | Correct reuse | Exact-key cache, correct reuse |
|---|---|---|---|---|
| finance | Gemini / OpenAI | 0% / 0.4% | 100% / 98–99% | 0–4% |
| retail | Gemini / OpenAI | 0–5.7% / 2.1–2.6% | 94–100% / 85–88% | 0–3% |
| healthcare | Gemini / OpenAI | 0.4–7.6% / 0–8.8% | 90–98% / 91–100% | 0–1% |
| IT support | Gemini / OpenAI | 0–11.8% / 0–13.4% | 88–98% / 77–87% | 0–1% |

The false share is the same at every floor from none to 0.70, so the leak
does not come from the similarity threshold. It comes from what the guards
do not check.

**Why it leaks.** Every wrong reuse on held-out wording reuses a template of
the wrong intent with the right values. With the reference signatures in
place of the extractor's, the leak falls in two domains and stays in one:

| Domain | Confused | Leak with the extractor's signatures | With reference signatures | Cause |
|---|---|---|---|---|
| retail | units sold → revenue | 0–5.7% | 0% | The model read "units sold" as a sum 52 times and a count 59 times (mistake 3) |
| healthcare | clinic visits → referrals received; visits ↔ no-shows | 0.4–7.6% | 0–1.5% | The model called visits "inbound" 83 times out of 114 (mistake 2). The rest is mistake 1. |
| IT support | top teams ↔ top services | 0–11.8% | 0–11.8% | The same signature by design (mistake 1) |

**An observation, not a hypothesis.** Asking for the operator signature in
the same call nearly removed the negation drop:

| Domain | Excluded value dropped, relative prompt | With the signature block | gpt-6-luna, signature block |
|---|---|---|---|
| finance | 39/111 | 0/111 | 0–1/111 |
| retail | 39–40/105 | 0/105 | 0/105 |
| healthcare | 5/112 | 0/112 | 0–1/112 |
| IT support | 45–46/116 | 4/116 | 10/116 |

The signature asks whether the question excludes something, which seems to
make the model look for the excluded value. Section 13 found that an
unrelated prompt change doubled the drop rate; this is the same sensitivity
working in the other direction. It was not predicted and is reported as
observed.

### Mistakes found after the runs

The frozen sections are left as written. Each mistake is listed with what it
affects.

1. **The signature left the measure and the grouping to similarity.**
   Section 15 assumed that embeddings judge topic well and operators badly.
   That came from finance, and it does not hold on held-out wording
   elsewhere: visits and no-shows, and teams and services, have the same
   signature, and similarity confuses them. This was a design error by the
   agent, and it accounts for all of IT support's guarded-cache leak.
   *Affects:* H-S, H-S-O. *Corrected in:* section 18.
2. **"flow" had two readings outside finance.** The prompt defines inbound as
   "what comes in to the user or organisation", and a patient visit fits
   that as well as an incoming referral does. *Affects:* H-S and H-S-O in
   healthcare. *Corrected in:* section 18, by dropping flow.
3. **"Units sold" was neither clearly a sum nor clearly a count.** *Affects:*
   H-S in retail (e5 only). *Corrected in:* section 18.
4. **The IT support prompt never said that "critical" means p1.** It lists
   each priority by its id and its first wording ("p1 (P1)"), while the gold
   labels follow the common convention critical = P1, high = P2, medium = P3,
   low = P4. flash-lite guesses the mapping and is sometimes off by one;
   gpt-6-luna and gemini-3.5-flash leave the priority empty.
   *Affects:* G4 in IT support (its whole leak), and the IT support extraction
   and negation figures of gpt-6-luna and gemini-3.5-flash. It does not make
   the guarded cache unsafe, because an empty value fails the slot guard.
   *Corrected in:* section 18, which shows every value with all its wordings.
5. **Sections 9 and 15 called arXiv:2601.11687 an NL-to-SQL cache.** It
   generates pandas code. Corrected in section 17; no number changes.
6. **The committed blank human sheet had LF line endings,** so it did not
   match `manifest.json`. The rows were identical, so the writers' sheets are
   unaffected. The generator's output was restored.

Mistakes 1–4 are in the automated analysis: the design, prompts and domain
definitions were not piloted outside finance before they were frozen.
Section 18 adds that pilot.

## 20. Deviation from section 18: a month or quarter with no year (2026-10-30)

Written after the human-question extractions and before any exploratory run.
At the time of writing, HQ-C and HQ-D had been computed; the cache
hypotheses were still running and had not been seen.

### What went wrong

Writers often named a month or quarter without its year ("back in Q3", "in
September"). The `relfull` and `relsig` schemas allow a null year, and the
prompt says both "put the year in year" and "use null for the fields a kind
does not need". gpt-6-luna returns null when the question gives no year;
flash-lite fills in the year itself.

`resolve_relative` in `extract.py` then calls `int(None)`. The error is
caught, the period is dropped and the reason is kept in `note`. This
happened on 56–62 of the 480 writers' questions in each OpenAI run, and on
none in Gemini's. A row without a period has no period slot, so the cache
never reuses it: the defect costs reuse, not correctness.

This is mistake 7: the resolver was never given a question without a year,
because every synthetic question states one.

### The registered results stand

HQ-D is decided on the frozen code and does not hold for either vendor
(section 21). The fix below is exploratory and is reported beside the
registered results, never in place of them.

### The fix, and how it was chosen

A month or quarter with no year is the latest one that has begun by the
reference date. On 2026-10-27, "Q3" is Q3 2026 and "December" is December
2025. This is the reading a person would give, and the one flash-lite
already makes. It was the only rule considered.

Disclosed: before this note was written, the rule was applied to the saved
OpenAI output and compared with the gold periods. It resolves every one of
the null-year rows correctly. The rule was therefore checked on the data it
is used on, which is why the result is exploratory.

### What is run

1. `resolve_relative` gets the rule. No prompt or schema changes.
2. Every saved `raw.jsonl` from sections 10–16 and the pilots is resolved
   again with the new code. The `extracted.jsonl` files must come out
   byte-identical; if any differs, that is reported.
3. The 48 human runs are resolved again from their saved `raw.jsonl` into
   new folders tagged `<tag>-yearfix` (for example `r1-yearfix`). There are no
   new API calls, and the frozen folders are not overwritten. Gemini's
   should not change.
4. `human_eval.py` runs on those folders exactly as on the registered ones,
   and HQ-D, HQ-S and HQ-F are reported again, labelled exploratory.

### What is not fixed, and why

Two other groups of period errors remain. Both need a prompt or schema
change, which would be tuned on questions already seen:

- **"The past year", "over the last year" and "the past full year",** written
  for a rolling 12-month spec (12 questions). Both vendors read the calendar
  year 2025, as the prompt's own definition of "last year" says to. The
  phrase has both readings, and the meaning check accepted them as the same
  meaning, which was lenient.
- **Explicit dates** ("the week of October 19–25, 2026", "July 28 to October
  27"; 9 questions). Writers copied the dates the spec sheet showed them. The
  relative schema has no kind for an explicit range, so flash-lite picks the
  nearest kind. gpt-6-luna mostly maps the weeks to `last_week` correctly.

Testing a fix for either needs new questions and a new pre-registration.

## 21. Results of section 18: the human-written questions (2026-10-30)

### The runs

- **Questions.** 480 written by three people who are not the author, 120 per
  domain. Half keep their cached question's meaning and half change only
  its period. Each domain's cache is its synthetic cached questions (128,
  128, 145 and 125).
- **Extraction.** flash-lite and gpt-6-luna, `relsig` and `relfull`, r1–r3,
  in all four domains: 48 runs, every question answered, no failed rows.
- **Evaluation.** `human_eval.py` with the four open embedders on every run
  and every exclusion (576 cache reports), and the similarity analysis with
  all 15 configurations (45 reports).
- **Verdicts.** `human_verdicts.py` applies section 18's rules and prints
  every number they rest on (`results_human/VERDICTS.txt`).
  `human_details.py` writes the items section 18 promised without a
  hypothesis (`results_human/DETAILS.md`). It rebuilds the full-signature
  routing and checks it against every report's counts before listing a
  single reuse. `run_human_evals.py` runs the local evaluations in one
  process, so each model loads once.

### Verdicts, as registered

| Id | Verdict | In one line |
|---|---|---|
| HQ-P | **Holds** | Pooled AUC 0.52–0.58; every CI upper bound 0.60–0.66 |
| HQ-D | **Does not hold** | Period errors in 4.2–4.4% (flash-lite) and 13.3–14.2% (gpt-6-luna) of questions |
| HQ-C | **Does not hold** | The cue list catches 27 of 36 exclusion questions (75%) |
| HQ-S | flash-lite **does not generalise** (0/4); gpt-6-luna **partially** (retail) | Not extractor-independent anywhere |
| **HQ-F** | flash-lite **partially** (retail); gpt-6-luna **partially** (finance, retail) | **Extractor-independent in retail** |

Excluding copied questions changes one domain (gpt-6-luna's HQ-F loses
finance). Excluding the 12 meaning-changed questions adds IT support to
gpt-6-luna's HQ-F, and IT support to flash-lite's HQ-S.

### HQ-P: similarity cannot tell a rewording from a period change

| Embedder | AUC [95% CI] | finance | retail | healthcare | IT support |
|---|---|---|---|---|---|
| all-MiniLM-L6-v2 | 0.526 [0.449, 0.608] | 0.57 | 0.47 | 0.57 | 0.49 |
| all-mpnet-base-v2 | 0.522 [0.443, 0.604] | 0.55 | 0.54 | 0.57 | 0.44 |
| bge-base-en-v1.5 | 0.580 [0.507, 0.655] | 0.63 | 0.52 | 0.72 | 0.44 |
| e5-base-v2 | 0.581 [0.506, 0.662] | 0.61 | 0.51 | 0.74 | 0.46 |

The 11 secondary configurations agree: 0.52–0.60, upper bounds 0.60–0.68,
from text-embedding-004 to voyage-4 and Qwen3. An AUC of 0.5 is a coin toss.
When a person rewords a question, it ends up no closer to the cached
question than another person's question for a different period. In IT
support most models score below 0.5: the period change is usually the
closer of the two.

This is the strongest form of the near-miss result so far. It rests on
people's wording, not the study's templates, and holds in every model from
2021 to 2026.

![Figure 3: AUC across 15 embedding models — all cluster near the coin-toss line](figures/fig3_auc_coin_toss.svg)

### HQ-D: three causes, none of them random

| Cause | Questions | Vendor | Effect in the cache |
|---|---|---|---|
| Month or quarter with no year ("in Q3") | 62 | gpt-6-luna | Miss (section 20's defect) |
| "The past year" for a rolling 12 months | 12 | both | **Wrong answer** |
| Explicit dates the period kinds cannot express | 9 | mostly flash-lite | **Wrong answer** |
| "On Monday and Tuesday"; no period at all (N) | 2 | flash-lite; both | Miss |

With section 20's fix, gpt-6-luna has 5–8 period errors (1.0–1.7%): the
second and third groups, and hA_s002, which has no period. HQ-D still does
not hold for either vendor.

The relative-period design removed every date error on synthetic wording
(section 13). People's wording finds the two places where a closed list of
period kinds is not enough: a phrase with two common readings, and a period
stated as dates.

### HQ-C: people exclude in more ways than the cue list knows

The nine misses, all listed in DETAILS.md, use "leave out" and "leaving
out" (4), "besides", "non-P1", "not priority P2" and "weren't P3". One
(hA_s003) had dropped its exclusion. The cue list fired on none of the 444
other questions, so it is precise but incomplete. Section 18 predicted the
"leaving out" gap.

### HQ-S and HQ-F: the guard holds; the period does not

| Design, vendor | Domain | Correct reuse | Exact-key cache | Wrong reuses | of which wrong template | Runs holding |
|---|---|---|---|---|---|---|
| fullsig, flash-lite | finance | 0.93 | 0.17–0.25 | 8 | 0 | 0/3 |
| | retail | 0.97 | 0.08–0.23 | 0–1 | 0–1 | **3/3** |
| | healthcare | 0.88–0.89 | 0.22–0.33 | 7–8 | 1 | 0/3 |
| | IT support | 0.85–0.86 | 0.01–0.10 | 4 | 0 | 0/3 |
| fullsig, gpt-6-luna | finance | 0.81–0.83 | 0.09–0.25 | 1 | 0 | **2/3** |
| | retail | 0.84–0.85 | 0.07–0.22 | 0–2 | 0–1 | **2/3** |
| | healthcare | 0.80–0.81 | 0.10–0.23 | 3–5 | 1 | 0/3 |
| | IT support | 0.81–0.82 | 0.01–0.07 | 0–1 | 0 | 0/3 |
| guarded (section 15), flash-lite | healthcare | 0.83–0.87 | 0.23–0.33 | 11–13 | 5–9 | 0/3 |
| guarded (section 15), gpt-6-luna | healthcare | 0.72–0.78 | 0.10–0.22 | 7–10 | 4–9 | 0/3 |

Ranges are over 3 runs × 4 embedders. Wrong reuses are counts, out of
roughly 100–120 reuses per domain.

**The full-signature guard closes the template problem on people's
wording.** Across both vendors, all domains, runs and embedders, it routed
a question to the wrong cached template only twice, and both questions are
ones the meaning check marked N:
- hA_s003, "How many visited downtown clinic last quarter?", was written for
  "visits *excluding* Downtown". The cache answered the question as written.
- hA_s001, "What is the revnue for this month so far?", was written for net
  sales.

On the 468 questions that keep their spec's meaning, it made no
wrong-template reuse. Section 15's guard, which leaves the measure to
similarity, made 4–9 per run in healthcare alone: mistake 1 of section 19,
confirmed on human wording.

**Every other wrong reuse is a correct template with a wrong value.** All
but one are the period errors above. The exception is hA_s045 ("4 days"
written for 4 hours), also an N question. Similarity cannot catch them: the
question really is the cached question with another period, so the guard
correctly shortlists it. Raising the floor from 0.50 to 0.70 removes at most
two per domain and costs up to 13 points of reuse (floor sweep, DETAILS.md).

**The reference signatures leak about as much.** Giving the guard the
author's own signatures lowers the wrong reuses by at most one per domain,
and in IT support raises them. A better signature cannot fix this; better
period reading might.

Against an exact-key cache, which is safe but rarely reuses anything
(0.01–0.33), the full-signature cache answers 80–97% of people's questions
from the cache.

![Figure 4: Problem → solution → residual risk across four domains](figures/fig4_guard_effect.svg)

### The 1% rule at this sample size

Each domain has about 100–120 reuses, so the 1% rule means "at most one
wrong reuse, and only when at least 100 questions were reused". gpt-6-luna
in IT support makes exactly one wrong reuse in most cells. A cell with 1 of
100 passes (1.00%), and one with 1 of 99 fails (1.01%), depending on how
many other questions that run happened to reuse. Three registered verdicts
turn on this, all gpt-6-luna's: HQ-F in finance holds (1 of 101 passes, 1 of
98 fails), HQ-F in IT support fails, and HQ-S in finance fails (1 of 100
passes, 1 of 95 and 1 of 99 fail).
The rule is applied as registered; a reader should treat a domain with one
wrong reuse as a borderline pass or fail, not as a clean one.

### Exploratory: section 20's year fix

Only gpt-6-luna changes; flash-lite's extractions come out byte-identical.

| gpt-6-luna, `-yearfix` | Registered | With the fix |
|---|---|---|
| Period errors per run | 64–68 / 480 | 5–8 / 480 |
| HQ-F correct reuse | 0.80–0.85 | 0.88–0.98 |
| HQ-F | partially, 2/4 | partially, 3/4 (finance, retail, IT support) |
| HQ-S | partially, 1/4 | partially, 2/4 (finance, retail) |

Healthcare still fails, on its "past year" questions. With the fix,
gpt-6-luna's full-signature cache reuses 88–98% of people's questions in
the other three domains, with 0–2 wrong reuses per domain. This is
exploratory and does not change a verdict.

### Per writer, signature agreement, floor sweep (DETAILS.md)

- **Writers differ.** Writer A's questions are reused least and wrongly
  most (flash-lite: 0.88 correct, 6.3% of reuses wrong). Writer A wrote 9 of
  the 12 meaning-changed questions and half of the "past year" ones; writer
  C wrote the other half, and 36 of the 62 questions with no year. Writer B
  wrote 7 of the 9 explicit-date questions; with gpt-6-luna, B's questions
  had no wrong reuse at all.
- **Signature agreement with the reference** is 0.92–1.00 on each field. It
  is lowest on IT support's measure (0.92), and grouping agrees everywhere.
- **The floor barely matters** between none and 0.50. The signature does
  the work, and similarity only breaks ties.

### Predictions against outcomes

| Prediction | Outcome |
|---|---|
| HQ-P holds | Right |
| HQ-D holds, because dates are resolved in code | **Wrong.** The code resolves what the model labels; people use periods the labels cannot hold. |
| HQ-C: no confident prediction; "leaving out" is missing | The gap was there, and was larger |
| HQ-S fails in retail, healthcare and IT support | Right for flash-lite (it also fails in finance); wrong for gpt-6-luna in retail |
| HQ-F: no confident prediction | Partially, and only retail is extractor-independent. But the template guard itself held on every meaning-preserving question. |

### What the study can now claim

1. **Similarity cannot separate a person's rewording from their period
   change.** AUC about 0.55 in 15 embedding configurations, 2021–2026,
   across four domains. A similarity threshold cannot make a text-to-SQL
   cache safe.
2. **An extracted full signature fixes the template confusion.** On 468
   meaning-preserving human questions, with two extractor vendors, there
   was no wrong-template reuse. Correct reuse was 80–97%, against 1–33% for
   an exact-key cache.
3. **The remaining risk is the value, mainly the period.** "The past year"
   and explicit date ranges produce wrong answers that no similarity
   threshold and no signature can catch. A period schema needs an explicit
   range kind, and a deliberate reading of rolling-year phrases, before
   such a cache is safe. That is the next experiment, on new questions.
4. **Negation cue lists are precise and incomplete** (75% recall on how
   people write exclusions).

### Limits

- Three writers, one spec sheet. The sheet showed exact dates beside each
  period, which invited the explicit-date wording, and a writer working
  from a spec writes differently from a person asking freely.
- The meaning check was done by the author alone, not blind (corrected in
  section 23: labelled with the AI assistant, reviewed by the author). It was lenient
  on "the past year" (section 20), and it was written before any extraction.
- The cache holds the study's synthetic questions, and every query is
  answerable from it. Real traffic has questions with no cached match.
- One reference date and one schema per domain.
- At about 100 reuses per domain, a 1% bar resolves to a single question.

## 22. Reproduction check (2026-10-30)

`verify_claims.py` recomputes the numbers this README cites from the files
on disk, and checks the README still says them. `REPRODUCE.md` is the
runbook for checking, recomputing and replaying the study.

### What it checks

- Every dataset file against its manifest.
- The three recorded pre-registration hashes.
- Every frozen section against the commit that froze it.
- The gitignored `results_md` reports against their hashes.
- Both verdict files against a fresh run of their scripts.
- The results tables of sections 7, 8, 10, 12, 13, 19 and 21, with their
  headline sentences.

With `--deep`, it also resolves every saved model answer again (121 runs)
and compares the output byte for byte.

To test the checker itself, a false number was planted in each of those
sections in turn; all 13 were caught.

It does not check numbers quoted in prose outside those tables, or section
19's per-domain H-S and signature tables, which `md_verdicts.py` prints.

### What building it found

None of these changes a number or a verdict.

1. **Section 8's A/B intervals cannot be reproduced exactly.** They were
   computed by code written in that session and never committed;
   `ab_comparisons` was added later (`7888f1c`), when A and B were
   pre-registered for v2.
   - Recomputed from the cached vectors, all 30 point estimates match.
   - The interval bounds differ by at most 0.014: a different bootstrap draw.
   - The check holds the points exactly and the intervals within 0.015.
2. **Section 11's recorded hash uses a different boundary.** It was taken
   with the newline after the commands block, while 16 and 18 were taken
   without it. The text has not changed since its freeze commit.
3. **Reports stored an absolute path** (mistake 8), including the author's
   user name. Every report made with `--extracted` recorded the path as the
   command line gave it, and the runner scripts gave absolute paths. So 415
   of the 539 hashes in `REPORTS_SHA256.txt` could be reproduced only in the
   same folder on the same machine.
   - `evaluate.py` and `human_eval.py` now record the path relative to this
     folder.
   - The 1,279 affected reports had that one line rewritten to the same
     relative form. A script refused any file where the path appeared
     elsewhere, and confirmed that every other line was byte-identical.
   - The hashes were regenerated. One `results_md` and one `results_human`
     report were then rebuilt from scratch and matched byte for byte.
4. **The open models were not pinned** (mistake 9). `evaluate.py` loaded the
   latest revision, so a fresh download could change the vectors.
   - It now pins the revision every report used. Each local model cache held
     exactly one snapshot, so these are certain.
   - `EMBEDDERS.txt` lists all seven open models, not four.
   - With the pin, the v1 MiniLM vectors recompute bit-identically.
5. **Older reports lack fields that later code adds.** Comparison A/B and
   newer cache designs are examples. Regenerating a v1 report adds them, and
   leaves every value it already held unchanged: 314 of 314 and 391 of 391
   in the two reports tested. `verify_claims.py --same-values` checks this.
6. **The extraction scripts could not write a replay.** They hard-coded
   r1–r3. Each now takes `-Tags`, so a replay writes to its own folders.

Mistakes 8 and 9 are in the automated analysis.

---

## 23. Corrections for version 2 of the paper (2026-11-22)

Version 1 of the paper (`paper/`, committed 2026-11-09) was checked number by
number against this log and the committed files. It had errors that this log
does not: the study's registered results and verdicts in sections 7–22 stand.
Version 2 corrects the paper; [paper/ERRATA.md](paper/ERRATA.md) lists every
correction. This section records what changed in the repository, and the
one exploratory analysis added for version 2.

### Exploratory: the per-entry oracle on held-out wording

Section 8 reported the per-entry oracle on finance v1 only, where most
queries share a cached question's wording. Version 1 of the paper presented
that bound as general. For version 2 the same oracle was read from the
committed four-domain reports (`report.md`, design `raw_oracle`), on the
templated and the held-out splits. No model was run.

- Templated wording: 6–20% of all queries, across the 15 configurations and
  four domains.
- Held-out wording: 11–39% of all queries (18–73% of those that could be
  reused); voyage-3-large 33.6–38.8% across the four domains.
- One global threshold: at most 7.5% anywhere, where 50–61% could be reused.

This was not pre-registered. It narrows the claim: the oracle bound is tight
when a user repeats a cached question with only the period changed, and
looser across differently worded questions. `paper_claims.py` computes these
numbers; `verify_claims.py --paper` checks them.

### The meaning check: who labelled it

Section 21's limits say the meaning check "was done by the author alone".
That is wrong. As section 18 planned, the AI assistant labelled each question
against its specification, and the author reviewed the labels before any
extraction was run (re-confirmed on 2026-11-22). The labels and counts are
unchanged: 468 Y, 12 N. `data_human/MEANING_CHECK.md` and the paper now say
so.

### Data files restored to their recorded bytes

Eight files were committed with LF line endings, while their manifests record
the SHA-256 of the CRLF bytes the generator writes: the six
`review_sheet.csv` files, `data_v2/human_spec_sheet.csv` and
`data_md/human_writer_instructions.md`. Their rows were identical, but
`verify_claims.py` failed seven manifest checks on a fresh clone. Each file
was rewritten with CRLF line endings only if the result matched its recorded
hash; all eight did. No content changed.

### The verifier

- **Frozen sections.** The checks that each frozen section is unchanged named
  the parent repository's commits, so in this repository they reported SKIP.
  They now find each freezing commit by its subject line, and all six pass.
- **The paper.** `--paper` checks every result in `paper/main.tex`. Each is
  written `\cl{key}{text}`; `paper_claims.py` recomputes the key from the
  committed files. A number that looks like a result but is not marked fails
  the check. `figures/make_figures.py` regenerates the figures and the
  paper's generated tables from the data, and the check requires them to
  match.

### Figures

The four figures added on 2026-11-01 were drawn by hand. Two were wrong:
- Figure 1 had the cached question and its period swap the wrong way round.
- Figure 4 combined the two extractor vendors in one panel and illustrated
  the failure with a date example that is not in the data.

All five figures (one new: the oracle bound) are now generated from the
committed reports by `figures/make_figures.py`. Figure 2 is a strip chart,
one dot per configuration; its file keeps its old name so links in this log
still work.

### Files

- `STATUS.md`, the working handoff note, is removed. Section 18 says the
  writers' sheet hashes were recorded there; they are now in
  `data_human/DATASET.md`, as well as `data_human/screen.json`, and the
  original record stays in the history.
- `RELATED_WORK.md` is corrected and shortened to the positioning: the
  descriptions of Krites, Cao and Baral et al. are fixed, as in the paper.
- `data_human/DATASET.md` is new: how the questions were collected, the
  consent wording the writers saw, and the licence.
- Three gold sanity-check reports
  (`results_md/{healthcare,it_support,retail}/extraction/gold/st_BAAI_bge-base-en-v1.5/report.json`)
  were committed with section 14, before the rule that keeps `results_md`
  reports out of git. Later code regenerated them with more cache designs,
  and `REPORTS_SHA256.txt` records the regenerated versions, which were
  never committed; so the integrity check failed on a fresh clone. They are
  no longer tracked, like the other 536 reports, and remain in the history
  with section 14. No hypothesis or paper number uses them.

### Repository history

Before version 2 was published, the history was rewritten once to remove
the author's personal email from commit metadata, and a cloud project
identifier, an absolute local path and another project's name from old
versions of files. Dates, messages, order and every pre-registration text
are unchanged; the frozen-section checks pass on the rewritten history.
Commit hashes changed: `COMMIT_MAP.md` maps the parent repository's hashes,
which this log cites, to the new ones and to the ones used before.

### Still owed

Sections 15 and 16 registered a cost break-even as a reported item; it is
still not reported. The paper lists it under what was not measured.
