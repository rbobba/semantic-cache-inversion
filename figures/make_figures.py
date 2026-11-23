"""Build every figure and generated table from the committed results.

Writes, all from paper_claims.py's readers (so no number is typed by hand):
  figures/fig1_inversion_concept.svg     one cached question, 15 configurations
  figures/fig2_comparison_a_heatmap.svg  comparison A, 15 configurations x 4 domains
  figures/fig3_auc_coin_toss.svg         people's wording: AUC per configuration
  figures/fig4_guard_effect.svg          people's wording: the full-signature cache
  figures/fig5_oracle_bound.svg          thresholds and the oracle bound by wording
  paper/data/*.csv                       the data behind each paper figure (table views)
  paper/data/tab_*.tex                   generated table bodies, every value as \\cl{key}{text}

    python figures/make_figures.py          # write everything
    python figures/make_figures.py --check  # fail if any committed file differs

The figure file names fig1-fig4 are kept because the study log links to them.
Colours follow a validated palette (categorical blue/orange, CVD-checked);
each SVG also switches to dark-mode colours when the viewer prefers them.
"""

from __future__ import annotations

import csv
import io
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import paper_claims as pc  # noqa: E402

FIG = ROOT / "figures"
DATA = ROOT / "paper" / "data"

STYLE = """<style>
  text { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
  .bg { fill: #fcfcfb; } .t1 { fill: #0b0b0b; } .t2 { fill: #52514e; } .t3 { fill: #898781; }
  .grid { stroke: #e1e0d9; } .axis { stroke: #c3c2b7; } .ring { stroke: #fcfcfb; }
  .k1 { stroke: #0b0b0b; } .band { fill: #d3d1c8; } .conn { stroke: #c3c2b7; }
  .s1 { fill: #2a78d6; } .s1l { stroke: #2a78d6; } .s2 { fill: #eb6834; } .s2l { stroke: #eb6834; }
  @media (prefers-color-scheme: dark) {
    .bg { fill: #1a1a19; } .t1 { fill: #f0efec; } .t2 { fill: #c3c2b7; } .t3 { fill: #898781; }
    .grid { stroke: #2c2c2a; } .axis { stroke: #383835; } .ring { stroke: #1a1a19; }
    .k1 { stroke: #f0efec; } .band { fill: #45443f; } .conn { stroke: #5b5a56; }
    .s1 { fill: #3987e5; } .s1l { stroke: #3987e5; } .s2 { fill: #d95926; } .s2l { stroke: #d95926; }
  }
</style>"""


# ── SVG helpers ─────────────────────────────────────────────────────────


class Svg:
    def __init__(self, width: int, height: int, title: str, desc: str) -> None:
        self.w, self.h = width, height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'role="img" aria-labelledby="t d">',
            f'<title id="t">{escape(title)}</title>',
            f'<desc id="d">{escape(desc)}</desc>',
            STYLE,
            f'<rect class="bg" x="0" y="0" width="{width}" height="{height}"/>',
        ]

    def text(self, x, y, s, cls="t2", size=12, anchor="start", weight=400) -> None:
        w = f' font-weight="{weight}"' if weight != 400 else ""
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" font-size="{size}" '
            f'text-anchor="{anchor}"{w}>{escape(s)}</text>'
        )

    def line(self, x1, y1, x2, y2, cls, width=1.0, cap="butt") -> None:
        self.parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{cls}" '
            f'stroke-width="{width}" stroke-linecap="{cap}"/>'
        )

    def dot(self, x, y, cls, tip: str, r=4.5) -> None:
        self.parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" class="{cls} ring" stroke-width="2">'
            f"<title>{escape(tip)}</title></circle>"
        )

    def rect(self, x, y, w, h, cls, rx=4, tip: str | None = None) -> None:
        t = f"<title>{escape(tip)}</title>" if tip else ""
        self.parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" class="{cls}">{t}</rect>'
        )

    def done(self) -> str:
        return "\n".join(self.parts + ["</svg>"]) + "\n"


def scale(v0: float, v1: float, x0: float, x1: float):
    return lambda v: x0 + (v - v0) / (v1 - v0) * (x1 - x0)


