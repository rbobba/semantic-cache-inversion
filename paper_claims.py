r"""Every number the paper states, recomputed from the committed files.

The paper (paper/main.tex) writes each result as \cl{key}{text}. This module
computes, from the reports on disk, the text each key must have.
`python verify_claims.py --paper` checks every \cl{...} in the paper against
it. The figure script (figures/make_figures.py) reads its data through the
same functions, so a figure, a table and a sentence cannot disagree.

    python paper_claims.py           # print every key and its value
    python verify_claims.py --paper  # check the paper

Reads only committed files. Never computes an embedding or calls an API.
"""

from __future__ import annotations

import csv
import json
import re
import statistics
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent
DOMAINS = ("finance", "retail", "healthcare", "it_support")
DOMAIN_NAMES = {
    "finance": "Finance",
    "retail": "Retail",
    "healthcare": "Healthcare",
    "it_support": "IT support",
}

# The 15 embedding configurations of 14 models, in the order of the study
# log's section 8 table: (result folder, display name, year, registered).
# "Registered" marks the four open models that decide each hypothesis.
CONFIGS = (
    ("st_sentence-transformers_all-MiniLM-L6-v2", "all-MiniLM-L6-v2", 2021, True),
    ("st_sentence-transformers_all-mpnet-base-v2", "all-mpnet-base-v2", 2021, True),
    ("st_intfloat_e5-base-v2_prefix_query", "e5-base-v2", 2023, True),
    ("st_BAAI_bge-base-en-v1.5", "bge-base-en-v1.5", 2023, True),
    ("openai_text-embedding-3-small", "text-embedding-3-small", 2024, False),
    ("openai_text-embedding-3-large", "text-embedding-3-large", 2024, False),
    ("st_mixedbread-ai_mxbai-embed-large-v1", "mxbai-embed-large-v1", 2024, False),
    ("st_Snowflake_snowflake-arctic-embed-l-v2.0_prefix_query", "snowflake-arctic-embed-l-v2.0", 2024, False),
    ("vertex_text-embedding-004", "text-embedding-004", 2024, False),
    ("vertex_text-embedding-004_task_type_SEMANTIC_SIMILARITY", "text-embedding-004, similarity task", 2024, False),
    ("voyage_voyage-3-large", "voyage-3-large", 2025, False),
    ("voyage_voyage-3.5", "voyage-3.5", 2025, False),
    ("vertex_gemini-embedding-001", "gemini-embedding-001", 2025, False),
    ("st_Qwen_Qwen3-Embedding-0.6B", "Qwen3-Embedding-0.6B", 2025, False),
    ("voyage_voyage-4", "voyage-4", 2026, False),
)
REGISTERED = tuple(c for c in CONFIGS if c[3])
# Publisher of each model, keyed by the provider or organisation in its folder name.
PUBLISHERS = {
    "sentence-transformers": "sentence-transformers", "intfloat": "intfloat", "BAAI": "BAAI",
    "mixedbread-ai": "Mixedbread", "Snowflake": "Snowflake", "Qwen": "Qwen",
    "openai": "OpenAI", "vertex": "Google", "voyage": "Voyage",
}
EXAMPLE_CACHED = "What were my overall expenses last year?"
FULLSIG_ARMS = {"flash-lite": "gemini-relfull_gemini-3.1-flash-lite", "gpt-6-luna": "openai-relfull_gpt-6-luna"}
RELATIVE_ARM = "gemini-rel_gemini-3.1-flash-lite"
SIGNATURE_ARMS = {"flash-lite": "gemini-relsig_gemini-3.1-flash-lite", "gpt-6-luna": "openai-relsig_gpt-6-luna"}
RUNS = ("r1", "r2", "r3")


# ── reading ──────────────────────────────────────────────────────────────


