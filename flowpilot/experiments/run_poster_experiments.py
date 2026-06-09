from __future__ import annotations

from pathlib import Path

from flowpilot.fault_injection import FaultInjector, FaultRule
from flowpilot.flowpilot import FlowPilotGateway
from flowpilot.policies import ALL_POLICIES
from flowpilot.replay.evaluator import aggregate, write_summary, write_traces
from flowpilot.replay.runner import ReplayRunner, load_workload

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results"
WORKLOADS = [
    ROOT / "data" / "workloads" / "mini_deep_research.jsonl",
    ROOT / "data" / "workloads" / "mini_rag.jsonl",
    ROOT / "data" / "workloads" / "mini_ci_triage.jsonl",
]


def make_fault(condition: str) -> FaultInjector:
    if condition != "provider_fault":
        return FaultInjector()
    return FaultInjector([
        FaultRule("openai/gpt-strong", start_index=25, end_index=70, failure_rate_override=0.30, latency_multiplier=1.35),
    ])


def main() -> None:
    requests = []
    for path in WORKLOADS:
        requests.extend(load_workload(path))
    all_traces = []
    summaries = []
    for condition in ["normal", "provider_fault"]:
        for policy_cls in ALL_POLICIES:
            gateway = FlowPilotGateway(seed=7, condition=condition, fault_injector=make_fault(condition))
            traces = ReplayRunner(gateway).run(requests, policy_cls.name)
            all_traces.extend(traces)
            summaries.append(aggregate(traces))
    RESULTS.mkdir(exist_ok=True)
    write_traces(RESULTS / "traces.csv", all_traces)
    write_summary(RESULTS / "summary.csv", summaries)
    print(f"wrote {RESULTS / 'traces.csv'} ({len(all_traces)} traces)")
    print(f"wrote {RESULTS / 'summary.csv'} ({len(summaries)} rows)")


if __name__ == "__main__":
    main()