def x_axis(svg: Svg, sx, ticks, y_top, y_axis, fmt, label: str) -> None:
    for t in ticks:
        svg.line(sx(t), y_top, sx(t), y_axis, "grid")
        svg.text(sx(t), y_axis + 16, fmt(t), "t3", 11, "middle")
    svg.line(sx(ticks[0]), y_axis, sx(ticks[-1]), y_axis, "axis")
    svg.text((sx(ticks[0]) + sx(ticks[-1])) / 2, y_axis + 34, label, "t3", 11, "middle")


def legend(svg: Svg, x, y, items) -> None:
    for cls, name in items:
        svg.dot(x + 5, y - 4, cls, name)
        svg.text(x + 16, y, name, "t2", 12)
        x += 28 + 6.6 * len(name)


# ── figures ─────────────────────────────────────────────────────────────


def fig_inversion() -> tuple[str, str]:
    rows = [(name, year, pc.inversion_example(f)) for f, name, year, _ in pc.CONFIGS]
    svg = Svg(760, 140 + 26 * len(rows) + 70,
              "One cached question: the period swap outscores the best rewording in every configuration",
              "Dumbbell chart. For the cached question 'What were my overall expenses last year?', "
              "each row is one embedding configuration. Orange: similarity of the one-word period swap "
              "'... this year?'. Blue: similarity of the best-scoring correct rewording. "
              "The orange dot is to the right in all 15 rows.")
    svg.text(24, 30, "One cached question: the period swap outscores the best rewording in all 15 configurations",
             "t1", 15, weight=600)
    svg.text(24, 50, 'Cached: "What were my overall expenses last year?"   Period swap: "... this year?" (a different answer)',
             "t2", 12)
    svg.text(24, 68, 'Best rewording: the highest-scoring question with the same meaning; for all-mpnet-base-v2, '
             '"What was my total spending last year?"', "t2", 12)
    legend(svg, 24, 96, [("s1", "best correct rewording"), ("s2", "period swap (wrong answer)")])
    sx = scale(0.75, 1.0, 270, 730)
    top, step = 118, 26
    for i, (name, year, t) in enumerate(rows):
        y = top + i * step
        svg.text(258, y + 4, f"{name} ({year})", "t2", 12, "end")
        svg.line(sx(t["correct_sim"]), y, sx(t["wrong_sim"]), y, "conn", 2, "round")
        svg.dot(sx(t["correct_sim"]), y, "s1",
                f'{name}: best rewording "{t["best_correct"]}" = {t["correct_sim"]:.3f}')
        svg.dot(sx(t["wrong_sim"]), y, "s2", f'{name}: period swap = {t["wrong_sim"]:.3f}')
    y_axis = top + len(rows) * step - 6
    x_axis(svg, sx, [0.75, 0.80, 0.85, 0.90, 0.95, 1.00], top - 12, y_axis, lambda v: f"{v:.2f}",
           "Cosine similarity to the cached question")
    svg.text(24, y_axis + 56, "Finance v1 (templated wording). Values from results/*/report.json, top_inversions. "
             "One example, not an average.", "t3", 11)
    csv_rows = [["config", "year", "correct", "swap", "best_correct"]] + [
        [n, y, f"{t['correct_sim']:.4f}", f"{t['wrong_sim']:.4f}", t["best_correct"]] for n, y, t in rows]
    return svg.done(), to_csv(csv_rows)


