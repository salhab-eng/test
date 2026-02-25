# layoutopt

`layoutopt` is a small research prototype for **time-phased construction site layout optimization**.
It links a schedule to spatial zones, treats workspace as a capacity-limited resource, and generates weekly layout artifacts.

## Model summary

Each activity is assigned to one site zone.
Objective (weighted):
1. Minimize zone/day crew capacity violations (very large penalty)
2. Minimize Manhattan travel distance from `material_source_zone` to assigned zone
3. Minimize laydown relocations between consecutive laydown-required activities in the same trade

Two solvers are implemented:
- **Baseline**: greedy assignment
- **Improved**: OR-Tools CP-SAT (if available), else simulated annealing

## Inputs

Put these files under `data/`:

1. `schedule.csv`
   - columns: `activity_id, trade, start_day, end_day, crew_count, requires_laydown, material_source_zone`
2. `site_zones.json`
   - list of objects with `id, x, y, width, height`
3. `capacity_rules.json`
   - map `zone_id -> {max_crews, max_equipment(optional)}`

## Outputs

Written under your selected output directory:

- `layouts/week_XX.json` – weekly assignments (`activity_id -> zone_id`)
- `reports/clashes.csv` – all day/zone crew over-capacity events with severity
- `reports/summary.md` – clashes, travel distance, relocations, objective
- `plots/week_XX.png` – zone rectangles + assigned activity labels

## Run

```bash
pip install -e .
python -m layoutopt.run --data_dir data --out_dir out
```

## Test

```bash
pytest
```
