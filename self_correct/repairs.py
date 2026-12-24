"""6 toán tử tự sửa lỗi xác định Tầng 1 chạy thật trên tệp ảnh và WAV (0 credit LLM).

Mỗi hàm biến đổi trực tiếp tệp đầu vào lỗi thành tệp đầu ra đạt chuẩn bằng
Pillow, NumPy và thư viện wave chuẩn Python để trình duyệt hiển thị Trước/Sau thật.
"""

from __future__ import annotations

import math
import time
import wave
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .metrics import (
    hex_to_rgb,
    lab_to_rgb,
    measure_letterbox_bars,
    measure_median_saturated_lab,
    measure_object_bbox,
    measure_wav_signal,
    rgb_to_lab,
)


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Nạp phông chữ hỗ trợ tiếng Việt có sẵn trên Windows/Linux, dự phòng mặc định."""
    candidates = (
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    )
    for path_str in candidates:
        p = Path(path_str)
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def repair_shopee_bbox(
    src_path: Path,
    dst_path: Path,
    canvas_size: int = 800,
    target_fill: float = 0.86,
) -> dict[str, Any]:
    """Cắt sát sản phẩm khỏi nền trắng thừa và phóng căn giữa đạt chuẩn Shopee Mall 1:1."""
    t0 = time.perf_counter()
    with Image.open(src_path) as img:
        rgb_img = img.convert("RGB")
        rgb = np.asarray(rgb_img)

    x1, y1, x2, y2 = measure_object_bbox(rgb, bg_color=(255, 255, 255), color_tol=20.0)[0]
    crop = rgb_img.crop((x1, y1, x2, y2))
    cw, ch = crop.size
    scale = (canvas_size * target_fill) / float(max(cw, ch, 1))
    nw, nh = max(1, int(round(cw * scale))), max(1, int(round(ch * scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (canvas_size, canvas_size), (255, 255, 255))
    paste_x = (canvas_size - nw) // 2
    paste_y = (canvas_size - nh) // 2
    canvas.paste(resized, (paste_x, paste_y))
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst_path, format="PNG", optimize=True)
    return {"operator": "repair_shopee_bbox", "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}


def repair_safe_zone_9x16(
    src_path: Path,
    dst_path: Path,
    margins: tuple[int, int, int, int],
    bg_color: tuple[int, int, int] = (245, 240, 236),
) -> dict[str, Any]:
    """Tách khối nội dung và thu gọn/dịch chuyển trọn vào vùng an toàn 9:16 của nền tảng."""
    t0 = time.perf_counter()
    with Image.open(src_path) as img:
        rgb_img = img.convert("RGB")
        rgb = np.asarray(rgb_img)
        w, h = rgb_img.size

    top_m, right_m, bottom_m, left_m = margins
    x1, y1, x2, y2 = measure_object_bbox(rgb, bg_color=bg_color, color_tol=22.0)[0]
    crop = rgb_img.crop((x1, y1, x2, y2))

    pad = 16
    safe_w = max(w - left_m - right_m - pad * 2, 10)
    safe_h = max(h - top_m - bottom_m - pad * 2, 10)
    scale = min(safe_w / float(max(crop.width, 1)), safe_h / float(max(crop.height, 1)), 1.0)
    nw = max(1, int(round(crop.width * scale)))
    nh = max(1, int(round(crop.height * scale)))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (w, h), bg_color)
    px = left_m + (w - left_m - right_m - nw) // 2
    py = top_m + (h - top_m - bottom_m - nh) // 2
    canvas.paste(resized, (px, py))
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst_path, format="PNG", optimize=True)
    return {"operator": "repair_safe_zone_9x16", "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}


def repair_shade_delta_e00(
    src_path: Path,
    dst_path: Path,
    roi_box: tuple[int, int, int, int],
    target_hex: str,
) -> dict[str, Any]:
    """Hiệu chỉnh màu swatch trong không gian CIE L*a*b* có mask bão hòa mềm để đưa ΔE00 < 2."""
    t0 = time.perf_counter()
    with Image.open(src_path) as img:
        rgb = np.asarray(img.convert("RGB")).copy()

    h, w = rgb.shape[:2]
    x1, y1, x2, y2 = roi_box
    roi = rgb[max(y1, 0) : min(y2, h), max(x1, 0) : min(x2, w)]
    hsv = np.asarray(Image.fromarray(roi).convert("HSV"))
    sat = hsv[..., 1].astype(np.float64)

    measured_lab = np.array(measure_median_saturated_lab(rgb, roi_box, min_saturation=45), dtype=np.float64)
    target_lab = rgb_to_lab(np.array(hex_to_rgb(target_hex), dtype=np.float64))
    shift = target_lab - measured_lab

    # Trọng số mượt theo độ bão hòa kết hợp làm mờ biên ROI để không tạo vệt hộp chữ nhật
    weight_sat = np.clip((sat - 48.0) / 55.0, 0.0, 1.0)
    rh, rw = roi.shape[:2]
    fy = np.minimum(np.arange(rh), rh - 1 - np.arange(rh))
    fx = np.minimum(np.arange(rw), rw - 1 - np.arange(rw))
    feather = np.clip(np.minimum(fy[:, None], fx[None, :]) / 40.0, 0.0, 1.0)
    weight = (weight_sat * feather)[..., None]
    roi_lab = rgb_to_lab(roi)
    adjusted_lab = roi_lab + shift[None, None, :] * weight
    adjusted_rgb = lab_to_rgb(adjusted_lab)

    rgb[max(y1, 0) : min(y2, h), max(x1, 0) : min(x2, w)] = adjusted_rgb
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb).save(dst_path, format="PNG", optimize=True)
    return {"operator": "repair_shade_delta_e00", "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}


def repair_vsf_contrast_and_brand(
    src_path: Path,
    dst_path: Path,
    text_box: tuple[int, int, int, int],
    palette: dict[str, str],
    headline: str = "VinSmart Future: Trí tuệ Việt",
) -> dict[str, Any]:
    """Đưa mảng màu lạc tông về đỏ VSF #EA0029 và bọc scrim tối đạt tương phản WCAG >= 7:1."""
    t0 = time.perf_counter()
    with Image.open(src_path) as img:
        rgb = np.asarray(img.convert("RGB")).copy()

    hsv = np.asarray(Image.fromarray(rgb).convert("HSV"))
    sat_mask = hsv[..., 1] > 90
    if np.any(sat_mask):
        sat_lab = rgb_to_lab(rgb[sat_mask])
        pal_lab = rgb_to_lab(np.array([hex_to_rgb(v) for v in palette.values()], dtype=np.float64))
        dists = np.linalg.norm(sat_lab[:, None, :] - pal_lab[None, :, :], axis=-1)
        off_mask_flat = np.min(dists, axis=1) > 28.0
        target_red = np.array(hex_to_rgb(palette.get("dynamic_red", "#EA0029")), dtype=np.uint8)
        sat_pixels = rgb[sat_mask].copy()
        sat_pixels[off_mask_flat] = target_red
        rgb[sat_mask] = sat_pixels

    canvas = Image.fromarray(rgb)
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = text_box
    draw.rounded_rectangle([x1, y1, x2, y2], radius=12, fill=(14, 15, 20))
    font = _load_font(28)
    draw.text((x1 + 24, y1 + 22), headline, fill=(255, 255, 255), font=font)

    # Nhãn logo đổi sang cực nền tối (logo trắng đặt trên thẻ đen góc phải)
    logo_font = _load_font(18)
    draw.rounded_rectangle([canvas.width - 210, 28, canvas.width - 36, 72], radius=8, fill=(14, 15, 20))
    draw.text((canvas.width - 190, 40), "VSF [dark_bg]", fill=(255, 255, 255), font=logo_font)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst_path, format="PNG", optimize=True)
    return {"operator": "repair_vsf_contrast_and_brand", "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}


def repair_video_letterbox(src_path: Path, dst_path: Path) -> dict[str, Any]:
    """Cắt bỏ dải viền đen letterbox 9:16 và dựng nền mờ toàn khung giữ nguyên chủ thể."""
    t0 = time.perf_counter()
    with Image.open(src_path) as img:
        rgb_img = img.convert("RGB")
        rgb = np.asarray(rgb_img)
        w, h = rgb_img.size

    bars = measure_letterbox_bars(rgb)
    top_px = int(bars["top_bar_px"])
    bot_px = int(bars["bottom_bar_px"])
    crop_bottom = max(top_px + 20, h - bot_px)
    content = rgb_img.crop((0, top_px, w, crop_bottom))

    # Nền lấp đầy toàn khung giữ cùng độ sáng với khung studio (không còn dải đen/xám gắt)
    bg_scale = max(w / float(content.width), h / float(content.height))
    bg_w, bg_h = int(round(content.width * bg_scale)), int(round(content.height * bg_scale))
    bg_full = content.resize((bg_w, bg_h), Image.Resampling.LANCZOS)
    bx, by = (bg_w - w) // 2, (bg_h - h) // 2
    bg_crop = bg_full.crop((bx, by, bx + w, by + h)).filter(ImageFilter.GaussianBlur(radius=30))
    bg_mean = float(np.mean(np.asarray(content, dtype=np.float64)))
    if bg_mean > 190.0:
        bg_arr = np.clip(np.asarray(bg_crop, dtype=np.float64) * 0.94 + 14.0, 0, 255).astype(np.uint8)
    else:
        bg_arr = np.clip(np.asarray(bg_crop, dtype=np.float64) * 0.72 + 24.0, 0, 255).astype(np.uint8)
    canvas = Image.fromarray(bg_arr)

    fg_scale = w / float(content.width)
    fg_h = min(h, int(round(content.height * fg_scale)))
    fg = content.resize((w, fg_h), Image.Resampling.LANCZOS)
    canvas.paste(fg, (0, (h - fg_h) // 2))

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst_path, format="PNG", optimize=True)
    return {"operator": "repair_video_letterbox", "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}


def repair_audio_clipping(
    src_path: Path,
    dst_path: Path,
    target_peak_dbfs: float = -1.8,
) -> dict[str, Any]:
    """Khử cắt biên âm thanh WAV 16-bit bằng bộ giới hạn mềm tanh và chuẩn hóa đỉnh."""
    t0 = time.perf_counter()
    sig = measure_wav_signal(src_path)
    samples: np.ndarray = sig["samples"]
    sr = int(sig["sample_rate_hz"])

    # Soft-limiter dịu để làm tròn đỉnh méo trước khi quy chuẩn về -1,8 dBFS
    soft = np.tanh(samples * 1.15) / math.tanh(1.15)
    peak = float(np.max(np.abs(soft))) if soft.size else 1.0
    target_amp = 10.0 ** (target_peak_dbfs / 20.0)
    normalized = np.clip(soft * (target_amp / max(peak, 1e-9)), -0.99, 0.99)
    pcm = (normalized * 32767.0).astype(np.int16)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(dst_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    return {"operator": "repair_audio_clipping", "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}


def render_waveform_png(wav_path: Path, out_png: Path, title: str, accent_rgb: tuple[int, int, int]) -> None:
    """Vẽ biểu đồ dạng sóng âm thanh thật kèm vạch ngưỡng an toàn -1,0 dBFS."""
    sig = measure_wav_signal(wav_path)
    samples: np.ndarray = sig["samples"]
    w, h = 860, 220
    img = Image.new("RGB", (w, h), (18, 20, 26))
    draw = ImageDraw.Draw(img)

    mid_y = h // 2 + 12
    usable_h = 74
    thresh_amp = 10.0 ** (-1.0 / 20.0)  # -1.0 dBFS
    for sign in (-1, 1):
        ty = int(mid_y + sign * usable_h * thresh_amp)
        for x in range(24, w - 24, 14):
            draw.line([(x, ty), (min(x + 8, w - 24), ty)], fill=(239, 68, 68), width=1)

    bins = w - 48
    chunk = max(1, samples.size // bins)
    for i in range(bins):
        seg = samples[i * chunk : (i + 1) * chunk]
        if seg.size == 0:
            continue
        amp = float(np.max(np.abs(seg)))
        y_top = int(mid_y - amp * usable_h)
        y_bot = int(mid_y + amp * usable_h)
        draw.line([(24 + i, y_top), (24 + i, y_bot)], fill=accent_rgb, width=1)

    draw.text((24, 14), f"{title} | Peak: {sig['peak_dbfs']:.2f} dBFS | RMS: {sig['rms_dbfs']:.2f} dBFS", fill=(241, 245, 249), font=_load_font(16))
    draw.text((w - 190, 14), "Ngưỡng đỏ: -1,0 dBFS", fill=(248, 113, 113), font=_load_font(14))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG", optimize=True)


def annotate_hitl_image(
    src_path: Path,
    dst_path: Path,
    bbox: tuple[int, int, int, int],
    label: str,
) -> None:
    """Vẽ khung khoanh vùng lỗi đỏ kèm nhãn bàn giao duyệt người thật (HITL)."""
    with Image.open(src_path) as img:
        canvas = img.convert("RGB").copy()
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = bbox
    draw.rectangle([x1, y1, x2, y2], outline=(234, 0, 41), width=6)
    banner_y = max(8, y1 - 38)
    draw.rounded_rectangle([x1, banner_y, min(canvas.width - 12, x1 + 360), banner_y + 32], radius=6, fill=(234, 0, 41))
    draw.text((x1 + 10, banner_y + 6), label, fill=(255, 255, 255), font=_load_font(16))
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst_path, format="PNG", optimize=True)
