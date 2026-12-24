"""Kịch bản dựng dữ liệu kiểm thử thật cho 7 ca lỗi và xuất tệp báo cáo Day 4.

Đọc trực tiếp ảnh thật rom&nd từ Day 1 (assets/romand/anchors/), tái tạo chính xác
6 lỗi đã ghi nhận ở Challenge 0, Day 1 (Run 4-5) và Day 2 (P2), chạy pipeline tự sửa
và xuất toàn bộ tệp web/public/pipeline_report.json + day4_self_correcting_workflow.json.
"""

from __future__ import annotations

import json
import math
import wave
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .detectors import VSF_BRAND_PALETTE, hydrate_logo_polarity
from .metrics import hex_to_rgb, lab_to_rgb, rgb_to_lab
from .pipeline import DEFECT_HARNESS_MAP, compute_economics_summary, run_audio_case, run_image_case

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ROMAND_ANCHORS = PROJECT_ROOT.parent / "day1-skincare-playbook" / "assets" / "romand" / "anchors"
DEFAULT_PUBLIC_DIR = PROJECT_ROOT / "web" / "public"


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _require_anchor(filename: str) -> Path:
    path = ROMAND_ANCHORS / filename
    if not path.exists():
        raise FileNotFoundError(f"Thiếu ảnh gốc Day 1 rom&nd: {path}")
    return path


def _make_shopee_before(src: Path, dst: Path) -> None:
    """Đặt packshot thật thu nhỏ trên nền trắng 800x800 tái hiện lỗi sản phẩm quá nhỏ (48% cạnh)."""
    with Image.open(src) as img:
        rgb_img = img.convert("RGB")
        arr = np.asarray(rgb_img)
    mask = np.linalg.norm(arr.astype(np.float64) - 255.0, axis=-1) > 18.0
    ys, xs = np.where(mask)
    crop = rgb_img.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    # Phủ đúng 48% chiều cao khung 800x800 (lọt dưới chuẩn 60%)
    scale = (800 * 0.48) / float(max(crop.width, crop.height, 1))
    resized = crop.resize((max(1, int(round(crop.width * scale))), max(1, int(round(crop.height * scale)))), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (800, 800), (255, 255, 255))
    canvas.paste(resized, ((800 - resized.width) // 2, (800 - resized.height) // 2))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, format="PNG")


def _make_safezone_before(src: Path, dst: Path, bg: tuple[int, int, int]) -> None:
    """Dựng khung dọc 540x960 bị lấn vào cột nút phải và dải phụ đề đáy TikTok 9:16."""
    with Image.open(src) as img:
        prod = img.convert("RGB").resize((360, 360), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (540, 960), bg)
    # Đặt lệch sang phải (x=155..515 > 470) và xuống thấp (y=500..860 > 770) tái hiện Run 5
    canvas.paste(prod, (155, 450))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([155, 815, 515, 875], radius=10, fill=(138, 62, 54))
    draw.text((178, 834), "rom&nd #13 Eat Dotori", fill=(255, 255, 255), font=_font(24))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, format="PNG")


def _make_shade_before(src: Path, dst: Path, target_hex: str) -> tuple[int, int, int, int]:
    """Áp lệch sắc đỏ ấm lên swatch thật để tái hiện lỗi Run 5 thiếu sắc hồng #03."""
    with Image.open(src) as img:
        resized = img.convert("RGB").resize((640, 640), Image.Resampling.LANCZOS)
    arr = np.asarray(resized).copy()
    roi = (80, 120, 560, 540)
    x1, y1, x2, y2 = roi
    sub = arr[y1:y2, x1:x2]
    hsv = np.asarray(Image.fromarray(sub).convert("HSV"))
    rh, rw = sub.shape[:2]
    fy = np.minimum(np.arange(rh), rh - 1 - np.arange(rh))
    fx = np.minimum(np.arange(rw), rw - 1 - np.arange(rw))
    feather = np.clip(np.minimum(fy[:, None], fx[None, :]) / 40.0, 0.0, 1.0)
    weight = (np.clip((hsv[..., 1].astype(np.float64) - 48.0) / 55.0, 0.0, 1.0) * feather)[..., None]
    lab = rgb_to_lab(sub)
    # Đẩy màu sang ngả đỏ gạch (+8 a*, +14 b*, -3 L*) giống lỗi ảnh Shopee đỏ-đào-đỏ
    shift = np.array([-3.0, 8.5, 14.0])[None, None, :]
    arr[y1:y2, x1:x2] = lab_to_rgb(lab + shift * weight)
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).save(dst, format="PNG")
    _ = target_hex
    return roi