@lru_cache(maxsize=None)
def load(rel: str) -> dict:
    return json.loads((HERE / rel).read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def text(rel: str) -> str:
    return (HERE / rel).read_text(encoding="utf-8")


def _num(s: str) -> float | None:
    return None if s == "—" else float(s)


def md_design(rel: str, design: str) -> dict:
    """One row of a report.md cache table: value at 0%, 1% and 5% false reuse, and possible."""
    m = re.search(
        rf"^\| {re.escape(design)} \| ([0-9.]+) \| \[[^\]]*\] \| ([0-9.—]+) \| ([0-9.—]+) \| ([0-9.]+) \|",
        text(rel),
        re.M,
    )
    if not m:
        raise ValueError(f"no {design} row in {rel}")
    at0, at1, at5, possible = (_num(x) for x in m.groups())
    return {"at0": at0, "at1": at1, "at5": at5, "possible": possible}


def v1_cache(folder: str) -> dict:
    d = load(f"results/{folder}/report.json")["cache"]["designs"]
    g = d["raw_global"]
    return {
        "global0": g["correct_reuse_at_false_0"]["value"],
        "global1": g["correct_reuse_at_false_0.01"]["value"],
        "global5": g["correct_reuse_at_false_0.05"]["value"],
        "oracle0": d["raw_oracle_entry"]["correct_reuse_at_false_0"]["value"],
        "split_full0": d["split_full"]["correct_reuse_at_false_0"]["value"],
        "possible": g["possible"]["value"],
    }


def md_cache(domain: str, folder: str, holdout: bool) -> dict:
    rel = f"results_md/{domain}/{folder}{'_holdout' if holdout else ''}/report.md"
    g, o = md_design(rel, "raw_global"), md_design(rel, "raw_oracle_entry")
    return {"global0": g["at0"], "global5": g["at5"], "oracle0": o["at0"], "possible": g["possible"]}


def comparison_a(domain: str, folder: str) -> dict:
    m = re.search(r"^\| A \| (\d+) \| ([0-9.]+) \| \[([0-9.]+), ([0-9.]+)\] \|",
                  text(f"results_md/{domain}/{folder}/report.md"), re.M)
    return {"n": int(m.group(1)), "rate": float(m.group(2)), "lo": float(m.group(3)), "hi": float(m.group(4))}


LOG_LABELS = {"text-embedding-004, similarity task": "text-embedding-004, SEMANTIC_SIMILARITY"}


def v1_comparison_a(display: str) -> float:
    """Comparison A on finance v1, from the study log's section 8 table (verified by verify_claims.py)."""
    sec = text("STUDY_LOG.md").split("## 8. ")[1].split("## 9. ")[0]
    label = LOG_LABELS.get(display, display)
    m = re.search(rf"^\| {re.escape(label)} \| ([0-9.]+) \[", sec, re.M)
    if not m:
        raise ValueError(f"no comparison A row for {label} in section 8")
    return float(m.group(1))


def inversion_example(folder: str) -> dict:
    for t in load(f"results/{folder}/report.json")["pairs"]["top_inversions"]:
        if t["cached"] == EXAMPLE_CACHED:
            return t
    raise ValueError(f"no stored example for {folder}")


def human_auc(folder: str) -> dict:
    r = load(f"results_human/similarity/{folder}/report.json")
    return {"auc": r["pooled"]["auc"], "lo": r["pooled"]["ci95"][0], "hi": r["pooled"]["ci95"][1],
            **{d: r[d]["auc"] for d in DOMAINS}}


def human_guard(domain: str, vendor: str, suffix: str = "") -> dict:
    """Full-signature cache on people's questions: 3 runs x 4 registered embedders."""
    out = {"correct": [], "exact": [], "wrong": [], "wrong_template": []}
    for run in RUNS:
        for folder, *_ in REGISTERED:
            r = load(f"results_human/{domain}/extraction/{FULLSIG_ARMS[vendor]}_{run}{suffix}/{folder}/report.json")
            des, cal = r["cache"]["designs"], r["cache"]["calibrated"]["split_template_fullsig"]
            out["correct"].append(des["split_template_fullsig"]["calibrated_correct_reuse"]["value"])
            out["exact"].append(des["split_full_extracted"]["calibrated_correct_reuse"]["value"])
            out["wrong"].append(cal["false_reuses"])
            out["wrong_template"].append(cal["wrong_template_only"] + cal["both"])
    return out


def negation(domain: str, arm: str, run: str) -> dict:
    neg = next(iter(load(f"results_md/{domain}/extraction/{arm}_{run}/accuracy.json")["negation"].values()))
    ex, ex_n = (int(x) for x in neg["excluded_wrong"].split("/"))
    inc, inc_n = (int(x) for x in neg["included_wrong"].split("/"))
    return {"ex": ex, "ex_n": ex_n, "inc": inc, "inc_n": inc_n}


REGISTERED_RUNS = "### exclude=None runs=r1..r3"
YEARFIX_RUNS = "### exclude=None runs=r1-yearfix..r3-yearfix"


def verdicts_human(section: str = REGISTERED_RUNS) -> str:
    return text("results_human/VERDICTS.txt").split(section)[1].split("\n### ")[0]


def hqd_rates(vendor: str, section: str = REGISTERED_RUNS) -> list[float]:
    block = verdicts_human(section).split("== HQ-D:")[1].split("\n== ")[0]
    return [int(a) / int(b) for a, b in re.findall(rf"^\s+{vendor} r\d: (\d+)/(\d+)", block, re.M)]


def hqd_counts(vendor: str, section: str = REGISTERED_RUNS) -> list[int]:
    block = verdicts_human(section).split("== HQ-D:")[1].split("\n== ")[0]
    return [int(a) for a in re.findall(rf"^\s+{vendor} r\d: (\d+)/\d+", block, re.M)]


def hq_domains_holding(vid: str, vendor: str, section: str = REGISTERED_RUNS) -> list[str]:
    block = verdicts_human(section).split(f"== {vid}:")[1].split("\n== ")[0]
    return [d for d in DOMAINS if re.search(rf"-> {vendor} {d}: HOLDS", block)]


def md_verdict(vid: str) -> str:
    """Section 19's registered verdicts, from results_md/VERDICTS.txt."""
    v = text("results_md/VERDICTS.txt")
    m = re.search(rf"^{re.escape(vid)} verdict(?: \(new domains\))?: ([A-Z ]+) \((\d+/\d+)\)", v, re.M)
    if not m and vid in ("G2", "G3"):
        m = re.search(rf"{vid} verdict: ([A-Z ]+) \((\d+/\d+)\)", v)
    return f"{m.group(1).strip().lower()} ({m.group(2)})"


def details_rows(heading: str) -> list[list[str]]:
    part = text("results_human/DETAILS.md").split(heading)[1].split("\n## ")[0]
    return [[c.strip() for c in r.strip().strip("|").split("|")] for r in part.splitlines()
            if r.startswith("| ") and "_s" in r]


MONTH_DAY = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|"
                       r"November|December) \d{1,2}(st|nd|rd|th)?\b")