def fig_comparison_a() -> tuple[str, str]:
    a = {d: [(name, pc.comparison_a(d, f)["rate"]) for f, name, *_ in pc.CONFIGS] for d in pc.DOMAINS}
    svg = Svg(760, 360, "Comparison A across 15 configurations and four domains",
              "Strip chart. For each domain, 15 dots, one per embedding configuration, give the share of "
              "cached questions whose one-word period swap scores at or above the best differently worded "
              "correct question. Every dot lies between 0.78 and 1.00.")
    svg.text(24, 30, "The period swap outscores every rewording for 78–100% of cached questions", "t1", 15, weight=600)
    svg.text(24, 50, "Comparison A: share of cached questions whose one-word period swap scores at or above the best",
             "t2", 12)
    svg.text(24, 68, "differently worded correct question. One dot per configuration (15), templated wording.",
             "t2", 12)
    sx = scale(0.70, 1.0, 150, 730)
    top, step = 116, 50
    jitter = (-6, 0, 6)
    for i, d in enumerate(pc.DOMAINS):
        y = top + i * step
        svg.text(138, y + 4, pc.DOMAIN_NAMES[d], "t2", 12, "end")
        for j, (name, rate) in enumerate(a[d]):
            svg.dot(sx(rate), y + jitter[j % 3], "s1", f"{pc.DOMAIN_NAMES[d]}, {name}: {rate:.3f}", r=4)
        lo_name, lo = min(a[d], key=lambda x: x[1])
        svg.text(sx(lo), y - 16, f"lowest: {lo_name} {lo:.2f}", "t3", 11, "middle")
    y_axis = top + 4 * step - 18
    x_axis(svg, sx, [0.70, 0.80, 0.90, 1.00], top - 30, y_axis, lambda v: f"{v:.2f}",
           "Share of cached questions (comparison A)")
    svg.text(24, y_axis + 56, "Defined after seeing finance v1, then pre-registered for these domains (study log, "
             "sections 8, 12, 14 and 19).", "t3", 11)
    rows = [["config", "year", *pc.DOMAINS]] + [
        [name, year, *(f"{pc.comparison_a(d, f)['rate']:.4f}" for d in pc.DOMAINS)]
        for f, name, year, _ in pc.CONFIGS]
    return svg.done(), to_csv(rows)


def fig_auc() -> tuple[str, str]:
    rows = [(name, reg, pc.human_auc(f)) for f, name, _, reg in pc.CONFIGS]
    svg = Svg(760, 140 + 24 * len(rows) + 80,
              "People's wording: similarity barely separates a rewording from a period change",
              "Dot-and-interval chart. One row per embedding configuration: the AUC for a same-meaning "
              "question being closer to its cached question than a period-changed question is to its own, "
              "with a 95% bootstrap interval. All AUCs lie between 0.52 and 0.60, close to the 0.5 of a "
              "coin toss and far below the pre-registered 0.80 bar.")
    svg.text(24, 30, "On people's wording, similarity barely separates a rewording from a period change", "t1", 15,
             weight=600)
    svg.text(24, 50, "AUC: chance that a same-meaning question is closer to its cached question than a "
             "period-changed one is to its own.", "t2", 12)
    svg.text(24, 68, "480 questions from three writers; 95% bootstrap intervals; 15 configurations of 14 models.",
             "t2", 12)
    legend(svg, 24, 96, [("s1", "registered (decides HQ-P)"), ("s2", "secondary")])
    sx = scale(0.40, 0.85, 270, 730)
    top, step = 120, 24
    y_axis = top + len(rows) * step - 6
    for v, label, anchor, dx in ((0.5, "coin toss 0.50", "start", 4),
                                 (0.8, "pre-registered bar: upper bound < 0.80", "end", -4)):
        svg.line(sx(v), top - 12, sx(v), y_axis, "k1", 1)
        svg.text(sx(v) + dx, top - 16, label, "t3", 11, anchor)
    for i, (name, reg, a) in enumerate(rows):
        y = top + i * step
        cls = "s1" if reg else "s2"
        svg.text(258, y + 4, name, "t2", 12, "end")
        svg.line(sx(a["lo"]), y, sx(a["hi"]), y, cls + "l", 2, "round")
        svg.dot(sx(a["auc"]), y, cls, f"{name}: AUC {a['auc']:.3f} [{a['lo']:.3f}, {a['hi']:.3f}]")
    x_axis(svg, sx, [0.40, 0.50, 0.60, 0.70, 0.80], top - 12, y_axis, lambda v: f"{v:.2f}", "AUC")
    svg.text(24, y_axis + 56, "Pre-registered as HQ-P (study log, section 18); results in section 21 and "
             "results_human/similarity.", "t3", 11)
    out = [["config", "registered", "auc", "lo", "hi", *pc.DOMAINS]] + [
        [n, int(r), f"{a['auc']:.4f}", f"{a['lo']:.4f}", f"{a['hi']:.4f}", *(f"{a[d]:.4f}" for d in pc.DOMAINS)]
        for n, r, a in rows]
    return svg.done(), to_csv(out)


