"""Verify public measurements, per-run metadata, checksums, and video mappings."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = json.loads((ROOT / "data/run_records.json").read_text(encoding="utf-8"))
csv_rows = list(csv.DictReader((ROOT / "data/planning_comparison.csv").open(encoding="utf-8-sig")))
assert len(rows) == len(csv_rows) == 10
assert len({(r["scene"], r["method"]) for r in rows}) == 10
assert {r["evidence_directory"] for r in rows} == {
    p.parent.relative_to(ROOT).as_posix() for p in (ROOT / "data/evidence").glob("*/*/*") if p.is_file()
}
for row in rows:
    other = next(r for r in csv_rows if r["scene"] == row["scene"] and r["method"] == row["method"])
    path = ROOT / row["evidence_directory"] / "planning_metadata.json"
    metrics = json.loads(path.read_text(encoding="utf-8"))
    for public, raw in (("planned_length_m", "path_length_m"), ("planning_time_s", "planning_time_sec"), ("iterations", "sample_calls")):
        assert float(row[public]) == float(other[public]) == float(metrics[raw]), (row["scene"], row["method"], public)
    present = (path.parent / "recorded_trajectory.csv").exists()
    assert present == bool(row["robot_record_present"])
assert sum(bool(r["robot_record_present"]) for r in rows) == 9
videos = json.loads((ROOT / "data/video_manifest.json").read_text(encoding="utf-8"))
assert len(videos) == 11 and sum(v["primary"] for v in videos) == 10
assert {(v["scene_number"], v["method"]) for v in videos if v["primary"]} == {
    (int(r["scene"][-1]), r["method"]) for r in rows
}
assert {v["preview_file"] for v in videos} == {
    f"videos/{p.name}" for p in (ROOT / "docs/videos").glob("*.mp4")
}
for video in videos:
    assert abs(video["duration_s"] - video["preview_duration_s"]) <= .08
    assert (ROOT / "docs" / video["preview_file"]).is_file()
checksums = json.loads((ROOT / "checksums.json").read_text(encoding="utf-8"))
for item in checksums:
    path = ROOT / item["file"]
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == item["sha256"], item["file"]
    assert path.stat().st_size == item["bytes"]
print("Verification passed: 10 planning records, 9 localization logs, 10 main clips and 1 additional edit; all checksums match.")