def period_error_causes() -> dict[str, set[str]]:
    """Section 21's HQ-D causes, recomputed from DETAILS.md's list of every period error."""
    rows = details_rows("## Every period error")  # domain, id, question, gold, gemini, openai
    causes = {
        "missing-year": {r[1] for r in rows if "no year" in r[5]},
        "past-year": {r[1] for r in rows if r[3] == "2025-10-28/2026-10-27"
                      and re.search(r"(past|last) (full )?year", r[2], re.I)},
        "explicit": {r[1] for r in rows if MONTH_DAY.search(r[2])},
    }
    named = set().union(*causes.values())
    causes["other"] = {r[1] for r in rows} - named
    causes["all"] = {r[1] for r in rows}
    return causes


def wrong_reuse_ids(vendors=("gemini", "openai")) -> dict[str, set[str]]:
    rows = details_rows("## Every wrong reuse by split_template_fullsig")  # runs, domain, id, question, cause, ...
    rows = [r for r in rows if r[0] in vendors]
    return {"all": {r[2] for r in rows}, "template": {r[2] for r in rows if r[4] == "template"}}


def meaning_changed() -> set[str]:
    with (HERE / "data_human/meaning_check.csv").open(encoding="utf-8") as f:
        return {r["id"] for r in csv.DictReader(f) if r["same_meaning (Y/N)"] == "N"}