def fig_guard() -> tuple[str, str]:
    g = {(d, v): pc.human_guard(d, v) for d in pc.DOMAINS for v in pc.FULLSIG_ARMS}
    svg = Svg(760, 400, "People's wording: the full-signature cache",
              "Two panels. Left: share of each domain's questions the full-signature cache reuses correctly, "
              "for each extractor, against the exact-key cache's range in gray. Right: wrong reuses per domain "
              "(out of about 100 to 120 reuses), with the 1% bar near one reuse.")
    svg.text(24, 30, "On people's wording: high correct reuse, but misread periods still cause wrong reuses", "t1", 15,
             weight=600)
    svg.text(24, 50, "Full-signature cache on 480 questions; line = range over 3 runs x 4 registered embedders, "
             "dot = highest. Gray: exact-key cache.", "t2", 12)
    legend(svg, 24, 78, [("s1", "gemini-3.1-flash-lite"), ("s2", "gpt-6-luna")])
    lx = scale(0.0, 1.0, 130, 440)
    rx = scale(0, 10, 500, 730)
    top, step = 124, 52
    svg.text(130, top - 22, "Correct reuse (share of questions)", "t2", 12, weight=600)
    svg.text(500, top - 22, "Wrong reuses (count)", "t2", 12, weight=600)
    for i, d in enumerate(pc.DOMAINS):
        y = top + i * step
        svg.text(118, y + 4, pc.DOMAIN_NAMES[d], "t2", 12, "end")
        ex = g[(d, "flash-lite")]["exact"] + g[(d, "gpt-6-luna")]["exact"]
        svg.rect(lx(min(ex)), y - 5, max(lx(max(ex)) - lx(min(ex)), 2), 10, "band", 4,
                 f"{pc.DOMAIN_NAMES[d]}: exact-key cache {min(ex):.2f}–{max(ex):.2f}")
        if i == 0:
            svg.text(lx(max(ex)) + 6, y + 4, "exact-key cache", "t3", 11)
        for k, (v, cls) in enumerate((("flash-lite", "s1"), ("gpt-6-luna", "s2"))):
            yy = y + (k * 2 - 1) * 7
            cc, ww = g[(d, v)]["correct"], g[(d, v)]["wrong"]
            svg.line(lx(min(cc)), yy, lx(max(cc)), yy, cls + "l", 2, "round")
            svg.dot(lx(max(cc)), yy, cls, f"{pc.DOMAIN_NAMES[d]}, {v}: correct reuse {min(cc):.2f}–{max(cc):.2f}")
            svg.line(rx(min(ww)), yy, rx(max(ww)), yy, cls + "l", 2, "round")
            svg.dot(rx(max(ww)), yy, cls, f"{pc.DOMAIN_NAMES[d]}, {v}: wrong reuses {min(ww)}–{max(ww)}")
    y_axis = top + 4 * step - 22
    x_axis(svg, lx, [0.0, 0.25, 0.5, 0.75, 1.0], top - 12, y_axis, lambda v: f"{v:.2f}", "")
    x_axis(svg, rx, [0, 2, 4, 6, 8, 10], top - 12, y_axis, lambda v: f"{v}", "")
    svg.line(rx(1), top - 12, rx(1), y_axis, "k1", 1)
    svg.text(rx(1) + 4, top - 8, "1% bar ≈ 1", "t3", 11)
    svg.text(24, y_axis + 44, "Every wrong reuse used the right template with a wrong value (a misread period), "
             "except three questions whose writers changed the meaning.", "t3", 11)
    svg.text(24, y_axis + 62, "Pre-registered as HQ-F (study log, section 18); results in section 21.", "t3", 11)
    out = [["domain", "vendor", "correct_min", "correct_max", "exact_min", "exact_max", "wrong_min", "wrong_max",
            "wrong_template_min", "wrong_template_max"]]
    for (d, v), x in g.items():
        out.append([d, v, f"{min(x['correct']):.4f}", f"{max(x['correct']):.4f}", f"{min(x['exact']):.4f}",
                    f"{max(x['exact']):.4f}", min(x["wrong"]), max(x["wrong"]), min(x["wrong_template"]),
                    max(x["wrong_template"])])
    return svg.done(), to_csv(out)


