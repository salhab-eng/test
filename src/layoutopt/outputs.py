from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from .metrics import Evaluation
from .models import Activity, Zone

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    HAS_MPL = True
except Exception:
    HAS_MPL = False


def _week_for_day(day: int) -> int:
    return (day - 1) // 7 + 1


def write_weekly_layouts(layout_dir: Path, activities: List[Activity], assignment: Dict[str, str]) -> List[int]:
    week_rows: dict[int, list[dict]] = defaultdict(list)
    for activity in activities:
        for week in range(_week_for_day(activity.start_day), _week_for_day(activity.end_day) + 1):
            week_rows[week].append(
                {
                    "activity_id": activity.activity_id,
                    "trade": activity.trade,
                    "zone_id": assignment[activity.activity_id],
                }
            )

    weeks = sorted(week_rows)
    for week in weeks:
        payload = {"week": week, "assignments": sorted(week_rows[week], key=lambda x: x["activity_id"])}
        (layout_dir / f"week_{week:02d}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return weeks


def write_clashes(path: Path, evaluation: Evaluation) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["day", "zone_id", "assigned_crews", "max_crews", "severity"])
        writer.writeheader()
        writer.writerows(evaluation.clash_rows)


def write_summary(path: Path, evaluation: Evaluation) -> None:
    content = (
        "# Layout Optimization Summary\n\n"
        f"- Total clashes (crew over-capacity): **{evaluation.violations}**\n"
        f"- Total travel distance (Manhattan): **{evaluation.travel_distance:.2f}**\n"
        f"- Total laydown relocations: **{evaluation.relocations}**\n"
        f"- Objective value: **{evaluation.objective:.2f}**\n"
    )
    path.write_text(content, encoding="utf-8")


def _write_placeholder_png(path: Path) -> None:
    # 1x1 transparent PNG.
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x0bIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
        b"\x0d\x0a\x2d\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    path.write_bytes(png_bytes)


def plot_weekly_layouts(
    plots_dir: Path,
    weeks: List[int],
    activities: List[Activity],
    zones: Dict[str, Zone],
    assignment: Dict[str, str],
) -> None:
    by_week: dict[int, List[Activity]] = defaultdict(list)
    for activity in activities:
        for week in range(_week_for_day(activity.start_day), _week_for_day(activity.end_day) + 1):
            by_week[week].append(activity)

    if not HAS_MPL:
        for week in weeks:
            _write_placeholder_png(plots_dir / f"week_{week:02d}.png")
        return

    for week in weeks:
        fig, ax = plt.subplots(figsize=(8, 6))
        for zone in zones.values():
            ax.add_patch(
                Rectangle((zone.x, zone.y), zone.width, zone.height, fill=False, edgecolor="black", linewidth=1.5)
            )
            ax.text(zone.x + 0.2, zone.y + zone.height - 0.4, zone.zone_id, fontsize=9)

        zone_offsets: dict[str, int] = defaultdict(int)
        for activity in sorted(by_week[week], key=lambda a: a.activity_id):
            zid = assignment[activity.activity_id]
            zone = zones[zid]
            offset = zone_offsets[zid]
            zone_offsets[zid] += 1
            ax.text(
                zone.x + 0.5,
                zone.y + 0.8 + 0.6 * offset,
                f"{activity.activity_id} ({activity.trade})",
                fontsize=8,
                color="tab:blue",
            )

        ax.set_title(f"Site Layout Week {week}")
        ax.set_aspect("equal", adjustable="box")
        ax.autoscale_view()
        ax.margins(0.1)
        fig.tight_layout()
        fig.savefig(plots_dir / f"week_{week:02d}.png", dpi=140)
        plt.close(fig)
