"""Bộ phát hiện lỗi Tầng 0 (Pre-Gen Sanitizer) và Tầng 1 (Deterministic Signal Gate).

Mọi hàm chạy thuần CPU với 0 credit LLM. Các lỗi tín hiệu có thể tự sửa pixel/WAV
được đánh dấu `repair_tier="tier1_auto"`, còn lỗi hình học/ngữ nghĩa được định tuyến
sang `repair_tier="tier2_replay"`.
"""

from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .metrics import (
    ciede2000,
    hex_to_rgb,
    measure_letterbox_bars,
    measure_median_saturated_lab,
    measure_object_bbox,
    measure_off_brand_ratio,
    measure_safe_zone_overlap,
    measure_wav_signal,
    measure_wcag_contrast,
    relative_luminance,
    rgb_to_hex,
    rgb_to_lab,
)

VSF_BRAND_PALETTE: dict[str, str] = {
    "dynamic_red": "#EA0029",
    "infinity_white": "#FFFFFF",
    "technology_gray": "#DFE1DF",
    "core_black": "#000000",
}

RATIO_PATTERN = re.compile(r"\b(16:9|9:16|4:5|1:1|3:4|4:3|21:9)\b")
STAGE_DIRECTIVE_PATTERN = re.compile(r"\[([^\[\]]{2,80})\]")

# Quy tắc rà claim quảng cáo mỹ phẩm/doanh nghiệp rủi ro tại Việt Nam kèm gợi ý thay thế
FORBIDDEN_CLAIM_REPLACEMENTS: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"trị\s+dứt\s+điểm", re.IGNORECASE), "hỗ trợ cải thiện", "claim_medical_cure"),
    (re.compile(r"tri\s+dut\s+diem", re.IGNORECASE), "ho tro cai thien", "claim_medical_cure_ascii"),
    (re.compile(r"chữa\s+khỏi\s+100%", re.IGNORECASE), "hỗ trợ chăm sóc", "claim_absolute_cure"),
    (re.compile(r"chua\s+khoi\s+100%", re.IGNORECASE), "ho tro cham soc", "claim_absolute_cure_ascii"),
    (re.compile(r"hết\s+mụn\s+sau\s+1\s+đêm", re.IGNORECASE), "hỗ trợ làm dịu da", "claim_instant_result"),
    (re.compile(r"trắng\s+bật\s+tông\s+100%", re.IGNORECASE), "giúp da trông tươi sáng hơn", "claim_whitening_abs"),
    (re.compile(r"không\s+bao\s+giờ\s+trôi", re.IGNORECASE), "hỗ trợ giữ màu bền lâu", "claim_absolute_hold"),
    (re.compile(r"cam\s+kết\s+hiệu\s+quả\s+100%", re.IGNORECASE), "hướng tới trải nghiệm ổn định", "claim_guarantee"),
    (re.compile(r"số\s+1\s+việt\s+nam", re.IGNORECASE), "được nhiều người dùng tin chọn", "claim_superlative"),
    (re.compile(r"bác\s+sĩ\s+khuyên\s+dùng", re.IGNORECASE), "phù hợp thói quen chăm sóc hằng ngày", "claim_unverified_endorse"),
)