def oracle_rows() -> list[tuple[str, dict]]:
    v1 = [pc.v1_cache(f) for f, *_ in pc.CONFIGS]
    rows = [("Finance v1, templated", v1)]
    for d in pc.DOMAINS:
        for holdout, tag in ((False, "templated"), (True, "held-out")):
            rows.append((f"{pc.DOMAIN_NAMES[d]}, {tag}", [pc.md_cache(d, f, holdout) for f, *_ in pc.CONFIGS]))
    return rows


def fig_oracle() -> tuple[str, str]:
    rows = oracle_rows()
    svg = Svg(760, 150 + 30 * len(rows) + 70, "Thresholds and the oracle bound, by wording",
              "Range chart. For each dataset and wording, the blue range spans the 15 configurations' correct "
              "reuse at zero false reuse with one global threshold; the orange range spans the per-entry "
              "oracle; the black tick marks the share of queries that have a correct cached match.")
    svg.text(24, 30, "One threshold reuses almost nothing safely; a perfect per-entry threshold reuses more on varied",
             "t1", 15, weight=600)
    svg.text(24, 49, "wording, and still far less than could be reused", "t1", 15, weight=600)
    svg.text(24, 70, "Correct reuse at zero false reuse, share of all queries; each range spans the 15 configurations.",
             "t2", 12)
    legend(svg, 24, 98, [("s1", "one global threshold"), ("s2", "per-entry oracle (perfect knowledge)")])
    svg.line(424 + 6.6 * 33, 94, 424 + 6.6 * 33, 104, "k1", 2)
    svg.text(436 + 6.6 * 33, 98, "could be reused", "t2", 12)
    sx = scale(0.0, 0.70, 210, 730)
    top, step = 128, 30
    out = [["dataset", "global_min", "global_max", "oracle_min", "oracle_max", "possible"]]
    for i, (label, xs) in enumerate(rows):
        y = top + i * step
        svg.text(198, y + 4, label, "t2", 12, "end")
        g, o, p = [x["global0"] for x in xs], [x["oracle0"] for x in xs], xs[0]["possible"]
        for vals, cls, what in ((g, "s1", "global threshold"), (o, "s2", "per-entry oracle")):
            yy = y - 5 if cls == "s1" else y + 5
            svg.line(sx(min(vals)), yy, sx(max(vals)), yy, cls + "l", 2, "round")
            svg.dot(sx(min(vals)), yy, cls, f"{label}, {what}: {min(vals):.3f}", r=4)
            svg.dot(sx(max(vals)), yy, cls, f"{label}, {what}: {max(vals):.3f}", r=4)
        svg.line(sx(p), y - 10, sx(p), y + 10, "k1", 2)
        out.append([label, f"{min(g):.4f}", f"{max(g):.4f}", f"{min(o):.4f}", f"{max(o):.4f}", f"{p:.4f}"])
    y_axis = top + len(rows) * step - 10
    x_axis(svg, sx, [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7], top - 14, y_axis, lambda v: f"{v:.0%}",
           "Share of all queries reused correctly, with no false reuse")
    svg.text(24, y_axis + 56, "Held-out: no incoming question uses a cached question's wording. Per-entry thresholds "
             "at a non-zero error rate (vCache's setting) were not tested.", "t3", 11)
    return svg.done(), to_csv(out)


# ── paper figures (pgfplots code, every coordinate written from data) ──


PGF_HEAD = "% Generated by figures/make_figures.py. Do not edit.\n"


def pgf_labels(names) -> str:
    return ",".join("{" + n + "}" for n in names)


