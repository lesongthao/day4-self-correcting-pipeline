"""Bộ điều phối vòng lặp tự sửa 3 tầng, Partial Replay hash và Circuit Breaker N <= 2.

Kết nối detectors -> router -> repairs -> re-verify, xuất báo cáo JSON tương thích
node Quyết định (`vita-qa-report/v2`) và tính toán chi phí theo đơn giá thực đo Day 2.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .detectors import detect_audio_defects, detect_image_defects, sanitize_preflight_brief
from .repairs import (
    annotate_hitl_image,
    repair_audio_clipping,
    repair_safe_zone_9x16,
    repair_shade_delta_e00,
    repair_shopee_bbox,
    repair_video_letterbox,
    repair_vsf_contrast_and_brand,
    render_waveform_png,
)

# Đơn giá credit thực đo từ Day 2 (dream.vita.day/analytics và P1-P5)
UNIT_COSTS_DAY2: dict[str, float] = {
    "seedream_5_5_image": 300.0,
    "p5_direct_image_total": 380.0,
    "veo_3_1_lite_4s": 1000.0,
    "eleven_v4_tts_raw": 5.7,
    "p2_tts_loop_total": 204.0,
    "sonnet_orchestrator_turn": 72.6,
    "vlm_targeted_check": 55.0,
    "deterministic_repair": 0.0,
}

# Ánh xạ mã lỗi sang tầng kiến trúc Agent Harness (liên kết trực tiếp Day 3)
DEFECT_HARNESS_MAP: dict[str, dict[str, str]] = {
    "T1_SHOPEE_BBOX_SMALL": {"tier": "Tầng 1 (0 cr)", "operator": "Cắt sát & căn khung 1:1", "harness_layer": "Sandbox Post-Processing"},
    "T1_SAFEZONE_VIOLATION": {"tier": "Tầng 1 (0 cr)", "operator": "Thu gọn & dịch về Safe-Zone", "harness_layer": "Sandbox Post-Processing"},
    "T1_SHADE_DELTA_E00": {"tier": "Tầng 1 (0 cr)", "operator": "Dịch chuyển màu CIE L*a*b*", "harness_layer": "Context / Brand Kit"},
    "T1_WCAG_LOW_CONTRAST": {"tier": "Tầng 1 (0 cr)", "operator": "Đệm nền tối & đảo cực logo", "harness_layer": "Context / Brand Kit"},
    "T1_BRAND_COLOR_DRIFT": {"tier": "Tầng 1 (0 cr)", "operator": "Ánh xạ mảng màu về bảng VSF", "harness_layer": "Context / Brand Kit"},
    "T1_VEO_LETTERBOX": {"tier": "Tầng 1 (0 cr)", "operator": "Cắt viền đen & dựng nền mờ", "harness_layer": "Orchestrator / Video Contract"},
    "T1_AUDIO_CLIPPING": {"tier": "Tầng 1 (0 cr)", "operator": "Giới hạn mềm tanh -1,8 dBFS", "harness_layer": "Model Routing & Self-QC Cap"},
    "T2_CAP_GEOMETRY_DRIFT": {"tier": "Tầng 2 (Breaker 2/2)", "operator": "Partial Replay + khóa keyframe", "harness_layer": "Model Routing / Keyframe Lock"},
}


def compute_node_cache_hash(payload: dict[str, Any]) -> str:
    """Tính mã băm SHA-256 rút gọn cho cơ chế Partial Replay của đồ thị DAG."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:12]


def build_tier2_prompt_patch(defect_code: str, attempt: int) -> dict[str, Any]:
    """Sinh bản vá tham số có cấu trúc cho lỗi hình học không sửa được bằng pixel."""
    if attempt == 1:
        return {
            "attempt": 1,
            "model": "Veo 3.1 Lite (9:16)",
            "reference_weight": 0.88,
            "prompt_delta": "Khóa nguyên vẹn nắp vòm mờ từ frame 0, cấm mở cổ thỏi hoặc đổi vật liệu.",
            "estimated_replay_credits": 1000.0,
            "cache_hits": 4,
            "cache_total": 5,
            "verdict": "FAIL (mô phỏng cổng VLM: điểm hình học 0,54 < 0,85)",
        }
    return {
        "attempt": 2,
        "model": "Seedance 2.5 Flash (fallback)",
        "reference_weight": 0.94,
        "prompt_delta": "Đổi sang model dự phòng + khóa cả keyframe đầu và cuối từ ảnh packshot gốc.",
        "estimated_replay_credits": 1000.0,
        "cache_hits": 4,
        "cache_total": 5,
        "verdict": "FAIL (mô phỏng cổng VLM: điểm hình học 0,68 < 0,85 -> chạm trần 2/2)",
    }