def dataset_counts() -> dict[str, int | list[int]]:
    def lines(rel):
        return sum(1 for _ in (HERE / rel).open(encoding="utf-8"))

    md = [load(f"data_md/{d}/manifest.json") for d in DOMAINS]
    v2 = load("data_v2/manifest.json")
    return {
        "v1-questions": lines("data/questions.jsonl"),
        "v1-pairs": lines("data/pairs.jsonl"),
        "v1-cached": sum(1 for l in (HERE / "data/questions.jsonl").open(encoding="utf-8")
                         if json.loads(l).get("is_anchor")),
        "v2-questions": v2["n_questions"],
        "v2-heldout": v2["n_queries_holdout"],
        "md-questions": [m["n_questions"] for m in md],
        "md-cached": [m["n_anchors"] for m in md],
        "md-heldout": [m["n_queries_holdout"] for m in md],
    }


def hqc() -> tuple[int, int]:
    m = re.search(r"== HQ-C: caught (\d+)/(\d+)", verdicts_human())
    return int(m.group(1)), int(m.group(2))


def meaning_counts() -> tuple[int, int]:
    with (HERE / "data_human/meaning_check.csv").open(encoding="utf-8") as f:
        marks = [r["same_meaning (Y/N)"] for r in csv.DictReader(f)]
    return marks.count("Y"), marks.count("N")


def excludes_agreement() -> list[float]:
    part = text("results_human/DETAILS.md").split("## Full-signature agreement")[1].split("\n## ")[0]
    return [float(r.split("|")[6]) for r in part.splitlines() if r.startswith(("| gemini", "| openai"))]


def v2_holdout_gold(folder: str, design: str) -> float:
    return md_design(f"results_v2/{folder}_holdout/report.md", design)["at0"]


# ── formatting: Python's own float formatting, the convention every report
# and the study log were written with (so a 0.975 reads 0.97 in both) ────


def rnd(x: float, places: int) -> str:
    return f"{x:.{places}f}"


def pct(x: float, places: int = 0) -> str:
    return rnd(x * 100, places)


def span(lo: str, hi: str) -> str:
    return lo if lo == hi else f"{lo}--{hi}"


def pspan(xs, places: int = 0) -> str:
    return span(pct(min(xs), places), pct(max(xs), places))


def dspan(xs, places: int = 2) -> str:
    return span(rnd(min(xs), places), rnd(max(xs), places))


def ispan(xs) -> str:
    return span(str(min(xs)), str(max(xs)))


def share_pspan(xs) -> str:
    """A share shown as a percentage, rounded from its two-decimal form, so
    "0.80--0.97" in a table reads "80--97" in prose, never "80--98"."""
    return span(*(str(round(float(rnd(x, 2)) * 100)) for x in (min(xs), max(xs))))


# ── every number in the paper ───────────────────────────────────────────


