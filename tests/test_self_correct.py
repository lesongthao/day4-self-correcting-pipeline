"""Bộ kiểm thử tự động cho pipeline tự phát hiện và tự sửa lỗi creative Day 4."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from self_correct.build_demo import generate_demo_bundle
from self_correct.detectors import sanitize_preflight_brief
from self_correct.metrics import CIEDE2000_TEST_VECTORS, ciede2000, lab_to_rgb, rgb_to_lab


def test_ciede2000_matches_sharma_vectors() -> None:
    """Xác nhận công thức CIEDE2000 sai số nhỏ hơn 1e-4 trên 8 vector chuẩn Sharma."""
    max_err = 0.0
    for vec in CIEDE2000_TEST_VECTORS:
        got = ciede2000(vec["lab1"], vec["lab2"])
        err = abs(got - float(vec["expected"]))
        max_err = max(max_err, err)
        assert err < 1e-4, f"{vec['id']}: got={got}, expected={vec['expected']}"
    assert max_err < 1e-4


def test_rgb_lab_roundtrip_accuracy() -> None:
    """Xác nhận chuyển đổi khứ hồi sRGB -> CIE L*a*b* -> sRGB sai số <= 1 mức kênh."""
    sample_colors = np.array(
        [
            [255, 255, 255],
            [0, 0, 0],
            [234, 0, 41],
            [189, 102, 118],
            [128, 128, 128],
            [35, 110, 220],
        ],
        dtype=np.uint8,
    )
    recovered = lab_to_rgb(rgb_to_lab(sample_colors))
    max_diff = int(np.max(np.abs(recovered.astype(np.int32) - sample_colors.astype(np.int32))))
    assert max_diff <= 1


def test_tier0_preflight_sanitizer_fixes_all_conflicts() -> None:
    """Xác nhận Tầng 0 đồng bộ tỉ lệ, tách chỉ dẫn TTS, thay claim cấm và chọn logo."""
    result = sanitize_preflight_brief(
        {
            "prompt": "Tạo video 16:9 giới thiệu sản phẩm",
            "first_frame_aspect_ratio": "9:16",
            "video_aspect_ratio": "1:1",
            "tts_script": "[đọc nhanh, hào hứng] Son giúp trị dứt điểm môi khô.",
            "background_luminance": 0.1,
        }
    )
    assert result["synced_video_ratio"] == "9:16"
    assert "9:16" in result["sanitized_prompt"]
    assert "[" not in result["cleaned_tts_script"]
    assert "trị dứt điểm" not in result["cleaned_tts_script"].lower()
    assert "hỗ trợ cải thiện" in result["cleaned_tts_script"].lower()
    assert result["chosen_logo_variant"] == "logo_white_dark_bg"


def test_demo_bundle_fixes_all_six_tier1_and_breaks_tier2(tmp_path: Path) -> None:
    """Chạy toàn bộ 7 ca trong thư mục tạm: 6 ca Tầng 1 PASS sau sửa, Ca 7 dừng ở 2/2."""
    report = generate_demo_bundle(tmp_path)
    cases = {c["id"]: c for c in report["cases"]}
    assert len(cases) == 7

    tier1_ids = [
        "case_01_shopee_bbox",
        "case_02_safezone_9x16",
        "case_03_shade_delta_e",
        "case_04_vsf_contrast",
        "case_05_veo_letterbox",
        "case_06_tts_clipping",
    ]
    for cid in tier1_ids:
        case = cases[cid]
        assert case["before_check"]["status"] == "FAIL", f"{cid} phải FAIL trước sửa"
        assert case["after_check"]["status"] == "PASS", f"{cid} phải PASS sau sửa"
        assert case["final_status"] == "AUTO_FIXED_TIER1"

    assert cases["case_01_shopee_bbox"]["after_check"]["measurements"]["span_pct"] >= 60.0
    assert cases["case_02_safezone_9x16"]["after_check"]["measurements"]["overlap_pct"] == 0.0
    assert cases["case_03_shade_delta_e"]["after_check"]["measurements"]["delta_e00"] <= 3.0
    assert cases["case_04_vsf_contrast"]["after_check"]["measurements"]["wcag_contrast"] >= 4.5
    assert cases["case_04_vsf_contrast"]["after_check"]["measurements"]["off_brand_pct"] <= 15.0
    assert cases["case_05_veo_letterbox"]["after_check"]["measurements"]["letterbox_pct"] == 0.0
    assert cases["case_06_tts_clipping"]["after_check"]["measurements"]["peak_dbfs"] <= -1.0

    c7 = cases["case_07_geometry_breaker"]
    assert c7["final_status"] == "ESCALATED_HITL_BREAKER"
    assert c7["hitl_packet"]["attempt"] == "2/2"
    assert c7["hitl_packet"]["partial_replay_cache_hits"] == 4


def test_exported_pam_workflow_is_valid_dag(tmp_path: Path) -> None:
    """Kiểm định schema pam.workflow v1, đủ nhánh then/else và không có chu trình."""
    generate_demo_bundle(tmp_path)
    wf_path = tmp_path / "day4_self_correcting_workflow.json"
    data = json.loads(wf_path.read_text(encoding="utf-8"))
    assert data["kind"] == "pam.workflow"
    assert data["version"] == 1

    graph = data["workflow"]["graph"]
    nodes = {n["id"]: n for n in graph["nodes"]}
    edges = graph["edges"]
    assert len(nodes) == 12
    for nid, node in nodes.items():
        if node["type"] == "if":
            ports = {e.get("port") for e in edges if e["from"] == nid}
            assert {"then", "else"}.issubset(ports), f"Node if {nid} thiếu nhánh then/else"

    # Kiểm tra DAG không có chu trình bằng Kahn topological sort
    indegree = {nid: 0 for nid in nodes}
    adj: dict[str, list[str]] = {nid: [] for nid in nodes}
    for edge in edges:
        assert edge["from"] in nodes and edge["to"] in nodes
        adj[edge["from"]].append(edge["to"])
        indegree[edge["to"]] += 1

    queue = [nid for nid, deg in indegree.items() if deg == 0]
    visited = 0
    while queue:
        cur = queue.pop()
        visited += 1
        for nxt in adj[cur]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
    assert visited == len(nodes), "Đồ thị workflow chứa chu trình"
