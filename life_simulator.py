#!/usr/bin/env python3
"""
Life Monte Carlo Simulator — Alex's 50-Year Trajectory
Romantic  ·  Intellectual  ·  Financial

Usage:
    python life_simulator.py

Outputs:
    - Terminal narrative for 6 scenario bands (worst 1%, best 1%, 4 averages)
    - life_simulator_chart.png  — trajectory visualisation
    - life_simulator_events.txt — full event log for each scenario
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
import textwrap, sys, time

# ──────────────────────────────────────────────────────────────────────────────
#  PERSONAL PROFILE  (calibrated from conversation with Alex, June 2026)
# ──────────────────────────────────────────────────────────────────────────────
PROFILE = {
    "name":            "Alex",
    "age_now":         30,           # estimated
    "partner":         "Mădălina",
    "partner_context": "long-distance; she said visiting more often is enough",
    # Intellectual baseline
    "mandarin_hsk":    1.25,         # HSK-1, "starting to click" → small momentum bonus
    "ai_expertise":    0.38,         # active: Jake van Clief agentic-AI workflows
    "knowledge":       0.42,         # general intellectual breadth
    # Financial baseline  (tech professional abroad, UK/EU range)
    "income":          68_000,       # £/€ annual
    "net_worth":       22_000,
    "savings_rate":    0.22,
    "annual_expenses": 33_600,       # ~£2,800/mo
}

N_SIMS = 12_000
YEARS  = 50

_rng = np.random.default_rng()

# ──────────────────────────────────────────────────────────────────────────────
#  UTILITIES
# ──────────────────────────────────────────────────────────────────────────────

def clamp(x, lo=0.0, hi=1.0):
    return float(np.clip(x, lo, hi))

def roll(p):
    return bool(_rng.random() < p)

def gauss(mu, sigma, lo=None, hi=None):
    v = float(_rng.normal(mu, sigma))
    if lo is not None: v = max(lo, v)
    if hi is not None: v = min(hi, v)
    return v

def fmt_currency(v):
    if v >= 1_000_000:
        return f"£{v/1_000_000:.2f}M"
    if v >= 1_000:
        return f"£{v/1_000:.0f}k"
    return f"£{v:.0f}"

# ──────────────────────────────────────────────────────────────────────────────
#  CORE SIMULATION
# ──────────────────────────────────────────────────────────────────────────────

def simulate_one() -> dict:
    """
    Simulate one 50-year life.

    Relationship states:
        dating      — with Mădălina, long-distance
        engaged     — engaged to Mădălina
        married_m   — married to Mădălina
        split_m     — broke up / divorced from Mădălina
        dating_o    — dating someone new
        married_o   — married someone new
        single      — unattached
    """
    age       = PROFILE["age_now"]

    # ── Romantic state ──────────────────────────────────────────
    rel       = "dating"
    r_hap     = 0.72       # relationship happiness 0–1
    children  = 0
    ld_years  = 0          # years in long-distance phase

    # ── Intellectual state ──────────────────────────────────────
    mandarin  = PROFILE["mandarin_hsk"]
    ai_skill  = PROFILE["ai_expertise"]
    knowledge = PROFILE["knowledge"]
    in_asia   = False
    ai_co     = False
    ai_co_bad = 0          # consecutive bad years for the company

    # ── Financial state ─────────────────────────────────────────
    income    = float(PROFILE["income"])
    net_worth = float(PROFILE["net_worth"])
    expenses  = float(PROFILE["annual_expenses"])
    sr        = PROFILE["savings_rate"]
    passive   = 0.0
    fin_free  = False

    # ── History arrays ───────────────────────────────────────────
    rom_arr   = np.zeros(YEARS)
    int_arr   = np.zeros(YEARS)
    fin_arr   = np.zeros(YEARS)
    nw_arr    = np.zeros(YEARS)
    inc_arr   = np.zeros(YEARS)
    man_arr   = np.zeros(YEARS)
    ais_arr   = np.zeros(YEARS)
    rel_arr   = [""] * YEARS
    kid_arr   = np.zeros(YEARS, int)
    ev_arr    = [[] for _ in range(YEARS)]

    prev_mandarin = mandarin

    for yr in range(YEARS):
        age += 1
        evs = []

        # ────────────────────────────────── ROMANTIC ──────────────

        if rel == "dating":
            ld_years += 1
            ld_strain = 0.022 * min(ld_years, 7)
            r_hap = clamp(r_hap - ld_strain + gauss(0, 0.045))

            # Proposal probability — peaks years 1-3, decays after 5
            p_engage = max(0.0, 0.27 * max(0.0, 1 - 0.12 * max(0, ld_years - 3)))
            if yr >= 1 and roll(p_engage):
                rel = "engaged"
                r_hap = clamp(r_hap + 0.13)
                evs.append(f"Proposed to Mădălina  (age {age})")
            elif roll(ld_strain * 0.85 + 0.025):
                rel = "split_m"
                r_hap = clamp(r_hap - 0.32)
                evs.append(f"Long-distance strain → split with Mădălina  (age {age})")

        elif rel == "engaged":
            ld_years += 1
            if roll(0.63):
                rel = "married_m"
                r_hap = clamp(r_hap + 0.11)
                ld_years = 0
                evs.append(f"Married Mădălina  (age {age})")
            elif roll(0.05):
                rel = "split_m"
                r_hap = clamp(r_hap - 0.28)
                evs.append(f"Engagement ended  (age {age})")

        elif rel == "married_m":
            r_hap = clamp(r_hap + gauss(0.006, 0.048))
            p_div = max(0.008, 0.030 - (r_hap - 0.5) * 0.022)
            if roll(p_div):
                rel = "split_m"
                r_hap = clamp(r_hap - 0.38)
                net_worth *= gauss(0.74, 0.09, 0.48, 0.93)
                evs.append(f"Divorced Mădălina  (age {age})")
            else:
                # Children
                if children < 3 and age <= 44:
                    p_child = max(0.0, 0.20 - children * 0.06 - max(0, age - 37) * 0.024)
                    if roll(p_child):
                        children += 1
                        r_hap = clamp(r_hap + 0.08)
                        expenses *= 1.14
                        evs.append(f"Child #{children} born  (age {age})")
                if roll(0.06):
                    r_hap = clamp(r_hap + 0.05)
                    evs.append(f"Beautiful chapter with Mădălina  (age {age})")

        elif rel == "split_m":
            r_hap = clamp(r_hap + gauss(0.025, 0.055))
            if roll(0.25):
                rel = "dating_o"
                evs.append(f"New relationship begins  (age {age})")

        elif rel == "dating_o":
            r_hap = clamp(r_hap + gauss(0.018, 0.06))
            if roll(0.24):
                rel = "married_o"
                r_hap = clamp(r_hap + 0.10)
                evs.append(f"Married new partner  (age {age})")
            elif roll(0.18):
                rel = "single"
                r_hap = clamp(r_hap - 0.10)

        elif rel == "married_o":
            r_hap = clamp(r_hap + gauss(0.005, 0.052))
            p_div2 = max(0.008, 0.038 - (r_hap - 0.5) * 0.022)
            if roll(p_div2):
                rel = "single"
                r_hap = clamp(r_hap - 0.32)
                net_worth *= gauss(0.71, 0.10, 0.44, 0.90)
                evs.append(f"Second marriage ended  (age {age})")
            else:
                if children < 3 and age < 46:
                    if roll(max(0.0, 0.14 - children * 0.05)):
                        children += 1
                        evs.append(f"Child #{children} born  (age {age})")

        elif rel == "single":
            r_hap = clamp(r_hap + gauss(0.014, 0.05))
            if roll(0.20):
                rel = "dating_o"
                evs.append(f"New relationship begins  (age {age})")

        # Gentle contentment rise in later years
        if age > 60:
            r_hap = clamp(r_hap + gauss(0.010, 0.018))

        child_bonus = min(children * 0.07, 0.20)
        stability   = (0.10 if "married" in rel
                       else -0.05 if rel in ("split_m", "single") else 0.0)
        romantic_score = clamp(r_hap * 0.68 + child_bonus + stability)

        # ────────────────────────────────── INTELLECTUAL ──────────

        # Mandarin progression (continuous HSK 1→6)
        if mandarin < 6.0:
            base_g = gauss(0.53, 0.12, 0.05)
            if in_asia:     base_g += gauss(0.45, 0.10, 0.0)
            if mandarin > 4: base_g *= 0.55   # plateau resistance near HSK5-6
            prev_mandarin = mandarin
            mandarin = min(6.0, mandarin + base_g)

            for lvl, lbl in [(2, "HSK 2"), (3, "HSK 3"), (4, "HSK 4"),
                             (5, "HSK 5"), (6, "HSK 6")]:
                if prev_mandarin < lvl <= mandarin:
                    evs.append(f"Achieved {lbl}  (age {age})")
                    if lvl >= 4:
                        income *= gauss(1.07, 0.03, 1.02, 1.16)
        else:
            prev_mandarin = mandarin

        # AI skill
        field_mult = max(0.55, 1.55 - 0.024 * yr)   # field normalises over time
        ai_g = gauss(0.068 * field_mult, 0.032, 0.0)

        # Possible AI company founding
        if ai_skill > 0.67 and not ai_co and roll(0.10 + (0.08 if mandarin > 4 else 0)):
            ai_co = True
            ai_co_bad = 0
            income_before = income
            income *= gauss(0.58, 0.22, 0.15, 0.92)   # salary cut while building
            evs.append(f"Founded AI company  (age {age})")

        if ai_co:
            co_ret = gauss(1.20, 0.55, 0.05)
            income *= co_ret
            if co_ret > 2.1:
                evs.append(f"AI company breakout year  (×{co_ret:.1f})  (age {age})")
                ai_co_bad = 0
            elif co_ret < 0.38:
                ai_co_bad += 1
                if ai_co_bad >= 2:
                    ai_co = False
                    ai_co_bad = 0
                    income = PROFILE["income"] * (1 + yr * 0.046)   # reset to career track
                    evs.append(f"AI venture wound down  (age {age})")
            else:
                ai_co_bad = max(0, ai_co_bad - 1)

        ai_skill = clamp(ai_skill + ai_g)

        # Asia relocation (Mandarin + AI career pull)
        if not in_asia and mandarin > 3.5 and roll(0.09 + (0.09 if ai_skill > 0.60 else 0)):
            in_asia = True
            income  *= gauss(1.24, 0.10, 1.05, 1.55)
            evs.append(f"Relocated to Asia (SG / HK / TW)  (age {age})")

        # General knowledge breadth
        knowledge = clamp(knowledge + gauss(0.028, 0.013, 0.0))

        man_norm = (mandarin - 1.0) / 5.0
        intellectual_score = clamp(
            0.38 * ai_skill +
            0.37 * man_norm +
            0.25 * knowledge
        )

        # ────────────────────────────────── FINANCIAL ─────────────

        if not ai_co:
            base_raise = gauss(0.045, 0.030, -0.06, 0.18)
            ai_premium = max(0.0, (ai_skill - 0.50) * 0.14)
            income *= (1 + base_raise + ai_premium)

        income = max(18_000.0, income)

        annual_sav = max(0.0, income - expenses) * sr
        mkt_ret    = gauss(0.070, 0.18, -0.55, 0.72)

        # Tail risks
        if roll(0.012):
            shock = gauss(0.87, 0.09, 0.55, 0.99)
            net_worth *= shock
            evs.append(f"Health / crisis setback  (age {age})")

        net_worth = net_worth * (1.0 + mkt_ret) + annual_sav
        passive   = max(0.0, net_worth * 0.035) if net_worth > 80_000 else 0.0

        if not fin_free and passive >= expenses * 0.90:
            fin_free = True
            evs.append(f"Achieved financial freedom  (age {age})")

        expenses *= gauss(1.024, 0.010, 1.005, 1.046)

        nw_score  = clamp(np.log10(max(1.0, net_worth)) / 7.3)  # £20M → ≈1.0
        fin_score = clamp(
            0.50 * nw_score +
            0.30 * clamp(income / 250_000) +
            0.20 * clamp(passive / max(expenses, 1))
        )

        # ── Record year ──────────────────────────────────────────
        rom_arr[yr] = romantic_score
        int_arr[yr] = intellectual_score
        fin_arr[yr] = fin_score
        nw_arr[yr]  = net_worth
        inc_arr[yr] = income
        man_arr[yr] = mandarin
        ais_arr[yr] = ai_skill
        rel_arr[yr] = rel
        kid_arr[yr] = children
        ev_arr[yr]  = evs

    composite = (
        0.35 * float(np.mean(rom_arr)) +
        0.35 * float(np.mean(int_arr)) +
        0.30 * float(np.mean(fin_arr))
    )

    return {
        "romantic":       rom_arr,
        "intellectual":   int_arr,
        "financial":      fin_arr,
        "net_worth":      nw_arr,
        "income":         inc_arr,
        "mandarin":       man_arr,
        "ai_skill":       ais_arr,
        "rel_status":     rel_arr,
        "children":       kid_arr,
        "events":         ev_arr,
        "score":          composite,
        "final_nw":       float(net_worth),
        "final_rel":      rel,
        "final_children": int(children),
        "final_mandarin": float(mandarin),
        "final_ai":       float(ai_skill),
        "fin_free":       fin_free,
        "in_asia":        in_asia,
    }


# ──────────────────────────────────────────────────────────────────────────────
#  RUN ALL SIMULATIONS
# ──────────────────────────────────────────────────────────────────────────────

def run_simulations() -> list:
    results = []
    print(f"\n  Running {N_SIMS:,} Monte Carlo simulations over {YEARS} years…")
    t0 = time.time()
    for i in range(N_SIMS):
        results.append(simulate_one())
        if (i + 1) % 1000 == 0:
            pct = (i + 1) / N_SIMS * 100
            bar = "#" * int(pct / 5) + "." * (20 - int(pct / 5))
            print(f"  [{bar}] {pct:.0f}%  ({i+1:,}/{N_SIMS:,})", end="\r")
    elapsed = time.time() - t0
    print(f"  [####################] 100%  — {N_SIMS:,} simulations in {elapsed:.1f}s")
    return results


def extract_scenarios(results: list) -> dict:
    """Return 6 representative simulations keyed by label."""
    scores = np.array([r["score"] for r in results])
    idx    = np.argsort(scores)

    def at_pct(p):
        """Return the simulation closest to percentile p."""
        target_i = int(p / 100 * (N_SIMS - 1))
        return results[idx[target_i]]

    return {
        "WORST 1%":    at_pct(0.5),
        "AVERAGE  I":  at_pct(22),
        "AVERAGE II":  at_pct(42),
        "AVERAGE III": at_pct(62),
        "AVERAGE IV":  at_pct(78),
        "BEST 1%":     at_pct(99.5),
    }


# ──────────────────────────────────────────────────────────────────────────────
#  NARRATIVE SUMMARY
# ──────────────────────────────────────────────────────────────────────────────

REL_LABELS = {
    "dating":    "Still dating Mădălina",
    "engaged":   "Engaged to Mădălina",
    "married_m": "Married to Mădălina",
    "split_m":   "Separated from Mădălina",
    "dating_o":  "In a new relationship",
    "married_o": "Remarried",
    "single":    "Single",
}

HSK_LABELS = {1: "HSK 1", 2: "HSK 2", 3: "HSK 3", 4: "HSK 4", 5: "HSK 5", 6: "HSK 6"}

def hsk_label(v):
    level = int(min(6, max(1, v)))
    partial = v - level
    if partial > 0.75 and level < 6:
        return f"HSK {level}–{level+1}"
    return HSK_LABELS[level]

def collect_notable_events(sim, max_events=12):
    """Collect a curated list of life-shaping events across the 50 years."""
    keywords = [
        "Proposed", "Married", "Divorced", "engagement ended", "split",
        "Child #", "HSK", "Founded", "Relocated", "financial freedom",
        "breakout", "wound down", "Health", "Beautiful chapter",
    ]
    out = []
    for yr, evs in enumerate(sim["events"]):
        for e in evs:
            if any(k.lower() in e.lower() for k in keywords):
                out.append(e.strip())
    # Deduplicate while preserving order
    seen, unique = set(), []
    for e in out:
        if e not in seen:
            seen.add(e)
            unique.append(e)
    return unique[:max_events]

def scenario_summary(label, sim, scores_array) -> str:
    age_final    = PROFILE["age_now"] + YEARS
    rel_final    = REL_LABELS.get(sim["final_rel"], sim["final_rel"])
    children     = sim["final_children"]
    mandarin_f   = sim["final_mandarin"]
    ai_f         = sim["final_ai"]
    nw_f         = sim["final_nw"]
    ff_label     = "Yes" if sim["fin_free"] else "No"
    asia_label   = "Yes" if sim["in_asia"] else "No"
    pct_rank     = int(np.searchsorted(np.sort(scores_array), sim["score"]) / len(scores_array) * 100)

    rom_mean = float(np.mean(sim["romantic"])) * 100
    int_mean = float(np.mean(sim["intellectual"])) * 100
    fin_mean = float(np.mean(sim["financial"])) * 100
    composite = sim["score"] * 100

    events = collect_notable_events(sim)

    lines = []
    w = 72
    lines.append("=" * w)
    lines.append(f"  SCENARIO: {label}  (composite score {composite:.0f}/100 · ~{pct_rank}th pct)")
    lines.append("=" * w)
    lines.append(f"  Snapshot at age {age_final}")
    lines.append("")
    lines.append("  ROMANTIC")
    lines.append(f"    Status      : {rel_final}")
    lines.append(f"    Children    : {children}")
    lines.append(f"    Avg score   : {rom_mean:.0f}/100")
    lines.append("")
    lines.append("  INTELLECTUAL")
    lines.append(f"    Mandarin    : {hsk_label(mandarin_f)}  (final: {mandarin_f:.2f}/6)")
    lines.append(f"    AI skill    : {ai_f:.0%}")
    lines.append(f"    Relocated   : {asia_label}")
    lines.append(f"    Avg score   : {int_mean:.0f}/100")
    lines.append("")
    lines.append("  FINANCIAL")
    lines.append(f"    Net worth   : {fmt_currency(nw_f)}")
    lines.append(f"    Income      : {fmt_currency(sim['income'][-1])} / yr")
    lines.append(f"    Fin. free   : {ff_label}")
    lines.append(f"    Avg score   : {fin_mean:.0f}/100")
    lines.append("")
    lines.append("  KEY LIFE EVENTS")
    for e in events:
        wrapped = textwrap.wrap(f"    • {e}", width=w - 2)
        lines.extend(wrapped)
    if not events:
        lines.append("    (no standout events recorded)")
    lines.append("")

    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────────────────────
#  VISUALISATION
# ──────────────────────────────────────────────────────────────────────────────

SCENARIO_STYLE = {
    "WORST 1%":    {"color": "#C0392B", "lw": 2.2, "ls": "-",  "zorder": 10},
    "AVERAGE  I":  {"color": "#5D6D7E", "lw": 1.6, "ls": "--", "zorder": 6},
    "AVERAGE II":  {"color": "#2E86C1", "lw": 1.6, "ls": "--", "zorder": 7},
    "AVERAGE III": {"color": "#1ABC9C", "lw": 1.6, "ls": "--", "zorder": 8},
    "AVERAGE IV":  {"color": "#8E44AD", "lw": 1.6, "ls": "--", "zorder": 9},
    "BEST 1%":     {"color": "#27AE60", "lw": 2.2, "ls": "-",  "zorder": 11},
}

DIM_META = [
    ("romantic",     "Romantic Score",     "Relationship happiness, stability & family"),
    ("intellectual", "Intellectual Score",  "Mandarin · AI expertise · knowledge breadth"),
    ("financial",    "Financial Score",     "Net worth · income · financial freedom"),
]


def plot_scenarios(scenarios: dict, all_results: list, out_path="life_simulator_chart.png"):
    ages = np.arange(PROFILE["age_now"] + 1, PROFILE["age_now"] + YEARS + 1)

    # Percentile bands from all simulations
    all_rom = np.array([r["romantic"]     for r in all_results])
    all_int = np.array([r["intellectual"] for r in all_results])
    all_fin = np.array([r["financial"]    for r in all_results])
    bands   = [all_rom, all_int, all_fin]

    fig = plt.figure(figsize=(14, 13), facecolor="#0D1117")
    fig.patch.set_facecolor("#0D1117")

    gs = gridspec.GridSpec(
        4, 1,
        hspace=0.45,
        height_ratios=[1, 1, 1, 0.35],
        top=0.93, bottom=0.04,
        left=0.07, right=0.97,
    )

    ax_title = fig.add_subplot(gs[3])
    ax_title.axis("off")

    axes = []
    for row, (key, title, subtitle) in enumerate(DIM_META):
        ax = fig.add_subplot(gs[row])
        ax.set_facecolor("#161B22")
        ax.tick_params(colors="#8B949E", labelsize=8)
        ax.spines[:].set_color("#30363D")
        ax.set_xlim(ages[0], ages[-1])
        ax.set_ylim(-0.02, 1.05)
        ax.set_ylabel(title, color="#C9D1D9", fontsize=9, fontweight="bold", labelpad=6)
        ax.set_xlabel("Age", color="#8B949E", fontsize=8)

        # P5–P95 confidence band
        band = bands[row]
        p5   = np.percentile(band, 5,  axis=0)
        p95  = np.percentile(band, 95, axis=0)
        p25  = np.percentile(band, 25, axis=0)
        p75  = np.percentile(band, 75, axis=0)
        ax.fill_between(ages, p5, p95, color="#21262D", alpha=0.8, label="_band_outer")
        ax.fill_between(ages, p25, p75, color="#2D333B", alpha=0.8, label="_band_inner")

        ax.text(0.01, 0.93, subtitle, transform=ax.transAxes,
                color="#6E7681", fontsize=7.5, va="top")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax.grid(axis="y", color="#21262D", linewidth=0.6, alpha=0.9)

        # Plot each scenario
        for label, sim in scenarios.items():
            st = SCENARIO_STYLE[label]
            arr = sim[key]
            ax.plot(ages, arr,
                    color=st["color"], lw=st["lw"], ls=st["ls"], zorder=st["zorder"],
                    label=label, alpha=0.95)

        axes.append(ax)

    # Shared legend
    legend_elements = []
    for label, st in SCENARIO_STYLE.items():
        legend_elements.append(
            Line2D([0], [0], color=st["color"], lw=st["lw"], ls=st["ls"], label=label)
        )
    legend_elements += [
        Line2D([0], [0], color="#21262D", lw=8, label="P5–P95 range"),
        Line2D([0], [0], color="#2D333B", lw=8, label="P25–P75 range"),
    ]

    fig.legend(
        handles=legend_elements, loc="lower center", ncol=4,
        facecolor="#161B22", edgecolor="#30363D",
        labelcolor="#C9D1D9", fontsize=8.5,
        bbox_to_anchor=(0.5, 0.01), framealpha=1.0,
    )

    fig.suptitle(
        f"Life Monte Carlo Simulator — Alex · 50-Year Trajectory  "
        f"({N_SIMS:,} simulations)",
        color="#E6EDF3", fontsize=13, fontweight="bold", y=0.97,
    )

    plt.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"\n  Chart saved → {out_path}")


# ──────────────────────────────────────────────────────────────────────────────
#  NET WORTH PROJECTION CHART
# ──────────────────────────────────────────────────────────────────────────────

def plot_networth(scenarios: dict, all_results: list, out_path="life_simulator_networth.png"):
    ages   = np.arange(PROFILE["age_now"] + 1, PROFILE["age_now"] + YEARS + 1)
    all_nw = np.log10(np.clip(np.array([r["net_worth"] for r in all_results]), 1, None))

    fig, ax = plt.subplots(figsize=(13, 5), facecolor="#0D1117")
    ax.set_facecolor("#161B22")
    ax.tick_params(colors="#8B949E", labelsize=8)
    ax.spines[:].set_color("#30363D")

    p5,  p95 = np.percentile(all_nw, 5,  axis=0), np.percentile(all_nw, 95, axis=0)
    p25, p75 = np.percentile(all_nw, 25, axis=0), np.percentile(all_nw, 75, axis=0)
    ax.fill_between(ages, p5, p95, color="#21262D", alpha=0.8)
    ax.fill_between(ages, p25, p75, color="#2D333B", alpha=0.8)

    for label, sim in scenarios.items():
        st = SCENARIO_STYLE[label]
        nw_log = np.log10(np.clip(sim["net_worth"], 1, None))
        ax.plot(ages, nw_log, color=st["color"], lw=st["lw"], ls=st["ls"],
                zorder=st["zorder"], label=label, alpha=0.95)

    yticks = [4, 5, 6, 7]
    ax.set_yticks(yticks)
    ax.set_yticklabels(["£10k", "£100k", "£1M", "£10M"], color="#8B949E", fontsize=8)
    ax.set_xlabel("Age", color="#8B949E", fontsize=9)
    ax.set_ylabel("Net Worth (log scale)", color="#C9D1D9", fontsize=9, fontweight="bold")
    ax.set_xlim(ages[0], ages[-1])
    ax.grid(axis="y", color="#21262D", linewidth=0.6, alpha=0.9)
    ax.set_title("Net Worth Trajectory", color="#E6EDF3", fontsize=11, fontweight="bold")

    legend_elements = [
        Line2D([0], [0], color=SCENARIO_STYLE[l]["color"],
               lw=SCENARIO_STYLE[l]["lw"], ls=SCENARIO_STYLE[l]["ls"], label=l)
        for l in scenarios
    ]
    ax.legend(handles=legend_elements, facecolor="#161B22", edgecolor="#30363D",
              labelcolor="#C9D1D9", fontsize=8, loc="upper left")

    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"  Chart saved → {out_path}")


# ──────────────────────────────────────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────────────────────────────────────

SCENARIO_TITLES = {
    "WORST 1%":    "The Storm Years",
    "AVERAGE  I":  "The Slow Climb",
    "AVERAGE II":  "The Steady Path",
    "AVERAGE III": "The Grower",
    "AVERAGE IV":  "The Flourishing",
    "BEST 1%":     "The Convergence",
}

def main():
    print("\n" + "=" * 72)
    print("  LIFE MONTE CARLO SIMULATOR")
    print(f"  {PROFILE['name']} · Age {PROFILE['age_now']} → {PROFILE['age_now'] + YEARS}")
    print(f"  Romantic · Intellectual · Financial")
    print("=" * 72)
    print(f"\n  Starting state:")
    print(f"    Partner      : {PROFILE['partner']} (long-distance, stable)")
    print(f"    Mandarin     : HSK 1 (momentum building)")
    print(f"    AI expertise : {PROFILE['ai_expertise']:.0%} (agentic workflows, active learner)")
    print(f"    Income       : {fmt_currency(PROFILE['income'])} / yr")
    print(f"    Net worth    : {fmt_currency(PROFILE['net_worth'])}")

    results   = run_simulations()
    scenarios = extract_scenarios(results)
    scores    = np.array([r["score"] for r in results])

    print("\n" + "=" * 72)
    print("  SCENARIO SUMMARIES")
    print("=" * 72)

    event_log_lines = []

    for label, sim in scenarios.items():
        title = SCENARIO_TITLES.get(label, label)
        print(f"\n  {label} — \"{title}\"")
        summary = scenario_summary(label, sim, scores)
        print(summary)
        event_log_lines.append(f"{label} — \"{title}\"")
        event_log_lines.append(summary)
        event_log_lines.append("")

    # ── Aggregate statistics ──────────────────────────────────────────────────
    print("=" * 72)
    print("  AGGREGATE STATISTICS  (all 12,000 simulations)")
    print("=" * 72)

    final_nw  = np.array([r["final_nw"]       for r in results])
    final_man = np.array([r["final_mandarin"]  for r in results])
    final_ai  = np.array([r["final_ai"]        for r in results])
    fin_free  = np.array([r["fin_free"]        for r in results])
    in_asia   = np.array([r["in_asia"]         for r in results])
    married_m = np.array([r["final_rel"] == "married_m" for r in results])
    married_o = np.array([r["final_rel"] == "married_o" for r in results])
    children  = np.array([r["final_children"]  for r in results])

    print(f"\n  Romantic")
    print(f"    P(married to Mădălina at end)  : {married_m.mean():.1%}")
    print(f"    P(remarried after)             : {married_o.mean():.1%}")
    print(f"    Avg children                   : {children.mean():.1f}")

    print(f"\n  Intellectual")
    print(f"    Avg final Mandarin             : {final_man.mean():.2f} / 6.0  "
          f"({hsk_label(final_man.mean())})")
    print(f"    P(reach HSK 5+)                : {(final_man >= 5).mean():.1%}")
    print(f"    P(reach HSK 6)                 : {(final_man >= 6).mean():.1%}")
    print(f"    Avg final AI expertise         : {final_ai.mean():.0%}")
    print(f"    P(relocate to Asia)            : {in_asia.mean():.1%}")

    print(f"\n  Financial")
    print(f"    Median net worth at age {PROFILE['age_now']+YEARS}      : "
          f"{fmt_currency(float(np.median(final_nw)))}")
    print(f"    P90 net worth                  : {fmt_currency(float(np.percentile(final_nw, 90)))}")
    print(f"    P10 net worth                  : {fmt_currency(float(np.percentile(final_nw, 10)))}")
    print(f"    P(achieve financial freedom)   : {fin_free.mean():.1%}")
    print()

    # ── Charts ────────────────────────────────────────────────────────────────
    plot_scenarios(scenarios, results, "life_simulator_chart.png")
    plot_networth(scenarios, results,  "life_simulator_networth.png")

    # ── Event log file ────────────────────────────────────────────────────────
    with open("life_simulator_events.txt", "w") as f:
        f.write("Life Monte Carlo Simulator — Full Event Log\n")
        f.write(f"Alex · Age {PROFILE['age_now']} → {PROFILE['age_now']+YEARS}\n\n")
        for line in event_log_lines:
            f.write(line + "\n")
    print("  Event log saved → life_simulator_events.txt")
    print("\n  Done.\n")


if __name__ == "__main__":
    main()