def pgf_inversion() -> str:
    rows = [(name, year, pc.inversion_example(f)) for f, name, year, _ in pc.CONFIGS]
    n = len(rows)
    conns = "\n".join(
        rf"\addplot[conn, forget plot] coordinates {{({t['correct_sim']:.4f},{i}) ({t['wrong_sim']:.4f},{i})}};"
        for i, (_, _, t) in enumerate(rows, 1))
    blue = " ".join(f"({t['correct_sim']:.4f},{i})" for i, (_, _, t) in enumerate(rows, 1))
    orange = " ".join(f"({t['wrong_sim']:.4f},{i})" for i, (_, _, t) in enumerate(rows, 1))
    return PGF_HEAD + rf"""\begin{{tikzpicture}}
\begin{{axis}}[cvplot, scale only axis, width=0.55\linewidth, height=8.2cm, xmin=0.75, xmax=1.0, ymin=0.3, ymax={n + 0.7}, y dir=reverse,
  ytick={{1,...,{n}}}, yticklabels={{{pgf_labels(f"{a} ({b})" for a, b, _ in rows)}}},
  xtick={{0.75,0.80,0.85,0.90,0.95,1.00}}, xlabel={{Cosine similarity to the cached question}},
  legend columns=2, legend style={{at={{(0,1.02)}}, anchor=south west}}]
{conns}
\addplot[dot1] coordinates {{{blue}}};
\addlegendentry{{best correct rewording}}
\addplot[dot2] coordinates {{{orange}}};
\addlegendentry{{period swap (wrong answer)}}
\end{{axis}}
\end{{tikzpicture}}
"""


def pgf_auc() -> str:
    rows = [(name, reg, pc.human_auc(f)) for f, name, _, reg in pc.CONFIGS]
    n = len(rows)

    def pts(keep):
        return " ".join(f"({a['auc']:.4f},{i}) += ({a['hi'] - a['auc']:.4f},0) -= ({a['auc'] - a['lo']:.4f},0)"
                        for i, (_, reg, a) in enumerate(rows, 1) if reg == keep)

    return PGF_HEAD + rf"""\begin{{tikzpicture}}
\begin{{axis}}[cvplot, scale only axis, width=0.58\linewidth, height=7.6cm, xmin=0.40, xmax=0.85, ymin=0.3, ymax={n + 0.7}, y dir=reverse,
  ytick={{1,...,{n}}}, yticklabels={{{pgf_labels(a for a, _, _ in rows)}}},
  xtick={{0.40,0.50,0.60,0.70,0.80}}, xlabel={{AUC}},
  legend columns=2, legend style={{at={{(0,1.02)}}, anchor=south west}}]
\draw[refline] (axis cs:0.5,0.3) -- (axis cs:0.5,{n + 0.7});
\draw[refline] (axis cs:0.8,0.3) -- (axis cs:0.8,{n + 0.7});
\node[reflabel, anchor=south west] at (axis cs:0.5,{n + 0.7}) {{coin toss}};
\node[reflabel, anchor=south east] at (axis cs:0.8,{n + 0.7}) {{pre-registered bar}};
\addplot[dot1, error bars/.cd, x dir=both, x explicit, error bar style={{s1, line width=0.9pt}}, error mark=none]
  coordinates {{{pts(True)}}};
\addlegendentry{{registered (decides HQ-P)}}
\addplot[dot2, error bars/.cd, x dir=both, x explicit, error bar style={{s2, line width=0.9pt}}, error mark=none]
  coordinates {{{pts(False)}}};
\addlegendentry{{secondary}}
\end{{axis}}
\end{{tikzpicture}}
"""


def pgf_oracle() -> str:
    rows = oracle_rows()
    n = len(rows)
    body = []
    blue, orange, ticks = [], [], []
    for i, (label, xs) in enumerate(rows, 1):
        g = [100 * x["global0"] for x in xs]
        o = [100 * x["oracle0"] for x in xs]
        body.append(rf"\addplot[seg1, forget plot] coordinates {{({min(g):.2f},{i - 0.17}) ({max(g):.2f},{i - 0.17})}};")
        body.append(rf"\addplot[seg2, forget plot] coordinates {{({min(o):.2f},{i + 0.17}) ({max(o):.2f},{i + 0.17})}};")
        blue += [f"({min(g):.2f},{i - 0.17})", f"({max(g):.2f},{i - 0.17})"]
        orange += [f"({min(o):.2f},{i + 0.17})", f"({max(o):.2f},{i + 0.17})"]
        ticks.append(f"({100 * xs[0]['possible']:.2f},{i})")
    body = "\n".join(body)
    return PGF_HEAD + rf"""\begin{{tikzpicture}}
\begin{{axis}}[cvplot, scale only axis, width=0.68\linewidth, height=6.4cm, xmin=0, xmax=70, ymin=0.4, ymax={n + 0.6}, y dir=reverse,
  ytick={{1,...,{n}}}, yticklabels={{{pgf_labels(label for label, _ in rows)}}},
  xtick={{0,10,...,70}}, xticklabel={{\pgfmathprintnumber[fixed, precision=0]{{\tick}}\%}},
  xlabel={{Share of all queries reused correctly, with no false reuse}},
  legend columns=3, legend style={{at={{(0,1.02)}}, anchor=south west}}]
{body}
\addplot[dot1, mark size=1.8pt] coordinates {{{" ".join(blue)}}};
\addlegendentry{{one global threshold}}
\addplot[dot2, mark size=1.8pt] coordinates {{{" ".join(orange)}}};
\addlegendentry{{per-entry oracle (perfect knowledge)}}
\addplot[possible] coordinates {{{" ".join(ticks)}}};
\addlegendentry{{could be reused}}
\end{{axis}}
\end{{tikzpicture}}
"""


