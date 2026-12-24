"""Các hàm đo lường tín hiệu ảnh, màu sắc và âm thanh xác định (0 credit LLM).

Tái sử dụng công thức chuẩn từ Challenge 0 (WCAG 2.1, CIE L*a*b* D65, True Peak)
và Day 1 rom&nd (CIEDE2000 theo Sharma, Wu & Dalal 2005). Chỉ dùng Pillow, NumPy
và thư viện chuẩn Python để chạy trực tiếp trong Sandbox Vita Dream.
"""

from __future__ import annotations

import math
import wave
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

# Bộ 8 vector chuẩn trích từ Bảng 1 Sharma, Wu & Dalal (2005), Color Res. Appl. 30(1):21-30
CIEDE2000_TEST_VECTORS: tuple[dict[str, Any], ...] = (
    {"id": "SWD-01", "lab1": (50.0000, 2.6772, -79.7751), "lab2": (50.0000, 0.0000, -82.7485), "expected": 2.0425},
    {"id": "SWD-02", "lab1": (50.0000, 3.1571, -77.2803), "lab2": (50.0000, 0.0000, -82.7485), "expected": 2.8615},
    {"id": "SWD-07", "lab1": (50.0000, 0.0000, 0.0000), "lab2": (50.0000, -1.0000, 2.0000), "expected": 2.3669},
    {"id": "SWD-10", "lab1": (50.0000, 2.5000, 0.0000), "lab2": (73.0000, 25.0000, -18.0000), "expected": 27.1492},
    {"id": "SWD-16", "lab1": (50.0000, -1.3802, -84.2814), "lab2": (50.0000, 0.0000, -82.7485), "expected": 1.0000},
    {"id": "SWD-20", "lab1": (50.0000, 2.4900, -0.0010), "lab2": (50.0000, -2.4900, 0.0009), "expected": 7.1792},
    {"id": "SWD-24", "lab1": (50.0000, 2.5000, 0.0000), "lab2": (50.0000, 0.0000, -2.5000), "expected": 4.3065},
    {"id": "SWD-34", "lab1": (60.2574, -34.0099, 36.2677), "lab2": (60.4626, -34.1751, 39.4387), "expected": 1.2644},
)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Chuyển mã màu HEX (#RRGGBB) sang bộ 3 RGB nguyên [0..255]."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Mã màu HEX không hợp lệ: {hex_color!r}")
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def rgb_to_hex(rgb: tuple[int, int, int] | np.ndarray) -> str:
    """Chuyển bộ 3 RGB sang chuỗi mã HEX chữ hoa (#RRGGBB)."""
    r, g, b = (int(np.clip(round(float(rgb[i])), 0, 255)) for i in range(3))
    return f"#{r:02X}{g:02X}{b:02X}"


def relative_luminance(rgb: np.ndarray) -> np.ndarray:
    """Tính độ chói tương đối theo chuẩn WCAG 2.1 từ mảng RGB [0..255]."""
    channel = np.clip(np.asarray(rgb, dtype=np.float64) / 255.0, 0.0, 1.0)
    linear = np.where(
        channel <= 0.03928,
        channel / 12.92,
        np.power((channel + 0.055) / 1.055, 2.4),
    )
    return 0.2126 * linear[..., 0] + 0.7152 * linear[..., 1] + 0.0722 * linear[..., 2]


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Chuyển mảng RGB [0..255] sang không gian CIE L*a*b* (nguồn sáng chuẩn D65)."""
    c = np.clip(np.asarray(rgb, dtype=np.float64) / 255.0, 0.0, 1.0)
    lin = np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))
    x = (lin[..., 0] * 0.4124564 + lin[..., 1] * 0.3575761 + lin[..., 2] * 0.1804375) / 0.95047
    y = (lin[..., 0] * 0.2126729 + lin[..., 1] * 0.7151522 + lin[..., 2] * 0.0721750) / 1.00000
    z = (lin[..., 0] * 0.0193339 + lin[..., 1] * 0.1191920 + lin[..., 2] * 0.9503041) / 1.08883

    delta = 6.0 / 29.0
    eps = delta**3
    kappa = 1.0 / (3.0 * delta * delta)

    def _f(t: np.ndarray) -> np.ndarray:
        return np.where(t > eps, np.cbrt(t), kappa * t + 4.0 / 29.0)

    fx, fy, fz = _f(x), _f(y), _f(z)
    l_star = 116.0 * fy - 16.0
    a_star = 500.0 * (fx - fy)
    b_star = 200.0 * (fy - fz)
    return np.stack([l_star, a_star, b_star], axis=-1)


def lab_to_rgb(lab: np.ndarray) -> np.ndarray:
    """Chuyển ngược mảng CIE L*a*b* (D65) về mảng sRGB uint8 [0..255]."""
    arr = np.asarray(lab, dtype=np.float64)
    fy = (arr[..., 0] + 16.0) / 116.0
    fx = arr[..., 1] / 500.0 + fy
    fz = fy - arr[..., 2] / 200.0

    delta = 6.0 / 29.0

    def _finv(t: np.ndarray) -> np.ndarray:
        return np.where(t > delta, t**3, 3.0 * (delta**2) * (t - 4.0 / 29.0))

    x = _finv(fx) * 0.95047
    y = _finv(fy) * 1.00000
    z = _finv(fz) * 1.08883

    # Ma trận chuyển ngược XYZ D65 sang tuyến tính sRGB
    lin_r = x * 3.2404542 + y * -1.5371385 + z * -0.4985314
    lin_g = x * -0.9692660 + y * 1.8760108 + z * 0.0415560
    lin_b = x * 0.0556434 + y * -0.2040259 + z * 1.0572252
    lin = np.clip(np.stack([lin_r, lin_g, lin_b], axis=-1), 0.0, 1.0)
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)
    return np.clip(np.rint(srgb * 255.0), 0, 255).astype(np.uint8)


def _hue_angle_deg(a_prime: float, b_star: float) -> float:
    """Tính góc sắc thái h' thuộc [0, 360) theo Sharma-Wu-Dalal (2005)."""
    if a_prime == 0.0 and b_star == 0.0:
        return 0.0
    angle = math.degrees(math.atan2(b_star, a_prime))
    return angle + 360.0 if angle < 0.0 else angle


def ciede2000(
    lab1: tuple[float, float, float],
    lab2: tuple[float, float, float],
    kl: float = 1.0,
    kc: float = 1.0,
    kh: float = 1.0,
) -> float:
    """Tính khoảng cách màu CIEDE2000 giữa hai điểm CIE L*a*b*."""
    l1, a1, b1 = lab1
    l2, a2, b2 = lab2
    c1_ab = math.hypot(a1, b1)
    c2_ab = math.hypot(a2, b2)
    c_bar_ab = 0.5 * (c1_ab + c2_ab)
    c_bar_ab7 = c_bar_ab**7
    g_factor = 0.5 * (1.0 - math.sqrt(c_bar_ab7 / (c_bar_ab7 + 25.0**7)))

    a1_p = (1.0 + g_factor) * a1
    a2_p = (1.0 + g_factor) * a2
    c1_p = math.hypot(a1_p, b1)
    c2_p = math.hypot(a2_p, b2)
    h1_p = _hue_angle_deg(a1_p, b1)
    h2_p = _hue_angle_deg(a2_p, b2)

    dl_p = l2 - l1
    dc_p = c2_p - c1_p
    if c1_p * c2_p == 0.0:
        dh_p = 0.0
    else:
        dh_raw = h2_p - h1_p
        if abs(dh_raw) <= 180.0:
            dh_p = dh_raw
        elif dh_raw > 180.0:
            dh_p = dh_raw - 360.0
        else:
            dh_p = dh_raw + 360.0
    d_big_h_p = 2.0 * math.sqrt(c1_p * c2_p) * math.sin(math.radians(dh_p * 0.5))

    l_bar_p = 0.5 * (l1 + l2)
    c_bar_p = 0.5 * (c1_p + c2_p)
    if c1_p * c2_p == 0.0:
        h_bar_p = h1_p + h2_p
    elif abs(h1_p - h2_p) <= 180.0:
        h_bar_p = 0.5 * (h1_p + h2_p)
    elif h1_p + h2_p < 360.0:
        h_bar_p = 0.5 * (h1_p + h2_p + 360.0)
    else:
        h_bar_p = 0.5 * (h1_p + h2_p - 360.0)

    t_term = (
        1.0
        - 0.17 * math.cos(math.radians(h_bar_p - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * h_bar_p))
        + 0.32 * math.cos(math.radians(3.0 * h_bar_p + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * h_bar_p - 63.0))
    )
    d_theta = 30.0 * math.exp(-(((h_bar_p - 275.0) / 25.0) ** 2))
    c_bar_p7 = c_bar_p**7
    r_c = 2.0 * math.sqrt(c_bar_p7 / (c_bar_p7 + 25.0**7))
    s_l = 1.0 + (0.015 * ((l_bar_p - 50.0) ** 2)) / math.sqrt(20.0 + ((l_bar_p - 50.0) ** 2))
    s_c = 1.0 + 0.045 * c_bar_p
    s_h = 1.0 + 0.015 * c_bar_p * t_term
    r_t = -math.sin(math.radians(2.0 * d_theta)) * r_c

    return math.sqrt(
        (dl_p / (kl * s_l)) ** 2
        + (dc_p / (kc * s_c)) ** 2
        + (d_big_h_p / (kh * s_h)) ** 2
        + r_t * (dc_p / (kc * s_c)) * (d_big_h_p / (kh * s_h))
    )


def measure_wcag_contrast(rgb: np.ndarray, box: tuple[int, int, int, int]) -> float:
    """Đo tỷ lệ tương phản WCAG 2.1 giữa phân vị sáng P99 (chữ mảnh) và tối P05 (nền)."""
    h, w = rgb.shape[:2]
    x1, y1, x2, y2 = box
    roi = rgb[max(y1, 0) : min(y2, h), max(x1, 0) : min(x2, w)]
    if roi.size == 0:
        return 1.0
    lum = relative_luminance(roi)
    p99 = float(np.percentile(lum, 99))
    p05 = float(np.percentile(lum, 5))
    return round((p99 + 0.05) / (p05 + 0.05), 2)


def measure_off_brand_ratio(
    rgb: np.ndarray,
    palette: dict[str, str],
    delta_e_threshold: float = 28.0,
) -> tuple[float, float]:
    """Đo tỷ lệ điểm ảnh bão hòa (S > 90) lệch bảng màu thương hiệu theo CIE76."""
    hsv = np.asarray(Image.fromarray(rgb).convert("HSV"))
    sat_mask = hsv[..., 1] > 90
    if not np.any(sat_mask):
        return (0.0, 0.0)
    total_sat = int(np.sum(sat_mask))
    step = max(1, total_sat // 2500)
    sampled_rgb = rgb[sat_mask][::step]
    sampled_lab = rgb_to_lab(sampled_rgb)
    palette_rgb = np.array([hex_to_rgb(v) for v in palette.values()], dtype=np.float64)
    palette_lab = rgb_to_lab(palette_rgb)
    dists = np.linalg.norm(sampled_lab[:, None, :] - palette_lab[None, :, :], axis=-1)
    min_de = np.min(dists, axis=1)
    return (round(float(np.mean(min_de > delta_e_threshold)) * 100.0, 1), round(float(np.median(min_de)), 1))


def measure_object_bbox(
    rgb: np.ndarray,
    bg_color: tuple[int, int, int] | None = None,
    color_tol: float = 18.0,
) -> tuple[tuple[int, int, int, int], float, tuple[float, float, float]]:
    """Phát hiện bounding box chủ thể tách khỏi nền đồng nhất và tỷ lệ diện tích."""
    h, w = rgb.shape[:2]
    corners = np.array([rgb[4, 4], rgb[4, w - 5], rgb[h - 5, 4], rgb[h - 5, w - 5]], dtype=np.float64)
    ref_bg = np.array(bg_color, dtype=np.float64) if bg_color is not None else np.median(corners, axis=0)
    diff = np.linalg.norm(rgb.astype(np.float64) - ref_bg[None, None, :], axis=-1)
    mask = diff > color_tol
    ys, xs = np.where(mask)
    if xs.size == 0 or ys.size == 0:
        return ((0, 0, w, h), 0.0, (float(ref_bg[0]), float(ref_bg[1]), float(ref_bg[2])))
    bbox = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    area_ratio = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]) / float(max(w * h, 1))
    return (bbox, round(area_ratio, 4), (float(ref_bg[0]), float(ref_bg[1]), float(ref_bg[2])))


