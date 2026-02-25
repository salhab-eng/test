from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List

from .models import Activity, Zone


def _as_bool(value: str) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def load_activities(path: Path) -> List[Activity]:
    activities: List[Activity] = []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            activities.append(
                Activity(
                    activity_id=row["activity_id"],
                    trade=row["trade"],
                    start_day=int(row["start_day"]),
                    end_day=int(row["end_day"]),
                    crew_count=int(row["crew_count"]),
                    requires_laydown=_as_bool(row["requires_laydown"]),
                    material_source_zone=row["material_source_zone"],
                )
            )
    return activities


def load_zones(path: Path) -> Dict[str, Zone]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    zones = {
        item["id"]: Zone(
            zone_id=item["id"],
            x=float(item["x"]),
            y=float(item["y"]),
            width=float(item["width"]),
            height=float(item["height"]),
        )
        for item in raw
    }
    return zones


def load_capacity(path: Path) -> Dict[str, dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def ensure_dirs(out_dir: Path) -> dict[str, Path]:
    layouts = out_dir / "layouts"
    reports = out_dir / "reports"
    plots = out_dir / "plots"
    for d in (layouts, reports, plots):
        d.mkdir(parents=True, exist_ok=True)
    return {"layouts": layouts, "reports": reports, "plots": plots}