@dataclass(frozen=True)
class DefectRecord:
    """Bản ghi lỗi chuẩn hóa nối giữa bộ phát hiện và bộ tự sửa."""

    code: str
    severity: str
    metric_value: str | float
    threshold: str
    detail: str
    repair_tier: str
    bbox: tuple[int, int, int, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Chuyển sang dictionary sạch sẵn sàng xuất JSON."""
        return asdict(self)


def hydrate_logo_polarity(image_path: Path) -> dict[str, Any]:
    """Tầng 0: Phân tích độ chói logo có kênh alpha để gắn nhãn nền tối hoặc sáng."""
    with Image.open(image_path) as img:
        rgba = np.asarray(img.convert("RGBA"))
        w, h = img.size
    alpha_mask = rgba[..., 3] > 20
    visible_rgb = rgba[alpha_mask, :3] if np.any(alpha_mask) else rgba[..., :3].reshape(-1, 3)
    mean_lum = float(np.mean(relative_luminance(visible_rgb)))
    dom_hex = rgb_to_hex(np.mean(visible_rgb, axis=0))
    if mean_lum >= 0.65:
        rec_bg = "dark_bg"
    elif mean_lum <= 0.25:
        rec_bg = "light_bg"
    else:
        rec_bg = "any_high_contrast_bg"
    return {
        "file": image_path.name,
        "dimensions": [w, h],
        "mean_luminance": round(mean_lum, 3),
        "dominant_hex": dom_hex,
        "recommended_bg": rec_bg,
    }


def sanitize_preflight_brief(brief: dict[str, Any]) -> dict[str, Any]:
    """Tầng 0 Auto-Sanitizer (0 cr): tự sửa xung đột tỉ lệ, lọc chỉ dẫn TTS và claim cấm."""
    t0 = time.perf_counter()
    actions: list[dict[str, str]] = []

    raw_prompt = str(brief.get("prompt", ""))
    first_frame_ratio = str(brief.get("first_frame_aspect_ratio", "")).strip()
    video_ratio = str(brief.get("video_aspect_ratio", "")).strip()
    synced_ratio = video_ratio

    # 1. Đồng bộ tỉ lệ video theo khung hình đầu (chặn lỗi hợp đồng node Video)
    if first_frame_ratio and video_ratio and first_frame_ratio != video_ratio:
        synced_ratio = first_frame_ratio
        actions.append({
            "rule": "T0_ASPECT_CONTRACT",
            "before": f"video={video_ratio}, khung đầu={first_frame_ratio}",
            "after": f"video={synced_ratio}",
            "detail": "Tự đồng bộ tỉ lệ node Video theo khung hình đầu để tránh letterbox.",
        })
    elif first_frame_ratio and not video_ratio:
        synced_ratio = first_frame_ratio

    prompt_ratio_match = RATIO_PATTERN.search(raw_prompt)
    sanitized_prompt = raw_prompt
    if prompt_ratio_match and synced_ratio and prompt_ratio_match.group(1) != synced_ratio:
        old_r = prompt_ratio_match.group(1)
        sanitized_prompt = raw_prompt.replace(old_r, synced_ratio)
        actions.append({
            "rule": "T0_PROMPT_UI_RATIO",
            "before": f"prompt={old_r}",
            "after": f"prompt={synced_ratio}",
            "detail": "Chuẩn hóa tỉ lệ trong prompt khớp với cấu hình khung xuất.",
        })

    # 2. Lọc bỏ chỉ dẫn giọng đọc trong ngoặc vuông trước khi gửi TTS (diệt lỗi Day 2 P2)
    stripped_directives = STAGE_DIRECTIVE_PATTERN.findall(str(brief.get("tts_script", "")))
    cleaned_tts = STAGE_DIRECTIVE_PATTERN.sub("", str(brief.get("tts_script", "")))
    cleaned_tts = re.sub(r"\s{2,}", " ", cleaned_tts).strip()
    if stripped_directives:
        actions.append({
            "rule": "T0_TTS_DIRECTIVE_STRIP",
            "before": str(brief.get("tts_script", "")),
            "after": cleaned_tts,
            "detail": f"Tách {len(stripped_directives)} chỉ dẫn diễn xuất khỏi lời thoại trước khi gọi TTS.",
        })

    # 3. Rà và tự gợi ý thay thế các cụm claim quảng cáo rủi ro tại Việt Nam
    replaced_claims: list[dict[str, str]] = []
    for pattern, replacement, rule_id in FORBIDDEN_CLAIM_REPLACEMENTS:
        if pattern.search(cleaned_tts):
            matched_text = pattern.search(cleaned_tts).group(0)  # type: ignore[union-attr]
            cleaned_tts = pattern.sub(replacement, cleaned_tts)
            replaced_claims.append({"rule": rule_id, "from": matched_text, "to": replacement})
            actions.append({
                "rule": "T0_COMPLIANCE_CLAIM",
                "before": matched_text,
                "after": replacement,
                "detail": "Thay cụm từ quảng cáo dễ vi phạm bằng diễn đạt an toàn theo quy chuẩn VN.",
            })

    # 4. Chọn biến thể logo theo độ sáng nền đích
    bg_luma = float(brief.get("background_luminance", 0.9))
    chosen_logo = "logo_white_dark_bg" if bg_luma < 0.45 else "logo_dark_light_bg"
    actions.append({
        "rule": "T0_LOGO_POLARITY",
        "before": "logo_uuid_untagged",
        "after": chosen_logo,
        "detail": f"Tự chọn logo tương phản cao cho nền có độ chói {bg_luma:.2f}.",
    })

    return {
        "stage": "tier0_preflight_sanitizer",
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "sanitized_prompt": sanitized_prompt,
        "synced_video_ratio": synced_ratio,
        "cleaned_tts_script": cleaned_tts,
        "stripped_directives": stripped_directives,
        "replaced_claims": replaced_claims,
        "chosen_logo_variant": chosen_logo,
        "actions": actions,
    }


def _check_shopee(rgb: np.ndarray, spec: dict[str, Any]) -> tuple[list[DefectRecord], dict[str, Any]]:
    """Kiểm định độ phủ chiều cao chủ thể và nền trắng Shopee Mall 1:1."""
    h, w = rgb.shape[:2]
    bbox, area_ratio, bg_rgb = measure_object_bbox(rgb, bg_color=(255, 255, 255), color_tol=20.0)
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    span_ratio = max(bw / float(max(w, 1)), bh / float(max(h, 1)))
    min_span = float(spec.get("min_span_ratio", 0.60))
    defects: list[DefectRecord] = []
    if span_ratio < min_span:
        defects.append(DefectRecord(
            code="T1_SHOPEE_BBOX_SMALL",
            severity="FAIL",
            metric_value=round(span_ratio * 100.0, 1),
            threshold=f">= {min_span * 100:.0f}%",
            detail=f"Chủ thể mới phủ {span_ratio * 100:.1f}% cạnh khung 1:1 (diện tích {area_ratio * 100:.1f}%), thấp hơn chuẩn {min_span * 100:.0f}%.",
            repair_tier="tier1_auto",
            bbox=bbox,
        ))
    return (defects, {
        "bbox": list(bbox),
        "span_pct": round(span_ratio * 100.0, 1),
        "bbox_area_pct": round(area_ratio * 100.0, 1),
        "bg_mean_rgb": [round(x, 1) for x in bg_rgb],
    })


def _check_safezone(rgb: np.ndarray, spec: dict[str, Any]) -> tuple[list[DefectRecord], dict[str, Any]]:
    """Kiểm định vùng an toàn TikTok 9:16 (tránh cột nút phải và dải phụ đề đáy)."""
    h, w = rgb.shape[:2]
    margins = tuple(int(v) for v in spec["margins"])  # (top, right, bottom, left)
    bg_hint = tuple(int(v) for v in spec.get("bg_color", (245, 240, 236)))
    bbox, _, _ = measure_object_bbox(rgb, bg_color=bg_hint, color_tol=22.0)
    overlap_pct, violated = measure_safe_zone_overlap(bbox, w, h, margins)
    defects: list[DefectRecord] = []
    if overlap_pct > 0.0:
        defects.append(DefectRecord(
            code="T1_SAFEZONE_VIOLATION",
            severity="FAIL",
            metric_value=overlap_pct,
            threshold="= 0%",
            detail=f"Nội dung bị giao diện nền tảng che {overlap_pct:.1f}% tại cạnh: {', '.join(violated)}.",
            repair_tier="tier1_auto",
            bbox=bbox,
        ))
    return (defects, {"bbox": list(bbox), "overlap_pct": overlap_pct, "violated_edges": violated})


def _check_shade_color(rgb: np.ndarray, spec: dict[str, Any]) -> tuple[list[DefectRecord], dict[str, Any]]:
    """Kiểm định độ lệch màu swatch so với màu chuẩn bằng CIEDE2000."""
    roi_box = tuple(int(v) for v in spec["roi_box"])
    target_hex = str(spec["target_hex"])
    max_de00 = float(spec.get("max_delta_e00", 3.0))
    measured_lab = measure_median_saturated_lab(rgb, roi_box, min_saturation=45)
    target_rgb = np.array(hex_to_rgb(target_hex), dtype=np.float64)
    target_lab_arr = rgb_to_lab(target_rgb)
    target_lab = (float(target_lab_arr[0]), float(target_lab_arr[1]), float(target_lab_arr[2]))
    de00 = round(ciede2000(measured_lab, target_lab), 2)
    defects: list[DefectRecord] = []
    if de00 > max_de00:
        defects.append(DefectRecord(
            code="T1_SHADE_DELTA_E00",
            severity="FAIL",
            metric_value=de00,
            threshold=f"<= {max_de00:.1f}",
            detail=f"Độ lệch màu swatch đạt CIEDE2000 = {de00:.2f}, vượt ngưỡng {max_de00:.1f}.",
            repair_tier="tier1_auto",
            bbox=roi_box,
        ))
    return (defects, {"delta_e00": de00, "measured_lab": [round(x, 2) for x in measured_lab], "target_hex": target_hex})


def _check_vsf_visual(rgb: np.ndarray, spec: dict[str, Any]) -> tuple[list[DefectRecord], dict[str, Any]]:
    """Kiểm định tương phản chữ/logo WCAG 2.1 và độ bám bảng màu thương hiệu VSF."""
    text_box = tuple(int(v) for v in spec["text_box"])
    palette = dict(spec.get("palette", VSF_BRAND_PALETTE))
    contrast = measure_wcag_contrast(rgb, text_box)
    off_brand_pct, median_de = measure_off_brand_ratio(rgb, palette)
    defects: list[DefectRecord] = []
    if contrast < 4.5:
        defects.append(DefectRecord(
            code="T1_WCAG_LOW_CONTRAST",
            severity="FAIL",
            metric_value=contrast,
            threshold=">= 4,5:1",
            detail=f"Độ tương phản vùng chữ chỉ đạt {contrast:.2f}:1, chữ bị chìm vào nền.",
            repair_tier="tier1_auto",
            bbox=text_box,
        ))
    if off_brand_pct > 15.0:
        defects.append(DefectRecord(
            code="T1_BRAND_COLOR_DRIFT",
            severity="FAIL",
            metric_value=off_brand_pct,
            threshold="<= 15%",
            detail=f"Tỷ lệ mảng màu bão hòa lệch bảng màu VSF là {off_brand_pct:.1f}% (ΔE trung vị {median_de:.1f}).",
            repair_tier="tier1_auto",
            bbox=None,
        ))
    return (defects, {"wcag_contrast": contrast, "off_brand_pct": off_brand_pct, "median_delta_e": median_de})


def _check_letterbox(rgb: np.ndarray, _spec: dict[str, Any]) -> tuple[list[DefectRecord], dict[str, Any]]:
    """Kiểm định viền đen letterbox trên khung hình dọc 9:16 xuất từ model video."""
    info = measure_letterbox_bars(rgb)
    defects: list[DefectRecord] = []
    if info["letterbox_pct"] > 2.0:
        defects.append(DefectRecord(
            code="T1_VEO_LETTERBOX",
            severity="FAIL",
            metric_value=info["letterbox_pct"],
            threshold="<= 2%",
            detail=f"Khung dọc dính {info['letterbox_pct']:.1f}% viền đen (nội dung chỉ cao {info['content_height_pct']:.1f}%).",
            repair_tier="tier1_auto",
        ))
    return (defects, info)


def detect_image_defects(image_path: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """Chạy kiểm định ảnh Tầng 1 tương ứng theo loại lỗi của ca kiểm thử."""
    t0 = time.perf_counter()
    with Image.open(image_path) as img:
        rgb = np.asarray(img.convert("RGB"))
        w, h = img.size

    kind = str(spec["kind"])
    dispatch = {
        "shopee_1x1": _check_shopee,
        "safezone_9x16": _check_safezone,
        "shade_color": _check_shade_color,
        "vsf_key_visual": _check_vsf_visual,
        "veo_letterbox": _check_letterbox,
    }
    if kind == "geometry_check":
        # Lỗi hình học sản phẩm (nắp vòm đổi thành cổ hở) không tự sửa pixel được
        defects = [DefectRecord(
            code="T2_CAP_GEOMETRY_DRIFT",
            severity="FAIL",
            metric_value=str(spec.get("geometry_score", "0,41")),
            threshold=">= 0,85",
            detail="Cấu trúc nắp vòm bị biến dạng thành cổ hở sau giây 1; cần tái sinh có khóa keyframe ở Tầng 2.",
            repair_tier="tier2_replay",
            bbox=tuple(int(v) for v in spec["defect_bbox"]),
        )]
        measurements: dict[str, Any] = {
            "geometry_score": spec.get("geometry_score", 0.41),
            "sim_vlm_note": "Mô phỏng kết quả kiểm tra hình học nắp vòm từ cổng VLM Tầng 2.",
        }
    else:
        defects, measurements = dispatch[kind](rgb, spec)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "status": "FAIL" if defects else "PASS",
        "dimensions": [w, h],
        "elapsed_ms": elapsed_ms,
        "measurements": measurements,
        "defects": [d.to_dict() for d in defects],
    }


def detect_audio_defects(
    wav_path: Path,
    max_peak_dbfs: float = -1.0,
    max_silence_ratio: float = 0.45,
) -> dict[str, Any]:
    """Tầng 1 DSP: phát hiện méo cắt biên (clipping), âm lượng bất thường và khoảng lặng."""
    t0 = time.perf_counter()
    sig = measure_wav_signal(wav_path)
    defects: list[DefectRecord] = []
    if sig["peak_dbfs"] > max_peak_dbfs:
        defects.append(DefectRecord(
            code="T1_AUDIO_CLIPPING",
            severity="FAIL",
            metric_value=sig["peak_dbfs"],
            threshold=f"<= {max_peak_dbfs:.1f} dBFS",
            detail=f"Biên độ đỉnh đạt {sig['peak_dbfs']:.2f} dBFS ({sig['clipped_samples']} mẫu vượt ngưỡng), gây méo tiếng.",
            repair_tier="tier1_auto",
        ))
    if sig["silence_ratio"] > max_silence_ratio:
        defects.append(DefectRecord(
            code="T1_AUDIO_EXCESS_SILENCE",
            severity="FAIL",
            metric_value=round(sig["silence_ratio"] * 100.0, 1),
            threshold=f"<= {max_silence_ratio * 100:.0f}%",
            detail="Tỷ lệ khoảng lặng vượt ngưỡng phát hành.",
            repair_tier="tier1_auto",
        ))
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    measurements = {k: v for k, v in sig.items() if k != "samples"}
    return {
        "status": "FAIL" if defects else "PASS",
        "elapsed_ms": elapsed_ms,
        "measurements": measurements,
        "defects": [d.to_dict() for d in defects],
    }