def measure_safe_zone_overlap(
    content_bbox: tuple[int, int, int, int],
    width: int,
    height: int,
    margins: tuple[int, int, int, int],
) -> tuple[float, list[str]]:
    """Đo % diện tích vùng nội dung bị lấn vào dải giao diện bị che (top, right, bottom, left)."""
    top_m, right_m, bottom_m, left_m = margins
    cx1, cy1, cx2, cy2 = content_bbox
    total_area = max((cx2 - cx1) * (cy2 - cy1), 1)
    sx1, sy1, sx2, sy2 = left_m, top_m, width - right_m, height - bottom_m
    ix1, iy1 = max(cx1, sx1), max(cy1, sy1)
    ix2, iy2 = min(cx2, sx2), min(cy2, sy2)
    safe_area = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    overlap_pct = round((1.0 - safe_area / float(total_area)) * 100.0, 2)

    violated: list[str] = []
    if cy1 < top_m:
        violated.append(f"trên ({cy1}<{top_m}px)")
    if cy2 > height - bottom_m:
        violated.append(f"dưới ({cy2}>{height - bottom_m}px)")
    if cx1 < left_m:
        violated.append(f"trái ({cx1}<{left_m}px)")
    if cx2 > width - right_m:
        violated.append(f"phải ({cx2}>{width - right_m}px)")
    return (max(0.0, overlap_pct), violated)


