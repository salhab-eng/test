from __future__ import annotations

import json
from pathlib import Path

from layoutopt.engine import run_pipeline
from layoutopt.io import ensure_dirs
from layoutopt.metrics import evaluate_assignment
from layoutopt.models import Activity, Zone
from layoutopt.optimizer import baseline_greedy, improved_optimizer


def test_feasible_scenario_has_zero_capacity_violations() -> None:
    activities = [
        Activity("T1", "civil", 1, 3, 2, True, "Z1"),
        Activity("T2", "civil", 1, 3, 2, True, "Z2"),
    ]
    zones = {
        "Z1": Zone("Z1", 0, 0, 2, 2),
        "Z2": Zone("Z2", 5, 0, 2, 2),
    }
    capacities = {"Z1": {"max_crews": 2}, "Z2": {"max_crews": 2}}

    assignment = {"T1": "Z1", "T2": "Z2"}
    evaluation = evaluate_assignment(activities, zones, capacities, assignment)

    assert evaluation.violations == 0


def test_improved_optimizer_beats_baseline_on_sample_data() -> None:
    data_dir = Path("data")
    from layoutopt.io import load_activities, load_capacity, load_zones

    activities = load_activities(data_dir / "schedule.csv")
    zones = load_zones(data_dir / "site_zones.json")
    capacities = load_capacity(data_dir / "capacity_rules.json")

    baseline_assignment = baseline_greedy(activities, zones, capacities)
    improved_assignment = improved_optimizer(activities, zones, capacities, baseline_assignment)

    baseline_eval = evaluate_assignment(activities, zones, capacities, baseline_assignment)
    improved_eval = evaluate_assignment(activities, zones, capacities, improved_assignment)

    assert improved_eval.objective <= baseline_eval.objective


def test_pipeline_creates_nonempty_outputs(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    result = run_pipeline(Path("data"), out_dir)

    layouts = sorted((out_dir / "layouts").glob("week_*.json"))
    plots = sorted((out_dir / "plots").glob("week_*.png"))
    clashes = out_dir / "reports" / "clashes.csv"
    summary = out_dir / "reports" / "summary.md"

    assert result["weeks"]
    assert layouts and plots
    assert clashes.exists() and clashes.stat().st_size > 0
    assert summary.exists() and summary.stat().st_size > 0

    first_layout = json.loads(layouts[0].read_text(encoding="utf-8"))
    assert first_layout["assignments"]

    # Ensure helper path creation remains valid in tests.
    dirs = ensure_dirs(tmp_path / "other")
    assert all(p.exists() for p in dirs.values())
