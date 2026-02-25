from __future__ import annotations

from pathlib import Path

from .io import ensure_dirs, load_activities, load_capacity, load_zones
from .metrics import evaluate_assignment
from .optimizer import baseline_greedy, improved_optimizer
from .outputs import plot_weekly_layouts, write_clashes, write_summary, write_weekly_layouts


def run_pipeline(data_dir: Path, out_dir: Path) -> dict:
    activities = load_activities(data_dir / "schedule.csv")
    zones = load_zones(data_dir / "site_zones.json")
    capacities = load_capacity(data_dir / "capacity_rules.json")

    dirs = ensure_dirs(out_dir)

    baseline_assignment = baseline_greedy(activities, zones, capacities)
    baseline_eval = evaluate_assignment(activities, zones, capacities, baseline_assignment)

    improved_assignment = improved_optimizer(activities, zones, capacities, baseline_assignment)
    improved_eval = evaluate_assignment(activities, zones, capacities, improved_assignment)

    weeks = write_weekly_layouts(dirs["layouts"], activities, improved_assignment)
    write_clashes(dirs["reports"] / "clashes.csv", improved_eval)
    write_summary(dirs["reports"] / "summary.md", improved_eval)
    plot_weekly_layouts(dirs["plots"], weeks, activities, zones, improved_assignment)

    return {
        "baseline": baseline_eval,
        "improved": improved_eval,
        "weeks": weeks,
        "output_dir": str(out_dir),
    }
