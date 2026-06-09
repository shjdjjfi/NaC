from pathlib import Path

from flowpilot.experiments.run_poster_experiments import main


def test_replay_harness_produces_outputs():
    main()
    assert Path('results/traces.csv').exists() and Path('results/traces.csv').stat().st_size > 100
    assert Path('results/summary.csv').exists() and Path('results/summary.csv').stat().st_size > 100