def _make_vsf_before(dst: Path, text_box: tuple[int, int, int, int]) -> None:
    """Tái hiện ca Challenge 0: chữ trắng chìm trên nền xám sáng + khối xanh lạc tông."""
    canvas = Image.new("RGB", (960, 540), (235, 237, 238))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle([320, 105, 640, 360], radius=16, fill=(25, 110, 245))
    draw.text((370, 215), "KEY VISUAL", fill=(230, 240, 255), font=_font(36))
    x1, y1, x2, y2 = text_box
    draw.rounded_rectangle([x1, y1, x2, y2], radius=12, fill=(242, 244, 245))
    draw.text((x1 + 24, y1 + 22), "VinSmart Future: Trí tuệ Việt", fill=(255, 255, 255), font=_font(28))
    draw.rounded_rectangle([canvas.width - 210, 28, canvas.width - 36, 72], radius=8, fill=(240, 242, 244))
    draw.text((canvas.width - 190, 40), "VSF [chưa gắn]", fill=(255, 255, 255), font=_font(18))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, format="PNG")


def _make_letterbox_before(src: Path, dst: Path) -> None:
    """Tái hiện khung dọc Veo 3.1 Lite 540x960 có viền đen ~29% chiều cao (nội dung 71%)."""
    with Image.open(src) as img:
        prod = img.convert("RGB")
    target_h = 682  # ~71.0% của 960px, khớp Run 5 (70,3% - 71,3%)
    resized = prod.resize((540, target_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (540, 960), (0, 0, 0))
    canvas.paste(resized, (0, (960 - target_h) // 2))
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, format="PNG")


def _make_clipping_wav(dst: Path) -> None:
    """Tạo tệp giọng mô phỏng 4,3 giây 16 kHz bị cắt biên ở -0,45 dBFS."""
    sr = 16000
    duration_s = 4.3
    t = np.linspace(0.0, duration_s, int(sr * duration_s), endpoint=False)
    envelope = np.where((t > 0.25) & (t < 4.05), 1.0, 0.0)
    carrier = 0.5 * np.sin(2.0 * math.pi * 220.0 * t) + 0.5 * np.sin(2.0 * math.pi * 440.0 * t)
    carrier = carrier / max(float(np.max(np.abs(carrier))), 1e-9)
    sig = np.clip(carrier * envelope * 0.95, -1.0, 1.0)
    pcm = (sig * 32767.0).astype(np.int16)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dst), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _build_pam_workflow_json() -> dict[str, Any]:
    """Xuất đồ thị DAG `pam.workflow` v1 (12 node) có đủ 2 nhánh then/else ở mọi cổng if."""
    nodes = [
        {"id": "ask-brief", "type": "ask", "label": "Thu thập brief & SKU", "config": {"fields": [{"key": "sku", "question": "Mã SKU và phiên bản", "required": True}, {"key": "channel", "question": "Kênh xuất (TT, META_FEED, SHOPEE_MALL)", "required": True}]}, "position": {"x": 40, "y": 260}},
        {"id": "media-anchor", "type": "media", "label": "Ảnh neo gốc & logo", "config": {"sources": ["PENDING_VITA_UPLOAD: packshot_nucadamia_02.jpg", "PENDING_VITA_UPLOAD: logo_romand.png"]}, "position": {"x": 40, "y": 480}},
        {"id": "agent-t0-sanitize", "type": "agent", "label": "Tầng 0: Tiền xử lý tự động", "config": {"prompt": "Đồng bộ tỉ lệ Video theo khung đầu, tách chỉ dẫn giọng [...], rà claim quảng cáo VN và chọn logo dark_bg/light_bg. Trả JSON có verdict PASS hoặc BLOCK."}, "position": {"x": 320, "y": 360}},
        {"id": "if-pregen", "type": "if", "label": "Cổng tiền kiểm Đạt?", "config": {"field": "verdict", "operator": "is", "value": "PASS"}, "position": {"x": 600, "y": 360}},
        {"id": "image-gen", "type": "image", "label": "Sinh key visual", "config": {"model": "Seedream 5.5", "aspectRatio": "9:16", "count": 1, "refs": [{"ref": "step:media-anchor", "role": "reference", "purpose": "product_lock"}]}, "position": {"x": 880, "y": 200}},
        {"id": "speech-vo", "type": "speech", "label": "Sinh giọng đọc đã lọc", "config": {"model": "Eleven v4", "voice": "brian", "text": "Từ output cleaned_tts_script của agent-t0-sanitize"}, "position": {"x": 880, "y": 440}},
        {"id": "agent-t1-repair", "type": "agent", "label": "Tầng 1: Tự sửa Sandbox (0 cr)", "config": {"prompt": "Chạy self_correct/repairs.py cho bbox Shopee, Safe-Zone 9:16, ΔE00, tương phản WCAG, letterbox và soft-limiter WAV. Trả verdict PASS hoặc NEED_TIER2."}, "position": {"x": 1160, "y": 260}},
        {"id": "if-tier1", "type": "if", "label": "Tầng 1 sửa đạt?", "config": {"field": "verdict", "operator": "is", "value": "PASS"}, "position": {"x": 1440, "y": 260}},
        {"id": "agent-t2-replay", "type": "agent", "label": "Tầng 2: Partial Replay (N<=2)", "config": {"prompt": "Giữ cache SHA-256 node đạt, chỉ tái sinh node hỏng với bản vá reference_weight=0.88 hoặc đổi model dự phòng. Ngắt cứng tại max_auto_retries=2."}, "position": {"x": 1720, "y": 420}},
        {"id": "if-breaker", "type": "if", "label": "Đạt trước trần 2/2?", "config": {"field": "verdict", "operator": "is", "value": "PASS"}, "position": {"x": 2000, "y": 420}},
        {"id": "agent-hitl", "type": "agent", "label": "Bàn giao duyệt tay HITL", "config": {"prompt": "Tổng hợp ảnh khoanh vùng đỏ bbox, lịch sử 2 vòng thử và xuất out/qa-report.json schema vita-qa-report/v2 cho người duyệt."}, "position": {"x": 2280, "y": 540}},
        {"id": "agent-handover", "type": "agent", "label": "Chốt xuất bản & nhãn AI", "config": {"prompt": "Lưu thành phẩm đạt chuẩn kèm biên bản kiểm định 0 credit và nhãn miễn trừ AI vào Thư viện."}, "position": {"x": 2280, "y": 160}},
    ]
    edges = [
        {"id": "e1", "from": "ask-brief", "to": "agent-t0-sanitize"},
        {"id": "e2", "from": "media-anchor", "to": "agent-t0-sanitize"},
        {"id": "e3", "from": "agent-t0-sanitize", "to": "if-pregen"},
        {"id": "e4", "from": "if-pregen", "to": "image-gen", "port": "then"},
        {"id": "e5", "from": "if-pregen", "to": "speech-vo", "port": "then"},
        {"id": "e6", "from": "if-pregen", "to": "agent-hitl", "port": "else"},
        {"id": "e7", "from": "image-gen", "to": "agent-t1-repair"},
        {"id": "e8", "from": "speech-vo", "to": "agent-t1-repair"},
        {"id": "e9", "from": "agent-t1-repair", "to": "if-tier1"},
        {"id": "e10", "from": "if-tier1", "to": "agent-handover", "port": "then"},
        {"id": "e11", "from": "if-tier1", "to": "agent-t2-replay", "port": "else"},
        {"id": "e12", "from": "agent-t2-replay", "to": "if-breaker"},
        {"id": "e13", "from": "if-breaker", "to": "agent-handover", "port": "then"},
        {"id": "e14", "from": "if-breaker", "to": "agent-hitl", "port": "else"},
    ]
    return {
        "kind": "pam.workflow",
        "version": 1,
        "exportedAt": "2026-12-24T11:35:00.000Z",
        "workflow": {
            "name": "Day 4 Self-Correcting Creative Pipeline (3 tầng + Breaker N<=2)",
            "description": "Đồ thị chuẩn hóa nối Tầng 0 tiền xử lý, Tầng 1 tự sửa Sandbox 0 credit, Tầng 2 Partial Replay giới hạn 2 lượt và nhánh bàn giao HITL.",
            "graph": {"nodes": nodes, "edges": edges},
        },
    }


def _target_hex_from_swatch(swatch_path: Path, roi_box: tuple[int, int, int, int]) -> str:
    """Lấy mã HEX đại diện thực của swatch rom&nd gốc làm đích hiệu chỉnh màu."""
    with Image.open(swatch_path) as img:
        resized = img.convert("RGB").resize((640, 640), Image.Resampling.LANCZOS)
    arr = np.asarray(resized)
    x1, y1, x2, y2 = roi_box
    roi = arr[y1:y2, x1:x2]
    hsv = np.asarray(Image.fromarray(roi).convert("HSV"))
    mask = hsv[..., 1] >= 45
    med_rgb = np.median(roi[mask], axis=0) if np.any(mask) else np.median(roi.reshape(-1, 3), axis=0)
    return f"#{int(round(med_rgb[0])):02X}{int(round(med_rgb[1])):02X}{int(round(med_rgb[2])):02X}"


def generate_demo_bundle(public_dir: Path = DEFAULT_PUBLIC_DIR) -> dict[str, Any]:
    """Sinh trọn bộ 7 ca Trước/Sau, WAV, pipeline_report.json và workflow JSON."""
    artifacts_dir = public_dir / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    p_nuca = _require_anchor("packshot_nucadamia_02.jpg")
    p_bare = _require_anchor("packshot_bare_grape_03.jpg")
    p_dotori = _require_anchor("packshot_eat_dotori_13.jpg")
    s_bare = _require_anchor("swatch_bare_grape_03.jpg")
    logo_romand = _require_anchor("logo_romand.png")

    logo_meta = hydrate_logo_polarity(logo_romand)

    # Chuẩn bị tệp đầu vào lỗi tái hiện đúng các sự cố thực tế đã đo
    _make_shopee_before(p_nuca, artifacts_dir / "case_01_shopee_bbox" / "before.png")
    sz_margins = (75, 70, 190, 30)  # TikTok 9:16 tỉ lệ hóa từ 1080x1920 sang 540x960
    sz_bg = (255, 255, 255)
    _make_safezone_before(p_dotori, artifacts_dir / "case_02_safezone_9x16" / "before.png", sz_bg)
    shade_roi = (80, 120, 560, 540)
    target_hex = _target_hex_from_swatch(s_bare, shade_roi)
    _make_shade_before(s_bare, artifacts_dir / "case_03_shade_delta_e" / "before.png", target_hex)
    vsf_text_box = (60, 410, 560, 490)
    _make_vsf_before(artifacts_dir / "case_04_vsf_contrast" / "before.png", vsf_text_box)
    _make_letterbox_before(p_bare, artifacts_dir / "case_05_veo_letterbox" / "before.png")
    _make_clipping_wav(artifacts_dir / "case_06_tts_clipping" / "before.wav")

    # Ca 7 sử dụng packshot thật làm ảnh minh họa bàn giao khoanh vùng HITL
    c7_dir = artifacts_dir / "case_07_geometry_breaker"
    c7_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(p_nuca) as img:
        img.convert("RGB").resize((640, 640), Image.Resampling.LANCZOS).save(c7_dir / "before.png", format="PNG")

    cases_cfg: list[dict[str, Any]] = [
        {
            "id": "case_01_shopee_bbox",
            "short_label": "1. Shopee 1:1",
            "title": "Phóng và căn giữa sản phẩm Shopee Mall 1:1",
            "origin": "Day 1 (rom&nd Lượt 5): chủ thể nhỏ trên nền trắng 1:1",
            "threshold_label": "Cạnh >= 60%",
            "credits_naive": 380.0,
            "spec": {"kind": "shopee_1x1", "canvas_size": 800, "min_span_ratio": 0.60},
            "metric_formatter": lambda m: f"Cạnh: {m['span_pct']:.1f}% (DT {m['bbox_area_pct']:.1f}%)",
        },
        {
            "id": "case_02_safezone_9x16",
            "short_label": "2. Safe-Zone 9:16",
            "title": "Dịch chuyển bố cục thoát vùng nút TikTok 9:16",
            "origin": "Day 1 (rom&nd Lượt 5): 3/6 ảnh chạm biên phải và đáy",
            "threshold_label": "0% bị che",
            "credits_naive": 380.0,
            "spec": {"kind": "safezone_9x16", "margins": sz_margins, "bg_color": sz_bg},
            "metric_formatter": lambda m: f"Bị che: {m['overlap_pct']:.1f}%",
        },
        {
            "id": "case_03_shade_delta_e",
            "short_label": "3. Màu CIE ΔE00",
            "title": "Hiệu chỉnh sắc son rom&nd #03 Bare Grape",
            "origin": "Day 1 (rom&nd Lượt 5): ΔE00 swatch lệch 3,28 đến 8,38",
            "threshold_label": "ΔE00 <= 3,0",
            "credits_naive": 380.0,
            "spec": {"kind": "shade_color", "roi_box": shade_roi, "target_hex": target_hex, "max_delta_e00": 3.0},
            "metric_formatter": lambda m: f"ΔE00: {m['delta_e00']:.2f}",
        },
        {
            "id": "case_04_vsf_contrast",
            "short_label": "4. Tương phản VSF",
            "title": "Sửa chìm chữ trắng và khối màu lạc thương hiệu",
            "origin": "Challenge 0: logo UUID chưa gắn cực sáng tối, nền sáng chìm chữ",
            "threshold_label": "WCAG >= 4,5:1, lệch <= 15%",
            "credits_naive": 380.0,
            "spec": {"kind": "vsf_key_visual", "text_box": vsf_text_box, "palette": VSF_BRAND_PALETTE},
            "metric_formatter": lambda m: f"WCAG {m['wcag_contrast']:.1f}:1, lệch {m['off_brand_pct']:.0f}%",
        },
        {
            "id": "case_05_veo_letterbox",
            "short_label": "5. Viền đen 9:16",
            "title": "Xóa dải letterbox đen trên khung hình dọc Veo",
            "origin": "Day 1 (rom&nd Lượt 5): nội dung video chỉ cao 70,3% khung 9:16",
            "threshold_label": "Viền <= 2%",
            "credits_naive": 1000.0,
            "spec": {"kind": "veo_letterbox"},
            "metric_formatter": lambda m: f"Viền đen: {m['letterbox_pct']:.1f}%",
        },
        {
            "id": "case_07_geometry_breaker",
            "short_label": "7. Cầu chì nắp vòm",
            "title": "Lỗi hình học nắp vòm và ngắt vòng lặp 2/2",
            "origin": "Day 1 (Lượt 5 Video 02 đổi nắp vòm) & Challenge 0 (lặp 38 bước)",
            "threshold_label": ">= 0,85 hoặc dừng 2/2",
            "credits_naive": 4500.0,
            "spec": {"kind": "geometry_check", "defect_bbox": (210, 65, 430, 320), "geometry_score": 0.41},
            "metric_formatter": lambda m: f"Hình học: {m['geometry_score']}",
        },
    ]

    results: list[dict[str, Any]] = []
    for cfg in cases_cfg[:5]:
        results.append(run_image_case(cfg, artifacts_dir / cfg["id"]))

    audio_cfg = {
        "id": "case_06_tts_clipping",
        "short_label": "6. Audio clipping",
        "title": "Lọc chỉ dẫn giọng Tầng 0 và khử méo cắt biên WAV",
        "origin": "Challenge 0 (-0,45 dBFS) & Day 2 P2 (TTS đọc nhầm chỉ dẫn, lặp 35,8x)",
        "brief": {
            "prompt": "Tạo video 9:16 giới thiệu VinSmart Future",
            "first_frame_aspect_ratio": "9:16",
            "video_aspect_ratio": "1:1",
            "tts_script": "[đọc chậm, giọng trầm] VinSmart Future trị dứt điểm nỗi lo gián đoạn vận hành.",
            "background_luminance": 0.12,
        },
    }
    results.append(run_audio_case(audio_cfg, artifacts_dir / audio_cfg["id"]))
    results.append(run_image_case(cases_cfg[5], artifacts_dir / cases_cfg[5]["id"]))

    # Xuất thêm tệp sơ đồ workflow chuẩn Vita Dream
    workflow_json = _build_pam_workflow_json()
    workflow_path = public_dir / "day4_self_correcting_workflow.json"
    workflow_path.write_text(json.dumps(workflow_json, ensure_ascii=False, indent=2), encoding="utf-8")

    report = {
        "schema_version": "day4-self-correct/v1",
        "generated_date": "2026-12-24",
        "brand_manifest_preview": logo_meta,
        "summary": compute_economics_summary(results),
        "defect_harness_map": DEFECT_HARNESS_MAP,
        "cases": results,
    }
    report_path = public_dir / "pipeline_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> None:
    """Chạy xây dựng dữ liệu demo và in tóm tắt định lượng từng ca."""
    report = generate_demo_bundle(DEFAULT_PUBLIC_DIR)
    s = report["summary"]
    print(f"Đã xuất báo cáo Day 4: {DEFAULT_PUBLIC_DIR / 'pipeline_report.json'}")
    print(f"Tổng ca: {s['total_cases']} | Tự sửa Tầng 1: {s['tier1_auto_fixed']} | Bàn giao HITL (2/2): {s['tier2_hitl_escalated']}")
    print(f"Credit: lặp mù {s['total_credits_naive']} -> pipeline {s['total_credits_pipeline']} (giảm {s['credits_savings_pct']}%)")
    for c in report["cases"]:
        print(f"- {c['short_label']}: {c['before_metric_label']} -> {c['after_metric_label']} | {c['final_status']} | {c['elapsed_ms']} ms")


if __name__ == "__main__":
    main()