def claims() -> dict[str, str]:
    c: dict[str, str] = {}
    v1 = {f: v1_cache(f) for f, *_ in CONFIGS}
    tpl = [md_cache(d, f, False) for d in DOMAINS for f, *_ in CONFIGS]
    ho = [md_cache(d, f, True) for d in DOMAINS for f, *_ in CONFIGS]
    every_global = [x["global0"] for x in v1.values()] + [x["global0"] for x in tpl + ho]
    every_global5 = [x["global5"] for x in v1.values()] + [x["global5"] for x in tpl + ho]
    possible = [v1[CONFIGS[0][0]]["possible"]] + [x["possible"] for x in tpl + ho]

    # Thresholds and the oracle bound
    c["global-max"] = pct(max(every_global), 1)
    c["global5-max"] = pct(max(every_global5), 1)
    c["possible-range"] = pspan(possible)
    c["v1-possible"] = pct(v1[CONFIGS[0][0]]["possible"], 1)
    c["v1-global-range"] = pspan([x["global0"] for x in v1.values()], 1)
    c["v1-oracle-range"] = pspan([x["oracle0"] for x in v1.values()], 1)
    c["v1-oracle-of-possible"] = pspan([x["oracle0"] / x["possible"] for x in v1.values()])
    c["v1-global5-gain-max"] = rnd(max(x["global5"] - x["global0"] for x in v1.values()) * 100, 1)
    c["v1-global5-max"] = pct(max(x["global5"] for x in v1.values()), 1)
    c["v1-split-full-range"] = pspan([x["split_full0"] for x in v1.values()], 1)
    for i, (f, *_rest) in enumerate(CONFIGS):  # Appendix A and B tables
        c[f"a1-{i}-global"] = pct(v1[f]["global0"], 1)
        c[f"a1-{i}-oracle"] = pct(v1[f]["oracle0"], 1)
        for d in DOMAINS:
            c[f"b-{i}-{d}"] = rnd(comparison_a(d, f)["rate"], 3)
    c["oracle-templated"] = pspan([x["oracle0"] for x in v1.values()] + [x["oracle0"] for x in tpl])
    c["oracle-heldout"] = pspan([x["oracle0"] for x in ho])
    c["oracle-heldout-of-possible"] = pspan([x["oracle0"] / x["possible"] for x in ho])
    c["oracle-heldout-voyage3l"] = pspan([md_cache(d, "voyage_voyage-3-large", True)["oracle0"] for d in DOMAINS], 1)
    c["oracle-templated-median"] = pct(statistics.median([x["oracle0"] for x in v1.values()]), 1)

    # Comparison A
    a = [comparison_a(d, f) for d in DOMAINS for f, *_ in CONFIGS]
    c["compA-md-range"] = dspan([x["rate"] for x in a])
    c["compA-md-lowest-lo"] = rnd(min(x["lo"] for x in a), 2)
    c["compA-v1-range"] = dspan([v1_comparison_a(name) for _, name, *_ in CONFIGS])
    c["compA-finance-range"] = dspan([comparison_a("finance", f)["rate"] for f, *_ in CONFIGS])

    # The inversion example
    ex = {f: inversion_example(f) for f, *_ in CONFIGS}
    mp = ex["st_sentence-transformers_all-mpnet-base-v2"]
    c["example-mpnet-swap"] = rnd(mp["wrong_sim"], 3)
    c["example-mpnet-correct"] = rnd(mp["correct_sim"], 3)
    c["example-configs-inverted"] = str(sum(1 for t in ex.values() if t["wrong_sim"] > t["correct_sim"]))
    c["example-gap-min"] = rnd(min(t["wrong_sim"] - t["correct_sim"] for t in ex.values()), 3)

    # Template similarity on held-out wording, gold parameters (v2, four open models)
    c["heldout-template-gold"] = pspan([v2_holdout_gold(f, "split_template") for f, *_ in REGISTERED])
    c["heldout-splitfull-gold"] = pspan([v2_holdout_gold(f, "split_full") for f, *_ in REGISTERED])

    # People's wording: similarity
    reg = [human_auc(f) for f, *_ in REGISTERED]
    sec = [human_auc(f) for f, *_, r in CONFIGS if not r]
    c["hqp-registered"] = dspan([x["auc"] for x in reg])
    c["hqp-registered-upper"] = dspan([x["hi"] for x in reg])
    c["hqp-secondary"] = dspan([x["auc"] for x in sec])
    c["hqp-secondary-upper"] = dspan([x["hi"] for x in sec])
    c["hqp-all"] = dspan([x["auc"] for x in reg + sec])
    c["hqp-it-below-half"] = str(sum(1 for x in reg + sec if x["it_support"] < 0.5))

    # People's wording: the full-signature cache
    g = {(d, v): human_guard(d, v) for d in DOMAINS for v in FULLSIG_ARMS}
    c["fullsig-correct-all"] = dspan([x for gg in g.values() for x in gg["correct"]])
    c["exact-key-all"] = dspan([x for gg in g.values() for x in gg["exact"]])
    for v in FULLSIG_ARMS:
        c[f"fullsig-correct-{v}"] = dspan([x for d in DOMAINS for x in g[(d, v)]["correct"]])
        for d in DOMAINS:
            gg = g[(d, v)]
            c[f"t4-{v}-{d}-correct"] = dspan(gg["correct"])
            c[f"t4-{v}-{d}-wrong"] = ispan(gg["wrong"])
            c[f"t4-{v}-{d}-tpl"] = ispan(gg["wrong_template"])
            c[f"t4-{v}-{d}-exact"] = dspan(gg["exact"])
    c["hqf-holds-flash-lite"] = str(len(hq_domains_holding("HQ-F", "gemini")))
    c["hqf-holds-gpt-6-luna"] = str(len(hq_domains_holding("HQ-F", "openai")))
    c["hqs-holds-flash-lite"] = str(len(hq_domains_holding("HQ-S", "gemini")))
    c["hqs-holds-gpt-6-luna"] = str(len(hq_domains_holding("HQ-S", "openai")))
    fix = [x for d in DOMAINS for x in human_guard(d, "gpt-6-luna", "-yearfix")["correct"]]
    c["yearfix-gpt-correct"] = dspan(fix)
    y, n = meaning_counts()
    c["meaning-y"], c["meaning-n"] = str(y), str(n)
    c["questions-total"] = str(y + n)

    # People's wording: periods and exclusions
    c["hqd-flash-lite"] = pspan(hqd_rates("gemini"), 1)
    c["hqd-gpt-6-luna"] = pspan(hqd_rates("openai"), 1)
    caught, total = hqc()
    c["hqc-caught"], c["hqc-total"], c["hqc-share"] = str(caught), str(total), pct(caught / total)
    c["excludes-agreement"] = pspan(excludes_agreement(), 1)

    # Synthetic wording: the exclusion drop (relative-label prompt, flash-lite)
    for d in DOMAINS:
        runs = [negation(d, RELATIVE_ARM, r) for r in RUNS]
        c[f"g3-{d}-ex"] = ispan([x["ex"] for x in runs])
        c[f"g3-{d}-exn"] = str(runs[0]["ex_n"])
        c[f"g3-{d}-inc"] = ispan([x["inc"] for x in runs])
        c[f"g3-{d}-incn"] = str(runs[0]["inc_n"])
        c[f"g3-{d}-pct"] = pspan([x["ex"] / x["ex_n"] for x in runs])
        for v, arm in SIGNATURE_ARMS.items():
            s = [negation(d, arm, r) for r in RUNS]
            c[f"sig-{v}-{d}-ex"] = ispan([x["ex"] for x in s])
            c[f"sig-{v}-{d}-exn"] = str(s[0]["ex_n"])
    three = [negation(d, RELATIVE_ARM, r) for d in ("finance", "retail", "it_support") for r in RUNS]
    c["g3-three-domains-pct"] = pspan([x["ex"] / x["ex_n"] for x in three])

    # The same comparison under the absolute-date prompt: the prompt moves the
    # drop, by different amounts and directions in each domain
    for d in DOMAINS:
        c[f"abs-{d}-ex"] = ispan([negation(d, "gemini_gemini-3.1-flash-lite", r)["ex"] for r in RUNS])
        x = negation(d, "gemini-rel_gemini-3.5-flash", "r1")
        c[f"flash35-{d}-ex"], c[f"flash35-{d}-exn"] = str(x["ex"]), str(x["ex_n"])

    # Datasets
    n = dataset_counts()
    c["v1-questions"], c["v1-pairs"] = f"{n['v1-questions']:,}", f"{n['v1-pairs']:,}"
    c["v1-cached"], c["v2-heldout"] = str(n["v1-cached"]), str(n["v2-heldout"])
    c["md-questions"] = span(f"{min(n['md-questions']):,}", f"{max(n['md-questions']):,}")
    c["md-cached"], c["md-heldout"] = ispan(n["md-cached"]), ispan(n["md-heldout"])

    # Section 19's registered verdicts (synthetic wording, four domains)
    for vid in ("G1", "G2", "G3", "G4", "H-N", "H-S", "H-N-O", "H-S-O"):
        c[f"verdict-{vid}"] = md_verdict(vid)

    # Relative period labels on synthetic wording: every extraction, no period error
    import sys

    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from verify_claims import period_errors  # the verifier's own count

    rel = [load(f"results_md/{d}/extraction/{RELATIVE_ARM}_{r}/accuracy.json") for d in DOMAINS for r in RUNS]
    c["relative-extractions"] = f"{sum(a['n_questions'] for a in rel):,}"
    c["relative-period-errors"] = str(sum(period_errors(a) for a in rel))

    # People's period errors, by cause
    pe = period_error_causes()
    for k in ("missing-year", "past-year", "explicit", "other", "all"):
        c[f"hqd-cause-{k}"] = str(len(pe[k]))
    c["hqd-yearfix-gpt-6-luna"] = ispan(hqd_counts("openai", YEARFIX_RUNS))
    c["hqd-yearfix-gpt-6-luna-pct"] = pspan(hqd_rates("openai", YEARFIX_RUNS), 1)
    c["hqf-holds-gpt-6-luna-yearfix"] = str(len(hq_domains_holding("HQ-F", "openai", YEARFIX_RUNS)))

    # Wrong reuses on people's wording that are not misread periods
    wr, changed = wrong_reuse_ids(), meaning_changed()
    nonperiod = wr["all"] - pe["all"]
    if not (nonperiod <= changed and wr["template"] <= changed):
        raise ValueError("a non-period or wrong-template reuse is not a meaning-changed question")
    c["wrong-nonperiod-n"], c["wrong-template-n"] = str(len(nonperiod)), str(len(wr["template"]))
    c["meaning-n-writer-a"] = str(sum(1 for i in changed if i[1] == "A"))
    c["meaning-n-writer-b"] = str(sum(1 for i in changed if i[1] == "B"))
    c["meaning-n-writer-c"] = str(sum(1 for i in changed if i[1] == "C"))

    # Forms for prose, and the counts the setup states
    c["fullsig-correct-all-pct"] = share_pspan([x for gg in g.values() for x in gg["correct"]])
    c["exact-key-all-pct"] = share_pspan([x for gg in g.values() for x in gg["exact"]])
    sig = [negation(d, SIGNATURE_ARMS["flash-lite"], r) for d in DOMAINS for r in RUNS]
    c["sig-flash-lite-ex-max"] = str(max(x["ex"] for x in sig))
    c["sig-flash-lite-exn-range"] = ispan([x["ex_n"] for x in sig])
    c["n-configs"] = str(len(CONFIGS))
    c["n-models"] = str(len({name.split(",")[0] for _, name, *_ in CONFIGS}))
    c["n-publishers"] = str(len({PUBLISHERS[f.split("_")[0] if not f.startswith("st_") else f.split("_")[1]]
                                 for f, *_ in CONFIGS}))
    with (HERE / "data_md/human_spec_sheet.csv").open(encoding="utf-8") as f:
        specs = list(csv.DictReader(f))
    c["specs-per-writer"] = str(len(specs))
    c["human-per-domain"] = ispan([load(f"data_human/{d}/manifest.json")["n_human"] for d in DOMAINS])

    # Verdicts that change when rows are excluded (the paper must report both)
    def names(ds):
        ds = [DOMAIN_NAMES[d] if d == "it_support" else d for d in ds]
        return "none" if not ds else ds[0] if len(ds) == 1 else ", ".join(ds[:-1]) + " and " + ds[-1]

    for tag, sec in (("", REGISTERED_RUNS), ("-copied", "### exclude=copied runs=r1..r3"),
                     ("-meaning", "### exclude=meaning runs=r1..r3")):
        for vid in ("HQ-F", "HQ-S"):
            for v, vendor in (("flash-lite", "gemini"), ("gpt-6-luna", "openai")):
                c[f"{vid.lower()}-domains-{v}{tag}"] = names(hq_domains_holding(vid, vendor, sec))
    return c


def main() -> None:
    for k, v in claims().items():
        print(f"{k:34s} {v}")


if __name__ == "__main__":
    main()
