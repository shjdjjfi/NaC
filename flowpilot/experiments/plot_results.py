from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
SUMMARY = RESULTS / "summary.csv"


def rows() -> list[dict[str, str]]:
    if not SUMMARY.exists():
        raise SystemExit("results/summary.csv not found; run python -m flowpilot.experiments.run_poster_experiments first")
    with SUMMARY.open() as fh:
        return list(csv.DictReader(fh))


def normal_rows(data):
    return [r for r in data if r["condition"] == "normal"]


def main() -> None:
    data = rows()
    RESULTS.mkdir(exist_ok=True)

    nr = normal_rows(data)
    plt.figure(figsize=(7, 5))
    for r in nr:
        plt.scatter(float(r["dollar_cost_per_1k_requests"]), float(r["p95_latency_ms"]))
        plt.annotate(r["policy"], (float(r["dollar_cost_per_1k_requests"]), float(r["p95_latency_ms"])), fontsize=8)
    plt.xlabel("Dollar cost per 1k requests")
    plt.ylabel("p95 latency (ms)")
    plt.title("Cost/latency frontier (normal)")
    plt.tight_layout()
    plt.savefig(RESULTS / "cost_latency_frontier.png", dpi=160)
    plt.close()

    policies = [r["policy"] for r in nr]
    x = range(len(policies))
    plt.figure(figsize=(9, 5))
    plt.bar([i - 0.2 for i in x], [float(r["avg_quality_score"]) for r in nr], width=0.2, label="quality")
    plt.bar(x, [float(r["success_rate"]) for r in nr], width=0.2, label="success")
    plt.bar([i + 0.2 for i in x], [float(r["slo_met_rate"]) for r in nr], width=0.2, label="SLO met")
    plt.xticks(list(x), policies, rotation=30, ha="right")
    plt.ylim(0, 1.05)
    plt.ylabel("Rate / score")
    plt.title("Policy summary (normal)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(RESULTS / "policy_summary_bar.png", dpi=160)
    plt.close()

    fr = [r for r in data if r["condition"] == "provider_fault"]
    width = 0.35
    x = range(len(policies))
    normal_success = {r["policy"]: float(r["success_rate"]) for r in nr}
    fault_success = {r["policy"]: float(r["success_rate"]) for r in fr}
    plt.figure(figsize=(9, 5))
    plt.bar([i - width/2 for i in x], [normal_success[p] for p in policies], width=width, label="normal")
    plt.bar([i + width/2 for i in x], [fault_success[p] for p in policies], width=width, label="provider fault")
    plt.xticks(list(x), policies, rotation=30, ha="right")
    plt.ylim(0, 1.05)
    plt.ylabel("Success rate")
    plt.title("Robustness under gpt-strong fault")
    plt.legend()
    plt.tight_layout()
    plt.savefig(RESULTS / "fault_robustness.png", dpi=160)
    plt.close()
    print("wrote poster figures to results/")


if __name__ == "__main__":
    main()
