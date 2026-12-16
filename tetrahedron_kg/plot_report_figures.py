#!/usr/bin/env python3
"""Generate publication-quality report figures for docs/tetrahedron_kg_report.md."""

from __future__ import annotations

from collections import Counter
import gzip
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = REPO_ROOT / "tetrahedron_kg" / "results"
FIG_DIR = REPO_ROOT / "docs" / "figures"

# v1 BFS baseline mean scores (from initial benchmark run before IDF + multi-hop upgrade)
V1_LLM_KG_SCORES = {
    "quantitative_accuracy": 3.267,
    "experimental_actionability": 2.500,
    "multihop_faithfulness": 2.433,
    "provenance_no_hallucination": 3.833,
    "abstention_transfer": 4.467,
}


def _load_consolidated_kg() -> dict:
    gz_path = RESULTS_DIR / "consolidated_kg" / "kg_nodes_edges.json.gz"
    if gz_path.is_file():
        with gzip.open(gz_path, "rt", encoding="utf-8") as f:
            return json.load(f)
    raw_path = REPO_ROOT / "tetrahedron_kg" / "output" / "consolidated_kg" / "kg_nodes_edges.json"
    return json.loads(raw_path.read_text(encoding="utf-8"))


def plot_benchmark_metrics(bench: dict, out_path: Path) -> None:
    metrics = [
        ("quantitative_accuracy", "Quantitative\nAccuracy"),
        ("experimental_actionability", "Experimental\nActionability"),
        ("multihop_faithfulness", "Multi-Hop\nFaithfulness"),
        ("provenance_no_hallucination", "Provenance /\nNo Hallucination"),
        ("abstention_transfer", "Abstention &\nTransfer"),
    ]
    x = np.arange(len(metrics))
    w = 0.26

    llm_only = [bench["mean_metrics"]["llm_only"][k] for k, _ in metrics]
    kg_v1 = [V1_LLM_KG_SCORES[k] for k, _ in metrics]
    kg_v2 = [bench["mean_metrics"]["llm_kg"][k] for k, _ in metrics]

    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=200)
    b1 = ax.bar(x - w, llm_only, width=w, label="LLM-only (Claude Haiku 5.5)", color="#94a3b8", edgecolor="#475569")
    b2 = ax.bar(x, kg_v1, width=w, label="LLM + KG (v1 Unranked BFS)", color="#93c5fd", edgecolor="#2563eb")
    b3 = ax.bar(x + w, kg_v2, width=w, label="LLM + KG (v2 IDF + Multi-Hop)", color="#2563eb", edgecolor="#1e3a8a")

    for bars, fw in ((b1, "normal"), (b2, "normal"), (b3, "bold")):
        for bar in bars:
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                h + 0.06,
                f"{h:.2f}",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight=fw,
                color="#0f172a",
            )

    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in metrics], fontsize=9.5)
    ax.set_ylim(0, 5.45)
    ax.set_ylabel("Mean Judge Score (1–5 scale)", fontsize=10, fontweight="bold")
    ax.set_title(
        "2-Arm Blinded Benchmark (30 Questions, Claude Sonnet 5.5 Judge): LLM-only vs. LLM + KG",
        fontsize=11.5,
        fontweight="bold",
        pad=12,
    )
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="white", edgecolor="#e2e8f0", loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def plot_wins_by_tier_and_category(bench: dict, out_path: Path) -> None:
    judgments = bench["judgments"]

    tier_order = [
        ("in_graph", "In-Graph (15 Qs)"),
        ("tier_1_in_distribution", "Holdout Tier 1: In-Dist (6 Qs)"),
        ("tier_2_unseen_alloy_same_family", "Holdout Tier 2: Unseen Alloy (5 Qs)"),
        ("tier_3_out_of_family", "Holdout Tier 3: Out-of-Family (4 Qs)"),
    ]
    cat_order = [
        ("experimental_protocol", "Experimental Protocol"),
        ("multihop_pspp", "Multi-Hop PSPP"),
        ("cross_paper_synthesis", "Cross-Paper Synthesis"),
        ("mechanistic_why", "Mechanistic Why"),
        ("evidence_verification", "Evidence Verification"),
        ("abstention_control", "Abstention (Tier 3)"),
        ("unanswerable_control", "Unanswerable Control"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.6), dpi=200)

    def _draw_stacked(ax, groups, key_name, title):
        labels = []
        kg_wins = []
        llm_wins = []
        for k, lbl in groups:
            sub = [j for j in judgments if j[key_name] == k]
            labels.append(lbl)
            kg_wins.append(sum(1 for j in sub if j["preferred_arm"] == "llm_kg"))
            llm_wins.append(sum(1 for j in sub if j["preferred_arm"] == "llm_only"))

        y = np.arange(len(groups))
        ax.barh(y, kg_wins, color="#2563eb", label="LLM + KG Win")
        ax.barh(y, llm_wins, left=kg_wins, color="#cbd5e1", edgecolor="#64748b", label="LLM-only Win")

        for i, (kw, lw) in enumerate(zip(kg_wins, llm_wins)):
            tot = kw + lw
            ax.text(
                tot + 0.25,
                i,
                f"{kw}/{tot} ({kw / max(1, tot) * 100:.0f}%)",
                va="center",
                ha="left",
                fontsize=8.5,
                fontweight="bold",
                color="#0f172a",
            )
        ax.set_yticks(y)
        ax.set_yticklabels(labels, fontsize=9)
        ax.invert_yaxis()
        ax.set_xlim(0, max(kw + lw for kw, lw in zip(kg_wins, llm_wins)) + 3.8)
        ax.set_xlabel("Number of Questions", fontsize=9.5, fontweight="bold")
        ax.set_title(title, fontsize=10.5, fontweight="bold", pad=8)
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    _draw_stacked(ax1, tier_order, "tier", "(a) Pairwise Wins by Evaluation Tier")
    _draw_stacked(ax2, cat_order, "category", "(b) Pairwise Wins by Question Category")
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#e2e8f0", fontsize=8.5)
    fig.suptitle("Overall Pairwise Win Rate: LLM + KG 27/30 (90.0%) vs. LLM-only 3/30 (10.0%)", fontsize=12, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_kg_overview(kg: dict, out_path: Path) -> None:
    type_counts = Counter(n["type"] for n in kg["nodes"])
    types_sorted = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)

    palette = {
        "Structure": "#7c3aed",
        "Characterization": "#475569",
        "Mechanism": "#db2777",
        "Processing": "#d97706",
        "Material": "#2563eb",
        "Property": "#059669",
        "Performance": "#0891b2",
    }

    top_hubs = sorted(
        kg["nodes"],
        key=lambda n: (len(n.get("papers", [])), sum(1 for e in [] )),
        reverse=True,
    )[:12]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.7), dpi=200)

    # Panel A: Node types
    t_labels = [t for t, _ in types_sorted]
    t_vals = [v for _, v in types_sorted]
    t_cols = [palette.get(t, "#64748b") for t in t_labels]
    y1 = np.arange(len(t_labels))
    ax1.barh(y1, t_vals, color=t_cols)
    for i, v in enumerate(t_vals):
        ax1.text(v + 45, i, f"{v:,}", va="center", ha="left", fontsize=8.5, fontweight="bold")
    ax1.set_yticks(y1)
    ax1.set_yticklabels(t_labels, fontsize=9.5)
    ax1.invert_yaxis()
    ax1.set_xlim(0, max(t_vals) * 1.18)
    ax1.set_xlabel("Node Count", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Nodes by Materials Tetrahedron Type", fontsize=10.5, fontweight="bold")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel B: Top 12 cross-paper hubs
    h_labels = [f"{n['label']} [{n['type'][:4]}]" for n in top_hubs]
    h_vals = [len(n.get("papers", [])) for n in top_hubs]
    h_cols = [palette.get(n["type"], "#64748b") for n in top_hubs]
    y2 = np.arange(len(h_labels))
    ax2.barh(y2, h_vals, color=h_cols)
    for i, v in enumerate(h_vals):
        ax2.text(v + 0.6, i, f"{v} papers", va="center", ha="left", fontsize=8.5, fontweight="bold")
    ax2.set_yticks(y2)
    ax2.set_yticklabels(h_labels, fontsize=8.8)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(h_vals) * 1.24)
    ax2.set_xlabel("Unique Supporting Papers", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) Top 12 Cross-Paper Hub Concepts", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    stats = kg["stats"]
    fig.suptitle(
        f"Consolidated 142-Paper Materials Tetrahedron KG: {stats['num_nodes']:,} Nodes · {stats['num_edges']:,} Edges",
        fontsize=12,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_sonnet_vs_haikukg(sonnet_bench: dict, out_path: Path) -> None:
    metrics = [
        ("quantitative_accuracy", "Quantitative\nAccuracy"),
        ("experimental_actionability", "Experimental\nActionability"),
        ("multihop_faithfulness", "Multi-Hop\nFaithfulness"),
        ("provenance_no_hallucination", "Provenance /\nNo Hallucination"),
        ("abstention_transfer", "Abstention &\nTransfer"),
    ]
    x = np.arange(len(metrics))
    w = 0.34

    llm_only = [sonnet_bench["mean_metrics"]["llm_only"][k] for k, _ in metrics]
    kg_haiku = [sonnet_bench["mean_metrics"]["llm_kg"][k] for k, _ in metrics]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.7), dpi=200)

    b1 = ax1.bar(x - w / 2, llm_only, width=w, label="LLM-only (Sonnet 5.5)", color="#cbd5e1", edgecolor="#475569")
    b2 = ax1.bar(x + w / 2, kg_haiku, width=w, label="LLM + KG (Haiku 5.5)", color="#2563eb", edgecolor="#1e3a8a")
    for bars, fw in ((b1, "normal"), (b2, "bold")):
        for bar in bars:
            h = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2.0,
                h + 0.06,
                f"{h:.2f}",
                ha="center",
                va="bottom",
                fontsize=8.2,
                fontweight=fw,
                color="#0f172a",
            )
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in metrics], fontsize=8.8)
    ax1.set_ylim(0, 5.4)
    ax1.set_ylabel("Mean Opus 5.5 Judge Score (1–5)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Mean Scores: Sonnet 5.5 Only vs. Haiku 5.5 + KG", fontsize=10.5, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=True, facecolor="white", edgecolor="#e2e8f0", loc="upper left", fontsize=8.5)

    judgments = sonnet_bench["judgments"]
    tier_order = [
        ("in_graph", "In-Graph (15 Qs)"),
        ("tier_1_in_distribution", "Holdout Tier 1: In-Dist (6 Qs)"),
        ("tier_2_unseen_alloy_same_family", "Holdout Tier 2: Unseen Alloy (5 Qs)"),
        ("tier_3_out_of_family", "Holdout Tier 3: Out-of-Family (4 Qs)"),
    ]
    labels, kg_wins, llm_wins = [], [], []
    for k, lbl in tier_order:
        sub = [j for j in judgments if j["tier"] == k]
        labels.append(lbl)
        kg_wins.append(sum(1 for j in sub if j["preferred_arm"] == "llm_kg"))
        llm_wins.append(sum(1 for j in sub if j["preferred_arm"] == "llm_only"))

    y = np.arange(len(tier_order))
    ax2.barh(y, kg_wins, color="#2563eb", label="Haiku 5.5 + KG Win")
    ax2.barh(y, llm_wins, left=kg_wins, color="#cbd5e1", edgecolor="#64748b", label="Sonnet 5.5 Only Win")
    for i, (kw, lw) in enumerate(zip(kg_wins, llm_wins)):
        tot = kw + lw
        ax2.text(
            tot + 0.25,
            i,
            f"{kw}/{tot} ({kw / max(1, tot) * 100:.0f}%)",
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
            color="#0f172a",
        )
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels, fontsize=9)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 19.5)
    ax2.set_xlabel("Number of Questions", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) Pairwise Wins by Tier (Overall: 18/30 Haiku+KG)", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#e2e8f0", fontsize=8.5)

    fig.suptitle(
        "Stronger-Baseline Ablation (Claude Opus 5.5 Judge): Sonnet 5.5 (20× Cost) vs. Haiku 5.5 + KG",
        fontsize=11.8,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    bench = json.loads((RESULTS_DIR / "benchmark" / "auto_judge_summary.json").read_text(encoding="utf-8"))
    kg = _load_consolidated_kg()

    plot_benchmark_metrics(bench, FIG_DIR / "benchmark_metrics.png")
    plot_wins_by_tier_and_category(bench, FIG_DIR / "benchmark_wins_by_tier.png")
    plot_kg_overview(kg, FIG_DIR / "kg_overview.png")

    sonnet_path = RESULTS_DIR / "benchmark_sonnet_vs_haikukg" / "auto_judge_summary.json"
    if sonnet_path.is_file():
        sonnet_bench = json.loads(sonnet_path.read_text(encoding="utf-8"))
        plot_sonnet_vs_haikukg(sonnet_bench, FIG_DIR / "benchmark_sonnet_vs_haikukg.png")

    print("Generated figures in", FIG_DIR)


if __name__ == "__main__":
    main()