def _apply_tier1_repair(kind: str, before_path: Path, after_path: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """Gọi đúng toán tử tự sửa Tầng 1 theo loại lỗi đầu vào."""
    if kind == "shopee_1x1":
        return repair_shopee_bbox(before_path, after_path, canvas_size=int(spec.get("canvas_size", 800)))
    if kind == "safezone_9x16":
        margins = tuple(int(v) for v in spec["margins"])
        bg = tuple(int(v) for v in spec.get("bg_color", (245, 240, 236)))
        return repair_safe_zone_9x16(before_path, after_path, margins=margins, bg_color=bg)
    if kind == "shade_color":
        roi = tuple(int(v) for v in spec["roi_box"])
        return repair_shade_delta_e00(before_path, after_path, roi_box=roi, target_hex=str(spec["target_hex"]))
    if kind == "vsf_key_visual":
        text_box = tuple(int(v) for v in spec["text_box"])
        return repair_vsf_contrast_and_brand(before_path, after_path, text_box=text_box, palette=spec["palette"])
    if kind == "veo_letterbox":
        return repair_video_letterbox(before_path, after_path)
    raise ValueError(f"Chưa hỗ trợ toán tử Tầng 1 cho loại: {kind}")


def run_image_case(case_cfg: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    """Chạy trọn chu trình Phát hiện -> Tự sửa -> Tái kiểm định cho 1 ca ảnh."""
    before_path = out_dir / "before.png"
    after_path = out_dir / "after.png"
    spec = case_cfg["spec"]
    kind = str(spec["kind"])

    before_det = detect_image_defects(before_path, spec)
    steps: list[dict[str, Any]] = [{
        "phase": "Phát hiện Tầng 1",
        "status": before_det["status"],
        "elapsed_ms": before_det["elapsed_ms"],
        "credits": 0.0,
        "summary": before_det["defects"][0]["detail"] if before_det["defects"] else "Không phát hiện lỗi.",
    }]

    if kind == "geometry_check":
        return _run_geometry_breaker_case(case_cfg, before_path, after_path, before_det, steps)

    repair_meta = _apply_tier1_repair(kind, before_path, after_path, spec)
    steps.append({
        "phase": "Tự sửa Sandbox Tầng 1",
        "status": "DONE",
        "elapsed_ms": repair_meta["elapsed_ms"],
        "credits": 0.0,
        "summary": f"Chạy toán tử {repair_meta['operator']} trực tiếp trên pixel (0 credit LLM).",
    })

    after_det = detect_image_defects(after_path, spec)
    steps.append({
        "phase": "Tái kiểm định Tầng 1",
        "status": after_det["status"],
        "elapsed_ms": after_det["elapsed_ms"],
        "credits": 0.0,
        "summary": "Đạt toàn bộ ngưỡng kỹ thuật sau 1 lượt sửa cục bộ." if after_det["status"] == "PASS" else "Còn lỗi sau sửa Tầng 1.",
    })

    total_ms = round(before_det["elapsed_ms"] + repair_meta["elapsed_ms"] + after_det["elapsed_ms"], 2)
    return {
        "id": case_cfg["id"],
        "short_label": case_cfg["short_label"],
        "title": case_cfg["title"],
        "origin": case_cfg["origin"],
        "modality": "image",
        "data_mode": "REAL_MEASURED",
        "data_mode_label": "Đo thực tế (0 credit)",
        "final_status": "AUTO_FIXED_TIER1" if after_det["status"] == "PASS" else "ESCALATED_HITL_BREAKER",
        "decision_node_branch": "approve" if after_det["status"] == "PASS" else "hitl_review",
        "defect_code": before_det["defects"][0]["code"] if before_det["defects"] else "NONE",
        "before_metric_label": case_cfg["metric_formatter"](before_det["measurements"]),
        "after_metric_label": case_cfg["metric_formatter"](after_det["measurements"]),
        "threshold_label": case_cfg["threshold_label"],
        "elapsed_ms": total_ms,
        "credits_naive": float(case_cfg["credits_naive"]),
        "credits_pipeline": 0.0,
        "before_img": f"artifacts/{case_cfg['id']}/before.png",
        "after_img": f"artifacts/{case_cfg['id']}/after.png",
        "before_check": before_det,
        "after_check": after_det,
        "steps": steps,
    }


def _run_geometry_breaker_case(
    case_cfg: dict[str, Any],
    before_path: Path,
    after_path: Path,
    before_det: dict[str, Any],
    steps: list[dict[str, Any]],
) -> dict[str, Any]:
    """Xử lý Ca 7: lỗi hình học nắp vòm -> Partial Replay -> Circuit Breaker 2/2 -> HITL."""
    bbox = tuple(int(v) for v in case_cfg["spec"]["defect_bbox"])
    annotate_hitl_image(before_path, after_path, bbox=bbox, label="HITL: Lỗi nắp vòm (dừng 2/2)")

    nodes_inputs = [
        {"node": "ask-sku-brief", "v": "romand-renewed-3.5g"},
        {"node": "media-packshot", "v": "packshot_nucadamia_02"},
        {"node": "text-strategy", "v": "hook-3s-glossy"},
        {"node": "image-first-frame", "v": "keyframe-9x16-v1"},
        {"node": "video-render", "v": "veo-3.1-lite-4s"},
    ]
    node_hashes = {n["node"]: compute_node_cache_hash(n) for n in nodes_inputs}
    p1 = build_tier2_prompt_patch("T2_CAP_GEOMETRY_DRIFT", 1)
    p2 = build_tier2_prompt_patch("T2_CAP_GEOMETRY_DRIFT", 2)

    steps.extend([
        {
            "phase": "Định tuyến Tầng 2",
            "status": "ROUTE",
            "elapsed_ms": 0.4,
            "credits": 55.0,
            "summary": "Lỗi hình học không sửa pixel được; giữ cache 4/5 node đầu (Partial Replay).",
        },
        {
            "phase": "Vòng sửa 1/2 (Mô phỏng VLM)",
            "status": "FAIL",
            "elapsed_ms": 0.0,
            "credits": 1055.0,
            "summary": f"{p1['model']} (ref={p1['reference_weight']}): {p1['verdict']}",
        },
        {
            "phase": "Cầu chì ngắt 2/2 (Mô phỏng VLM)",
            "status": "HITL",
            "elapsed_ms": 0.0,
            "credits": 1055.0,
            "summary": f"{p2['model']} -> Chạm trần max_auto_retries=2, dừng ngay và bàn giao HITL.",
        },
    ])

    hitl_packet = {
        "schema_version": "vita-qa-report/v2",
        "decision_node_branch": "hitl_review",
        "attempt": "2/2",
        "defect_code": "T2_CAP_GEOMETRY_DRIFT",
        "defect_bbox": list(bbox),
        "partial_replay_cache_hits": 4,
        "partial_replay_cache_total": 5,
        "cached_node_hashes": node_hashes,
        "patches_tried": [p1, p2],
    }
    return {
        "id": case_cfg["id"],
        "short_label": case_cfg["short_label"],
        "title": case_cfg["title"],
        "origin": case_cfg["origin"],
        "modality": "video_keyframe",
        "data_mode": "SIMULATED_VLM_GATE",
        "data_mode_label": "Mô phỏng cổng VLM (dừng 2/2)",
        "final_status": "ESCALATED_HITL_BREAKER",
        "decision_node_branch": "hitl_review",
        "defect_code": "T2_CAP_GEOMETRY_DRIFT",
        "before_metric_label": "Hình học: 0,41 (biến dạng)",
        "after_metric_label": "Dừng ở 2/2 -> Duyệt tay HITL",
        "threshold_label": ">= 0,85 hoặc ngắt ở 2/2",
        "elapsed_ms": before_det["elapsed_ms"],
        "credits_naive": 4500.0,  # Chạy lại mù không cache + lặp > 4 lượt Veo/VLM
        "credits_pipeline": 2165.0,  # 55 VLM đầu + 2 vòng x (1000 render + 55 VLM)
        "before_img": f"artifacts/{case_cfg['id']}/before.png",
        "after_img": f"artifacts/{case_cfg['id']}/after.png",
        "before_check": before_det,
        "after_check": {"status": "HITL", "measurements": {"max_retries": 2}, "defects": before_det["defects"]},
        "hitl_packet": hitl_packet,
        "steps": steps,
    }


def run_audio_case(case_cfg: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    """Chạy Ca 6: Tầng 0 lọc chỉ dẫn giọng/claim cấm + Tầng 1 khử cắt biên WAV thật."""
    before_wav = out_dir / "before.wav"
    after_wav = out_dir / "after.wav"
    wf_before = out_dir / "before.png"
    wf_after = out_dir / "after.png"

    preflight = sanitize_preflight_brief(case_cfg["brief"])
    before_det = detect_audio_defects(before_wav)
    repair_meta = repair_audio_clipping(before_wav, after_wav, target_peak_dbfs=-1.8)
    after_det = detect_audio_defects(after_wav)

    render_waveform_png(before_wav, wf_before, "Sóng âm trước sửa (bị cắt biên)", (239, 68, 68))
    render_waveform_png(after_wav, wf_after, "Sóng âm sau sửa (soft-limiter)", (16, 185, 129))

    steps = [
        {
            "phase": "Tiền xử lý Tầng 0",
            "status": "DONE",
            "elapsed_ms": preflight["elapsed_ms"],
            "credits": 0.0,
            "summary": f"Tách {len(preflight['stripped_directives'])} chỉ dẫn giọng và thay {len(preflight['replaced_claims'])} claim rủi ro.",
        },
        {
            "phase": "Phát hiện DSP Tầng 1",
            "status": before_det["status"],
            "elapsed_ms": before_det["elapsed_ms"],
            "credits": 0.0,
            "summary": before_det["defects"][0]["detail"] if before_det["defects"] else "Âm thanh đạt chuẩn.",
        },
        {
            "phase": "Khử cắt biên Tầng 1",
            "status": "DONE",
            "elapsed_ms": repair_meta["elapsed_ms"],
            "credits": 0.0,
            "summary": "Áp soft-limiter tanh và chuẩn hóa đỉnh về -1,8 dBFS.",
        },
        {
            "phase": "Tái kiểm định DSP",
            "status": after_det["status"],
            "elapsed_ms": after_det["elapsed_ms"],
            "credits": 0.0,
            "summary": f"Đỉnh mới {after_det['measurements']['peak_dbfs']:.2f} dBFS, đạt chuẩn phát hành.",
        },
    ]
    total_ms = round(
        preflight["elapsed_ms"] + before_det["elapsed_ms"] + repair_meta["elapsed_ms"] + after_det["elapsed_ms"], 2
    )
    return {
        "id": case_cfg["id"],
        "short_label": case_cfg["short_label"],
        "title": case_cfg["title"],
        "origin": case_cfg["origin"],
        "modality": "audio",
        "data_mode": "REAL_MEASURED",
        "data_mode_label": "Đo thực tế (0 credit)",
        "final_status": "AUTO_FIXED_TIER1" if after_det["status"] == "PASS" else "ESCALATED_HITL_BREAKER",
        "decision_node_branch": "approve" if after_det["status"] == "PASS" else "hitl_review",
        "defect_code": before_det["defects"][0]["code"] if before_det["defects"] else "NONE",
        "before_metric_label": f"Peak: {before_det['measurements']['peak_dbfs']:.2f} dBFS",
        "after_metric_label": f"Peak: {after_det['measurements']['peak_dbfs']:.2f} dBFS",
        "threshold_label": "<= -1,0 dBFS",
        "elapsed_ms": total_ms,
        "credits_naive": UNIT_COSTS_DAY2["p2_tts_loop_total"],
        "credits_pipeline": 5.7,  # Chỉ tốn đúng 1 lần sinh TTS gốc vì Tầng 0 đã tách chỉ dẫn giọng
        "before_img": f"artifacts/{case_cfg['id']}/before.png",
        "after_img": f"artifacts/{case_cfg['id']}/after.png",
        "before_audio": f"artifacts/{case_cfg['id']}/before.wav",
        "after_audio": f"artifacts/{case_cfg['id']}/after.wav",
        "preflight": preflight,
        "before_check": before_det,
        "after_check": after_det,
        "steps": steps,
    }


def compute_economics_summary(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Tổng hợp số liệu kinh tế học giữa lặp mù hiện tại và pipeline tự sửa 3 tầng."""
    tier1_fixed = sum(1 for c in case_results if c["final_status"] == "AUTO_FIXED_TIER1")
    escalated = sum(1 for c in case_results if c["final_status"] == "ESCALATED_HITL_BREAKER")
    total_naive = round(sum(c["credits_naive"] for c in case_results), 1)
    total_pipeline = round(sum(c["credits_pipeline"] for c in case_results), 1)
    savings_pct = round(((total_naive - total_pipeline) / max(total_naive, 1.0)) * 100.0, 1)
    median_ms = round(sorted(c["elapsed_ms"] for c in case_results)[len(case_results) // 2], 1)
    return {
        "total_cases": len(case_results),
        "tier1_auto_fixed": tier1_fixed,
        "tier2_hitl_escalated": escalated,
        "total_credits_naive": total_naive,
        "total_credits_pipeline": total_pipeline,
        "credits_savings_pct": savings_pct,
        "median_tier1_elapsed_ms": median_ms,
        "unit_costs_day2": UNIT_COSTS_DAY2,
    }