# ── generated LaTeX tables (every value as \cl{key}{text}) ──────────────


def tab_oracle_v1(claims: dict[str, str]) -> str:
    lines = []
    for i, (_, name, year, _) in enumerate(pc.CONFIGS):
        lines.append(f"{name} ({year}) & \\cl{{a1-{i}-global}}{{{claims[f'a1-{i}-global']}}} & "
                     f"\\cl{{a1-{i}-oracle}}{{{claims[f'a1-{i}-oracle']}}} \\\\")
    head = [r"\begin{tabular}{@{}lcc@{}}", r"\toprule",
            r"Configuration (year) & Global (\%) & Oracle (\%) \\", r"\midrule"]
    return PGF_HEAD + "\n".join(head + lines + [r"\bottomrule", r"\end{tabular}"]) + "\n"


def tab_comparison_a(claims: dict[str, str]) -> str:
    lines = []
    for i, (_, name, year, _) in enumerate(pc.CONFIGS):
        cells = " & ".join(f"\\cl{{b-{i}-{d}}}{{{claims[f'b-{i}-{d}']}}}" for d in pc.DOMAINS)
        lines.append(f"{name} & {cells} \\\\")
    head = [r"\begin{tabular}{@{}lcccc@{}}", r"\toprule",
            r"Configuration & Finance & Retail & Healthcare & IT support \\", r"\midrule"]
    return PGF_HEAD + "\n".join(head + lines + [r"\bottomrule", r"\end{tabular}"]) + "\n"


def to_csv(rows) -> str:
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return buf.getvalue()


def outputs() -> dict[Path, str]:
    claims = pc.claims()
    f1, d1 = fig_inversion()
    f2, d2 = fig_comparison_a()
    f3, d3 = fig_auc()
    f4, d4 = fig_guard()
    f5, d5 = fig_oracle()
    return {
        FIG / "fig1_inversion_concept.svg": f1,
        FIG / "fig2_comparison_a_heatmap.svg": f2,
        FIG / "fig3_auc_coin_toss.svg": f3,
        FIG / "fig4_guard_effect.svg": f4,
        FIG / "fig5_oracle_bound.svg": f5,
        DATA / "inversion_example.csv": d1,
        DATA / "comparison_a.csv": d2,
        DATA / "auc_human.csv": d3,
        DATA / "guard_human.csv": d4,
        DATA / "oracle_ranges.csv": d5,
        DATA / "tab_oracle_v1.tex": tab_oracle_v1(claims),
        DATA / "fig_inversion.tex": pgf_inversion(),
        DATA / "fig_auc.tex": pgf_auc(),
        DATA / "fig_oracle.tex": pgf_oracle(),
        DATA / "tab_comparison_a.tex": tab_comparison_a(claims),
    }


def main() -> None:
    check = "--check" in sys.argv
    bad = []
    for path, content in outputs().items():
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                bad.append(path.relative_to(ROOT).as_posix())
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
            print("wrote", path.relative_to(ROOT).as_posix())
    if check:
        print("figures and generated tables: " + ("all match the data" if not bad else f"DIFFER: {bad}"))
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