def measure_letterbox_bars(rgb: np.ndarray, dark_threshold: float = 20.0) -> dict[str, Any]:
    """Đo độ dày dải viền đen letterbox phía trên và phía dưới khung hình dọc."""
    h = rgb.shape[0]
    row_mean = np.mean(rgb.astype(np.float64), axis=(1, 2))
    row_std = np.std(rgb.astype(np.float64), axis=(1, 2))
    is_bar = (row_mean < dark_threshold) & (row_std < 12.0)

    top_px = 0
    for val in is_bar:
        if val:
            top_px += 1
        else:
            break
    bottom_px = 0
    for val in is_bar[::-1]:
        if val:
            bottom_px += 1
        else:
            break

    total_bar_px = min(top_px + bottom_px, h)
    return {
        "top_bar_px": top_px,
        "bottom_bar_px": bottom_px,
        "letterbox_pct": round((total_bar_px / float(max(h, 1))) * 100.0, 2),
        "content_height_pct": round(((h - total_bar_px) / float(max(h, 1))) * 100.0, 2),
    }


def measure_median_saturated_lab(
    rgb: np.ndarray,
    roi_box: tuple[int, int, int, int],
    min_saturation: int = 45,
) -> tuple[float, float, float]:
    """Tính giá trị CIE L*a*b* trung vị của phần điểm ảnh có màu bão hòa trong ROI."""
    h, w = rgb.shape[:2]
    x1, y1, x2, y2 = roi_box
    roi = rgb[max(y1, 0) : min(y2, h), max(x1, 0) : min(x2, w)]
    hsv = np.asarray(Image.fromarray(roi).convert("HSV"))
    mask = hsv[..., 1] >= min_saturation
    pixels = roi[mask] if np.any(mask) else roi.reshape(-1, 3)
    labs = rgb_to_lab(pixels)
    med = np.median(labs, axis=0)
    return (float(med[0]), float(med[1]), float(med[2]))


