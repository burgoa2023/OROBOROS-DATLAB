"""Build the browser cases from comma-separated DatLab exports in seconds."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean


CHAMBERS = {"Left": "A", "Right": "B", "Both": "Both", "A": "A", "B": "B"}


def find_column(header, fragment):
    return next(index for index, label in enumerate(header) if fragment in label)


def value_at(row, index):
    if index >= len(row) or not row[index].strip():
        return None
    value = float(row[index])
    return value if math.isfinite(value) else None


def load_case(path, number):
    with path.open(encoding="cp1252", newline="") as file:
        rows = csv.reader(file)
        header = next(rows)
        if header[0] != "Time [s]":
            raise ValueError(f"Export {path.name} in seconds")
        columns = [
            find_column(header, plot) for plot in (
                "A: O2 concentration", "A: O2 flux", "B: O2 concentration", "B: O2 flux",
                "Block temp.", "Peltier power",
            )
        ]
        scope = f"recording-{number}"
        source = path.stem.removesuffix(" validated")
        samples = {}
        events = []
        for row in rows:
            if not row or not row[0].strip():
                continue
            time = float(row[0])
            values = [value_at(row, col) for col in columns]
            if any(value is not None for value in values):
                samples[time] = [time, values[:2], values[2:4], values[4:]]
            if row[1].strip():
                event = {"id": f"{scope}-event-{len(events) + 1}", "time": time,
                         "label": row[1], "scope": CHAMBERS[row[2]]}
                if row[3].strip():
                    event["notes"] = row[3].strip()
                events.append(event)

    ordered = sorted(samples.values())
    if len(ordered) < 2 or any(not any(sample[chamber][0] is not None for sample in ordered) for chamber in (1, 2)):
        raise ValueError(f"Missing chamber data in {path.name}")
    max_oxygen = max(pair[0] for _, a, b, _ in ordered for pair in (a, b) if pair[0] is not None)
    fluxes = sorted(pair[1] for _, a, b, _ in ordered for pair in (a, b) if pair[1] is not None)
    flux_max = fluxes[round((len(fluxes) - 1) * 0.98)]
    return {
        "id": scope, "title": source, "source": source + ".DLD · Exportación DatLab 7.4",
        "duration": ordered[-1][0], "instrument": header[columns[0]].split("A:", 1)[0],
        "axes": [
            {"title": "O₂ concentration", "unit": "µM", "range": [0, max(100, math.ceil(max_oxygen / 50) * 50)]},
            {"title": "O₂ flux per mass", "unit": "pmol/(s·mg)",
             "range": [0, max(100, math.ceil(flux_max / 50) * 50)]},
        ],
        "samples": ordered, "events": events,
    }


def flux_reference(samples, channel, start, end):
    points = [(time, row[channel][0]) for row in samples
              if start <= (time := row[0]) <= end and row[channel][0] is not None]
    if len(points) < 2:
        raise ValueError(f"Missing reference samples between {start} and {end}")
    mean_time = mean(time for time, _ in points)
    mean_oxygen = mean(oxygen for _, oxygen in points)
    cov = sum((time - mean_time) * (oxygen - mean_oxygen) for time, oxygen in points)
    variance = sum((time - mean_time) ** 2 for time, _ in points)
    return round(max(0, -1000 * cov / variance), 2)


def fit_targets(recording):
    samples = recording["samples"]
    targets = {}
    for index, chamber in enumerate(("A", "B"), 1):
        events = [event for event in recording["events"] if event["scope"] in (chamber, "Both")]
        malate = next(event["time"] for event in events if event["label"] == "1M")
        adp = next(event["time"] for event in events if event["label"] == "2D" and event["time"] > malate)
        end = next(event["time"] for event in events if event["time"] > adp)
        windows = [(malate - 100, malate - 30), (malate + 80, adp - 20), (adp + 45, end - 20)]
        rates = [flux_reference(samples, index, start, stop) for start, stop in windows]
        targets[chamber] = {"initialOxygen": samples[0][index][0], "flux": rates}
    return targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", nargs="+", type=Path, help="Put the reference experiment first")
    parser.add_argument("--output", type=Path, default=Path("src/cases.json"))
    args = parser.parse_args()
    recordings = [load_case(path, number) for number, path in enumerate(args.exports, 1)]
    reference = recordings[0]
    bundle = {
        "targets": fit_targets(reference),
        "targetSource": f"Modelo docente ajustado con {reference['title']}. El escalón de malato usa el tramo registrado con piruvato y malato.",
        "recordings": recordings,
    }
    args.output.write_text(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(bundle["targets"])
    for case in recordings:
        print(case["id"], case["duration"], len(case["samples"]), len(case["events"]))


if __name__ == "__main__":
    main()
