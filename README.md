# FlowPilot

FlowPilot is a complete, offline-runnable research prototype for the poster idea **“FlowPilot: SLO-Aware Cost, Retry, and Degradation Control for Multi-Provider LLM API Workflows.”** It models an application gateway/control plane for workflows that call third-party LLM APIs and must jointly manage cost, latency SLOs, provider failures, retries, fallback, degradation, and exact prompt caching.

This repository is intentionally poster-scale: it is small enough to inspect in one sitting, but includes a concrete system architecture, replay harness, synthetic/public-style workloads, baseline policies, result CSVs, and figures suitable for preliminary ACM SYSTOR poster evaluation.

## Research motivation

Modern AI services often depend on remote LLM APIs rather than locally hosted inference. This shifts the systems problem from pure GPU serving toward **API workflow control under provider heterogeneity**:

- providers differ in latency, quality, cost, rate limits, and outage behavior;
- application requests have per-request budgets and latency SLOs;
- retrying blindly can amplify cost and tail latency;
- graceful degradation can preserve availability when strong models fail or exceed a budget/SLO;
- exact prompt caching can reduce repeated-work cost without using paid APIs.

FlowPilot studies a simple question: can an LLM API gateway improve cost/latency/robustness compared with static provider baselines while preserving acceptable synthetic quality?

## System architecture

FlowPilot has five small components:

1. **Schemas** define requests, provider specs, provider responses, and replay trace records.
2. **Mock providers** deterministically simulate provider/model latency, cost, quality, token usage, failures, rate limits, and fault injection.
3. **Control managers** estimate budget fit, latency SLO fit, exact cache keys, cache TTL behavior, and provider health.
4. **Policies** implement static baselines, retry-only, router-only, and the proposed FlowPilot policy.
5. **Replay/evaluation** runs all workloads and policies under normal and fault conditions, then writes CSV summaries and poster figures.

The default artifact **does not call OpenAI, Anthropic, Gemini, or any paid external API**. Optional real-provider adapter files are included only as placeholders behind environment-variable configuration.

## Repository structure

```text
configs/                         Experiment and provider configuration
  providers.yaml
  policies.yaml
  experiment.yaml
data/workloads/                  Three 30-request synthetic JSONL workloads
flowpilot/                       Main Python package
  schema.py                      Dataclass schemas
  providers/mock.py              Deterministic offline provider simulator
  cache.py                       Exact normalized-prompt cache with TTL
  budget.py, slo.py              Cost and latency estimators
  telemetry.py                   Provider health and trace telemetry
  fault_injection.py             Outage/failure/latency fault rules
  policies/                      Baselines and FlowPilot policy
  gateway/app.py                 FastAPI /v1/complete endpoint
  replay/                        Replay runner and metric evaluator
  experiments/                   Poster experiment and plotting entrypoints
tests/                           Pytest coverage for core behavior
results/                         Generated traces, summary, and figures
```

## Installation

Python 3.11+ is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For editable development:

```bash
python -m pip install -e .
```

## Run tests

```bash
python -m pytest
```

The tests cover cache hit/miss/TTL behavior, budget estimation, SLO estimation, deterministic mock providers, policy behavior, and replay output generation.

## Run the gateway

```bash
uvicorn flowpilot.gateway.app:app --reload
```

Example request:

```bash
curl -X POST 'http://127.0.0.1:8000/v1/complete?policy=flowpilot' \
  -H 'content-type: application/json' \
  -d '{
    "request_id": "demo-1",
    "workload_type": "rag",
    "prompt": "Summarize the retrieved snippets about a failed deployment.",
    "input_tokens": 220,
    "max_output_tokens": 120,
    "quality_requirement": 0.7,
    "latency_slo_ms": 900,
    "budget_usd": 0.006,
    "cacheable": true,
    "metadata": {"difficulty": 0.5}
  }'
```

The gateway returns a `ProviderResponse` plus a trace summary.

## Run poster experiments

```bash
python -m flowpilot.experiments.run_poster_experiments
```

This loads all three workloads, runs every policy under two conditions, and writes:

- `results/traces.csv` — one detailed trace per replayed request/policy/condition;
- `results/summary.csv` — aggregate metrics per policy and condition.

Conditions:

1. `normal` — default provider behavior.
2. `provider_fault` — `openai/gpt-strong` has a 30% failure-rate override and latency multiplier during part of replay.

## Reproduce figures

```bash
python -m flowpilot.experiments.plot_results
```

Generated figures:

- `results/cost_latency_frontier.png`
- `results/policy_summary_bar.png`
- `results/fault_robustness.png`

The plots use plain matplotlib with readable labels and no seaborn dependency.

## Workloads

Each JSONL workload contains 30 requests with exact repeats and near repeats:

- `mini_deep_research.jsonl`: longer prompts, high quality requirement, relaxed latency, higher budget.
- `mini_rag.jsonl`: medium prompts, medium quality, strict latency, medium budget.
- `mini_ci_triage.jsonl`: noisy log-like prompts, medium/high quality, strict budget, medium latency.

Each request includes request id, workload type, prompt, token counts, quality target, SLO, budget, cacheability, and synthetic metadata.

## Policies

- **StaticStrongPolicy**: always uses the strongest provider/model and retries once on transient failure.
- **StaticCheapPolicy**: always uses the cheapest model and does not escalate for quality.
- **StaticFastPolicy**: always uses the fastest model.
- **RetryOnlyPolicy**: uses a default strong provider with retries/backoff-style repeated attempts, but no routing, cache, or degradation planning.
- **RouterOnlyPolicy**: uses a simple score: `predicted_quality - alpha * predicted_cost - beta * predicted_latency`; no retries, cache, or circuit breaker.
- **FlowPilotPolicy**: performs cache lookup first, scores providers under budget and SLO constraints, tracks provider health, opens a simple circuit breaker after repeated failures, retries transient failures, and falls back/degrades along strong → mini/fast → local/offline options when budgets, SLOs, or failures require it.

## Metrics

`results/summary.csv` reports:

- p50 and p95 latency;
- success rate;
- SLO-met rate;
- budget-met rate;
- average token cost per request;
- dollar cost per 1k requests;
- average quality score;
- cache hit ratio;
- fallback rate;
- total retry count;
- provider error rate;
- utility score.

Utility is intentionally simple and poster-oriented:

```text
utility = quality_score
          - 0.15 * normalized_latency
          - 0.25 * normalized_cost
          - 0.5  * failure_indicator
```

The implementation normalizes latency by 2000 ms and cost by $0.02/request.

## Example result snapshot

A representative normal-condition run produces values similar to:

| Policy | $ / 1k req | p95 latency ms | Success | Avg quality | Cache hit |
|---|---:|---:|---:|---:|---:|
| static_strong | 14.35 | 2369 | 1.00 | 0.90 | 0.00 |
| static_cheap | 0.10 | 280 | 1.00 | 0.56 | 0.00 |
| retry_only | 11.80 | 1918 | 1.00 | 0.90 | 0.00 |
| router_only | 1.14 | 581 | 0.93 | 0.67 | 0.00 |
| flowpilot | 1.26 | 693 | 1.00 | 0.72 | 0.08 |

Exact numbers are deterministic for the included seed and may change if provider/workload configs are edited.

## Poster-scale artifact scope

FlowPilot is **not** a production API gateway. It intentionally omits production concerns such as authentication, multi-tenant quotas, persistent databases, distributed tracing backends, real tokenizer integration, and audited model-quality measurement. The goal is a reproducible research prototype that demonstrates the system design and lets reviewers inspect or rerun the core claim:

> Compared with static-strong and static-cheap baselines, FlowPilot can reduce cost while maintaining acceptable synthetic quality and improve robustness under provider faults through cache-aware routing, retry, fallback, and degradation control.

## Reproducibility checklist

```bash
python -m pytest
python -m flowpilot.experiments.run_poster_experiments
python -m flowpilot.experiments.plot_results
```

After these commands, `results/summary.csv`, `results/traces.csv`, and all three figures should exist.