def measure_wav_signal(wav_path: Path) -> dict[str, Any]:
    """Đọc tệp WAV 16-bit PCM và đo True Peak (dBFS), RMS (dBFS), tỷ lệ khoảng lặng."""
    with wave.open(str(wav_path), "rb") as wf:
        sample_rate = wf.getframerate()
        channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)
    if sampwidth != 2:
        raise ValueError(f"Chỉ hỗ trợ WAV 16-bit PCM, nhận {sampwidth * 8}-bit.")

    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    if channels > 1:
        samples = samples.reshape(-1, channels).mean(axis=1)

    duration_s = n_frames / float(max(sample_rate, 1))
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    peak_dbfs = 20.0 * math.log10(max(peak, 1e-9))
    rms = float(np.sqrt(np.mean(samples**2))) if samples.size else 0.0
    rms_dbfs = 20.0 * math.log10(max(rms, 1e-9))
    clipped_samples = int(np.sum(np.abs(samples) >= 0.891))  # vượt -1.0 dBFS

    frame_len = max(int(sample_rate * 0.05), 1)
    trimmed = samples[: (samples.size // frame_len) * frame_len].reshape(-1, frame_len)
    frame_rms = np.sqrt(np.mean(trimmed**2, axis=1)) if trimmed.size else np.array([0.0])
    silence_ratio = float(np.mean(frame_rms < 10.0 ** (-45.0 / 20.0)))

    return {
        "sample_rate_hz": sample_rate,
        "duration_s": round(duration_s, 2),
        "peak_dbfs": round(peak_dbfs, 2),
        "rms_dbfs": round(rms_dbfs, 2),
        "silence_ratio": round(silence_ratio, 4),
        "clipped_samples": clipped_samples,
        "samples": samples,
    }
