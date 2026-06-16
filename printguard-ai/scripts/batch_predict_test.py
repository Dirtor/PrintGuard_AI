#!/usr/bin/env python3
"""Batch prediction tests for PrintGuard AI.

Examples:
  # Local pipeline against UCI manufacturing benchmark (no server needed)
  python scripts/batch_predict_test.py --mode uci --stl data/test/samples/stl/cube_20mm.stl

  # Local STL/G-code scenarios from manifest
  python scripts/batch_predict_test.py --mode manifest

  # Hit running API (upload + predict)
  python scripts/batch_predict_test.py --mode api --base-url http://47.84.225.91
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.ml.training.dataset_io import clean_manufacturing_dataset, load_manufacturing_dataset, row_to_print_params
from services.ml.training.train_baseline import compute_risk_score
from services.worker.tasks.run_prediction import run_prediction

DEFAULT_UCI = PROJECT_ROOT / "data" / "test" / "uci_manufacturing.txt"
DEFAULT_MANIFEST = PROJECT_ROOT / "data" / "test" / "manifest.json"
DEFAULT_STL = PROJECT_ROOT / "data" / "test" / "samples" / "stl" / "cube_20mm.stl"
DEFAULT_REPORT = PROJECT_ROOT / "data" / "test" / "reports"


def parse_uci_row(row: dict) -> tuple[dict, dict]:
    """Convert a manufacturing CSV row into print_params and ground-truth labels."""
    series = pd.Series(
        {
            "layer_height": row["layer_height"],
            "wall_thickness": row["wall_thickness"],
            "infill_density": row["infill_density"],
            "infill_pattern": row["infill_pattern"],
            "nozzle_temperature": row["nozzle_temperature"],
            "bed_temperature": row["bed_temperature"],
            "print_speed": row["print_speed"],
            "material": row["material"],
            "fan_speed": row["fan_speed"],
            "roughness": row.get("roughness", 0),
            "tension_strenght": row.get("tension_strength", row.get("tension_strenght", 0)),
            "elongation": row.get("elongation", 0),
        }
    )
    print_params = row_to_print_params(series)
    labels = {
        "roughness": float(series["roughness"]),
        "tension_strenght": float(series["tension_strenght"]),
        "elongation": float(series["elongation"]),
    }
    labels["expected_risk"] = int(round(compute_risk_score(series)))
    return print_params, labels


def run_local(file_path: Path, print_params: dict, case_name: str) -> dict:
    started = time.perf_counter()
    result = run_prediction(str(file_path), print_params=print_params, job_id=f"TEST-{case_name}")
    elapsed_ms = int((time.perf_counter() - started) * 1000)
    return {
        "case": case_name,
        "file": str(file_path.relative_to(PROJECT_ROOT)),
        "risk_score": result["risk_score"],
        "status": result["status"],
        "failure_types": result.get("failure_types", []),
        "print_params": print_params,
        "elapsed_ms": elapsed_ms,
        "ok": True,
        "error": None,
    }


def run_api(base_url: str, file_path: Path, print_params: dict, case_name: str) -> dict:
    started = time.perf_counter()
    try:
        upload_body, upload_ct = _multipart_encode(file_path)
        upload_req = urllib.request.Request(
            f"{base_url.rstrip('/')}/upload/",
            data=upload_body,
            headers={"Content-Type": upload_ct},
            method="POST",
        )
        with urllib.request.urlopen(upload_req, timeout=120) as resp:
            upload_data = json.loads(resp.read().decode())

        predict_payload = json.dumps(
            {
                "file_path": upload_data["saved_path"],
                "file_name": file_path.name,
                "print_params": print_params,
            }
        ).encode()
        predict_req = urllib.request.Request(
            f"{base_url.rstrip('/')}/predict/",
            data=predict_payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(predict_req, timeout=120) as resp:
            prediction = json.loads(resp.read().decode())

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return {
            "case": case_name,
            "file": file_path.name,
            "risk_score": prediction["risk_score"],
            "status": prediction["status"],
            "failure_types": prediction.get("failure_types", []),
            "print_params": print_params,
            "elapsed_ms": elapsed_ms,
            "ok": True,
            "error": None,
        }
    except Exception as exc:
        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return {
            "case": case_name,
            "file": file_path.name,
            "risk_score": None,
            "status": None,
            "failure_types": [],
            "print_params": print_params,
            "elapsed_ms": elapsed_ms,
            "ok": False,
            "error": str(exc),
        }


def _multipart_encode(file_path: Path) -> tuple[bytes, str]:
    boundary = "----PrintGuardBatchTest"
    payload = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{file_path.name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode()
    payload += file_path.read_bytes()
    payload += f"\r\n--{boundary}--\r\n".encode()
    return payload, f"multipart/form-data; boundary={boundary}"


def run_uci(stl_path: Path, uci_path: Path, use_api: bool, base_url: str, limit: int | None) -> list[dict]:
    results: list[dict] = []
    df = clean_manufacturing_dataset(load_manufacturing_dataset(uci_path))
    rows = df.to_dict(orient="records")
    if limit is not None:
        rows = rows[:limit]

    for index, row in enumerate(rows, start=1):
        print_params, labels = parse_uci_row(row)
        case_name = f"uci_{index:03d}"
        if use_api:
            item = run_api(base_url, stl_path, print_params, case_name)
        else:
            item = run_local(stl_path, print_params, case_name)
        item.update(labels)
        item["risk_delta"] = (
            abs(item["risk_score"] - labels["expected_risk"])
            if item["ok"] and item["risk_score"] is not None
            else None
        )
        results.append(item)
        status = "OK" if item["ok"] else "FAIL"
        print(
            f"[{status}] {case_name} risk={item.get('risk_score')} "
            f"expected={labels['expected_risk']} delta={item.get('risk_delta')}"
        )
    return results


def run_manifest(manifest_path: Path, use_api: bool, base_url: str) -> list[dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    results: list[dict] = []

    for group_key in ("stl_scenarios", "gcode_scenarios"):
        for scenario in manifest.get(group_key, []):
            file_path = PROJECT_ROOT / scenario["file"]
            case_name = scenario["name"]
            print_params = scenario["print_params"]
            if use_api:
                item = run_api(base_url, file_path, print_params, case_name)
            else:
                item = run_local(file_path, print_params, case_name)
            item["group"] = group_key
            results.append(item)
            status = "OK" if item["ok"] else "FAIL"
            print(f"[{status}] {case_name} risk={item.get('risk_score')} status={item.get('status')}")
    return results


def summarize_uci(results: list[dict]) -> dict:
    ok_rows = [row for row in results if row.get("ok") and row.get("risk_delta") is not None]
    if not ok_rows:
        return {"count": 0}
    deltas = [row["risk_delta"] for row in ok_rows]
    within_5 = sum(1 for delta in deltas if delta <= 5)
    return {
        "count": len(ok_rows),
        "mean_abs_delta": round(sum(deltas) / len(deltas), 2),
        "max_abs_delta": max(deltas),
        "within_5_points": within_5,
        "within_5_pct": round(100.0 * within_5 / len(deltas), 1),
        "failed": len(results) - len(ok_rows),
    }


def write_report(results: list[dict], report_path: Path, summary: dict | None = None) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": summary or {},
        "results": results,
    }
    report_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nReport written to {report_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Batch prediction tests for PrintGuard AI")
    parser.add_argument(
        "--mode",
        choices=("uci", "manifest", "api"),
        default="manifest",
        help="uci=benchmark CSV rows, manifest=STL/G-code scenarios, api=manifest via HTTP",
    )
    parser.add_argument("--base-url", default="http://47.84.225.91", help="API base URL for api mode")
    parser.add_argument("--uci-file", type=Path, default=DEFAULT_UCI)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--stl", type=Path, default=DEFAULT_STL, help="Reference STL for uci mode")
    parser.add_argument("--limit", type=int, default=None, help="Limit UCI rows (for quick runs)")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args()

    use_api = args.mode == "api"
    if args.mode == "uci":
        results = run_uci(args.stl, args.uci_file, use_api=False, base_url=args.base_url, limit=args.limit)
        summary = {"uci": summarize_uci(results)}
        default_name = "uci_benchmark_report.json"
    elif args.mode == "api":
        results = run_manifest(args.manifest, use_api=True, base_url=args.base_url)
        summary = {"manifest": {"count": len(results), "failed": sum(1 for r in results if not r["ok"])}}
        default_name = "api_manifest_report.json"
    else:
        results = run_manifest(args.manifest, use_api=False, base_url=args.base_url)
        summary = {"manifest": {"count": len(results), "failed": sum(1 for r in results if not r["ok"])}}
        default_name = "manifest_report.json"

    report_path = args.report or (DEFAULT_REPORT / default_name)
    write_report(results, report_path, summary)

    failed = sum(1 for row in results if not row.get("ok"))
    if failed:
        print(f"\n{failed} case(s) failed.")
        return 1
    print("\nAll cases passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
