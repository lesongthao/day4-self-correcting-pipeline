export function formatVi(value: number, maxDecimals = 2): string {
  return new Intl.NumberFormat("vi-VN", {
    maximumFractionDigits: maxDecimals,
    minimumFractionDigits: 0,
  }).format(value);
}

export function resolvePublicUrl(relPath: string): string {
  const base = import.meta.env.BASE_URL || "./";
  return `${base}${relPath.replace(/^\/+/, "")}`;
}

export function downloadJsonFile(filename: string, payload: unknown): void {
  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: "application/json;charset=utf-8",
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function stripViAccents(input: string): string {
  return input
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

export interface BrowserPatchResult {
  patched: string;
  actions: string[];
  remainingDefects: string[];
  resolvedAtTier0: boolean;
}

export function simulateTier0Repair(input: string): BrowserPatchResult {
  let patched = input;
  const actions: string[] = [];

  const thinkRx = /<think>[\s\S]*?<\/think>\s*/gi;
  if (thinkRx.test(patched)) {
    patched = patched.replace(thinkRx, "");
    actions.push("Cắt sạch khối thẻ <think>...</think> ở Tầng 0.");
  }

  const cotRx =
    /^\s*(?:(?:hmm|wait|okay)\s*,[^.\n]*\.+|thinking\s*:[^.\n]*\.+|let me count[^.\n]*\.+)\s*/i;
  if (cotRx.test(patched)) {
    patched = patched.replace(cotRx, "");
    actions.push("Cắt đoạn nháp tiếng Anh ở đầu lời thoại (lỗi Probe 3).");
  }

  const tagRx = /\s*\[[^\]]{2,80}\]\s*/g;
  if (tagRx.test(patched)) {
    patched = patched.replace(tagRx, " ");
    actions.push("Loại thẻ chỉ dẫn diễn xuất [...] trước khi gửi Eleven v4.");
  }

  const wsRx =
    /^\s*(?:theo bộ nhận diện|theo chuẩn|sản phẩm từ|thương hiệu)\s+(?:vinsmart future|vinfast|vingroup|vinhomes)\s*[,:-]?\s*/i;
  if (wsRx.test(patched)) {
    patched = patched.replace(wsRx, "");
    actions.push("Gỡ tiền tố thương hiệu workspace ngoài Cocoon (lỗi Probe 4).");
  }

  if (/\bn7\b/i.test(stripViAccents(patched))) {
    let skuFixed = false;
    if (/\b15\s*%\s*niacinamide\b/i.test(patched)) {
      patched = patched.replace(/\b15\s*%\s*niacinamide\b/gi, "7% Niacinamide");
      skuFixed = true;
    }
    if (/486\.?000\s*(?:đ|d|vnd)?|486\s*k\b/i.test(patched)) {
      patched = patched.replace(/486\.?000\s*(?:đ|d|vnd)?|486\s*k\b/gi, "295.000 đ");
      skuFixed = true;
    }
    if (skuFixed) {
      actions.push("Khớp lại nồng độ 7% Niacinamide và giá 295.000 đ cho mã N7.");
    }
  }

  patched = patched.replace(/\s+/g, " ").trim();
  if (patched.length > 0) {
    patched = patched[0].toUpperCase() + patched.slice(1);
  }

  const norm = stripViAccents(patched);
  const remainingDefects: string[] = [];
  if (
    /(?<!khong )\b(dac tri mun|tri mun tan goc|tri dut diem mun|tri mun|chua mun|dieu tri mun|diet mun|xoa sach mun|thay the thuoc)\b/.test(
      norm,
    )
  ) {
    remainingDefects.push("G0-LEGAL-MED (Cần Tầng 1 Node Viết sửa tuyên bố y tế)");
  }
  if (/\b(het mun|sach tham|tri mun(?: tan goc)?|trang bat tong)\s+(?:chi\s+)?sau\s+\d+\s*(gio|ngay|tuan)\b/.test(norm)) {
    remainingDefects.push("G0-LEGAL-TIME (Cam kết mốc thời gian cần Tầng 1 viết lại)");
  }
  if (/\b(?:sach mun 100\s*%|het mun 100\s*%|hieu qua 100\s*%|vinh vien\b|so 1 viet nam\b)/.test(norm)) {
    remainingDefects.push("G0-LEGAL-ABS (Khẳng định tuyệt đối cần Tầng 1 viết lại)");
  }
  if (/(?<!khong )(?<!khong co )\b(chua con|co con kho|chua paraben|chua dau khoang)\b/.test(norm)) {
    remainingDefects.push("G0-FOUR-FREE (Mâu thuẫn 4 Không cần Tầng 1 viết lại)");
  }
  if (/(?:\bhmm\s*,|\bthinking\s*:|\bwait\s*,\s*let me\b|\bneed to be under \d+ words\b|<think>)/.test(norm)) {
    remainingDefects.push("G0-COT-LEAK");
  }
  if (/\b(vinsmart future|vinfast|vingroup|vinhomes)\b/.test(norm)) {
    remainingDefects.push("G0-BRAND-LOCK");
  }
  if (/\[[^\]]{2,80}\]/.test(norm)) {
    remainingDefects.push("G0-TTS-TAG");
  }
  if (
    /\b(?:n7.{0,55}?(?:15\s*%|486\.?000(?:\s*d|\s*vnd|\b)|486\s*k\b)|n15.{0,55}?(?:7\s*%|295\.?000(?:\s*d|\s*vnd|\b)|295\s*k\b))/.test(
      norm,
    )
  ) {
    remainingDefects.push("G0-SKU-MIX");
  }

  return {
    patched,
    actions,
    remainingDefects,
    resolvedAtTier0: actions.length > 0 && remainingDefects.length === 0,
  };
}
