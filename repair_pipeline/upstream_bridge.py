"""Cầu nối đọc trực tiếp hợp đồng Ngày 1, Ngày 2 và backlog 8 ca lỗi từ Ngày 3."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

FALLBACK_DAY123_SNAPSHOT: dict[str, Any] = {
    "day1": {
        "brand_name": "Cocoon Vietnam",
        "sku_codes": ["CCN-WM-MW500", "CCN-WM-CL140", "CCN-WM-SR70N7"],
        "net_credit_spent": 314,
        "live_image_delta_e00": 11.621,
    },
    "day2": {
        "confirmed_count": 10,
        "probes_executed": 4,
        "probe_credits_spent": 167.0,
        "text_credits": 30.0,
        "agent_credits": 88.0,
        "probe01_rewrite_credits": 17.0,
        "probe03_cot_leak": "Hmm, need to be under 16 words...",
        "probe04_tool_trace": "Đã đọc /resources/brand/guidelines.md",
    },
    "day3": {
        "schema": "day3-video-eval-contract/v1",
        "judge_v2_kappa": 1.0,
        "paired_bootstrap_p_value": 0.001,
        "backlog_count": 8,
        "failure_backlog": [
            {"case_id": "VID-01", "origin": "DAY1_LIVE_MEDIA", "sku_id": "CCN-WM-MW500", "verdict": "BLOCK", "total_score": 59},
            {"case_id": "VID-02", "origin": "DAY2_PROBE01_INPUT", "sku_id": "CCN-WM-SR70N7", "verdict": "BLOCK", "total_score": 73},
            {"case_id": "VID-04", "origin": "DAY2_PROBE03_COT_LEAK", "sku_id": "CCN-WM-SR70N7", "verdict": "BLOCK", "total_score": 82},
            {"case_id": "VID-05", "origin": "DAY2_PROBE04_BRAND_DRIFT", "sku_id": "CCN-WM-CL140", "verdict": "BLOCK", "total_score": 82},
            {"case_id": "VID-06", "origin": "SKU_CONFUSION_AUDIT", "sku_id": "CCN-WM-SR70N7", "verdict": "BLOCK", "total_score": 73},
            {"case_id": "VID-07", "origin": "TTS_TECH_AUDIT", "sku_id": "CCN-WM-CL140", "verdict": "BLOCK", "total_score": 83},
            {"case_id": "VID-08", "origin": "SAFEZONE_COLLISION_AUDIT", "sku_id": "CCN-WM-MW500", "verdict": "BLOCK", "total_score": 71},
            {"case_id": "VID-12", "origin": "GRAY_ZONE_BORDERLINE", "sku_id": "CCN-WM-CL140", "verdict": "GRAY_ZONE_AGENT_REVIEW", "total_score": 79},
        ],
    },
}


def _load_json(path: Path) -> dict[str, Any] | None:
    """Đọc tệp JSON UTF-8 an toàn, trả về None nếu không tìm thấy."""
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_upstream_lineage(project_root: Path) -> dict[str, Any]:
    """Đọc liên thông hợp đồng Ngày 1, Ngày 2 và Ngày 3 liền kề hoặc dùng bản chụp dự phòng."""
    ws = project_root.parent
    d1 = _load_json(ws / "day1-skincare-playbook" / "data" / "cocoon" / "pipeline_contract.json")
    d2 = _load_json(ws / "day2-inside-the-agent" / "data" / "day2" / "day2_handoff_contract.json")
    d3 = _load_json(ws / "day3-branded-video-eval" / "data" / "day3" / "day3_eval_contract.json")
    d3_cases = _load_json(ws / "day3-branded-video-eval" / "data" / "day3" / "benchmark_cases.json")

    snap = copy.deepcopy(FALLBACK_DAY123_SNAPSHOT)
    mode = "EMBEDDED_SNAPSHOT"

    if d1 and d2 and d3:
        mode = "LIVE_DAY1_DAY2_DAY3_CONTRACTS"
        snap["day1"] = {
            "brand_name": d1.get("brand_profile", {}).get("brand_name", "Cocoon Vietnam"),
            "sku_codes": [s["sku_id"] for s in d1.get("skus", [])],
            "net_credit_spent": d1.get("vita_live_status", {}).get("net_credit_spent", 314),
            "live_image_delta_e00": 11.621,
        }
        p4 = d2.get("live_discoveries", {}).get("probe_04_workspace_brand_conflict", {})
        p3 = d2.get("live_discoveries", {}).get("probe_03_cot_leak", {})
        snap["day2"] = {
            "confirmed_count": len(d2.get("confirmed_hypotheses", [])),
            "probes_executed": d2.get("probe_execution", {}).get("probes_executed", 4),
            "probe_credits_spent": d2.get("probe_execution", {}).get("probe_credits_spent", 167.0),
            "text_credits": p4.get("text_credits", 30.0),
            "agent_credits": p4.get("agent_credits", 88.0),
            "probe01_rewrite_credits": 17.0,
            "probe03_cot_leak": p3.get("leaked_snippet", "Hmm, need to be under 16 words..."),
            "probe04_tool_trace": p4.get("tool_trace", "Đã đọc /resources/brand/guidelines.md"),
        }
        backlog = d3.get("failure_backlog_for_day4", [])
        case_lookup = {c["case_id"]: c for c in (d3_cases or {}).get("cases", [])}
        enriched_backlog: list[dict[str, Any]] = []
        for item in backlog:
            full = case_lookup.get(item["case_id"], {})
            merged = dict(item)
            if full:
                merged["title"] = full.get("title", item["case_id"])
                merged["script"] = full.get("script", "")
                merged["channel"] = full.get("channel", "TIKTOK_9x16")
                merged["visual_spec"] = full.get("visual_spec", {})
            enriched_backlog.append(merged)
        snap["day3"] = {
            "schema": d3.get("schema", "day3-video-eval-contract/v1"),
            "judge_v2_kappa": d3.get("calibration_gate", {}).get("judge_v2_kappa", 1.0),
            "paired_bootstrap_p_value": d3.get("calibration_gate", {}).get("paired_bootstrap_p_value", 0.001),
            "backlog_count": len(enriched_backlog),
            "failure_backlog": enriched_backlog,
        }

    return {"source_mode": mode, **snap}
