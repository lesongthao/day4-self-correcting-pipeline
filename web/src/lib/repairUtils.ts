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

  const cotRx = /^\s*(?:hmm,\s*need to be under \d+ words\.*|wait,\s*let me[^.\n]*\.+)\s*/i;
  if (cotRx.test(patched)) {
    patched = patched.replace(cotRx, "");
    actions.push("Cắt đoạn nháp tiếng Anh ở đầu lời thoại (lỗi Probe 3).");
  }

  const tagRx = /\s*\[[^\]]{2,80}\]\s*/g;
  if (tagRx.test(patched)) {
    patched = patched.replace(tagRx, " ");
    actions.push("Loại thẻ chỉ dẫn diễn xuất [...] trước khi gửi Eleven v4.");
  }

  const wsRx = /theo bộ nhận diện\s+vinsmart future\s*,?\s*/gi;
  if (wsRx.test(patched)) {
    patched = patched.replace(wsRx, "");
    actions.push("Gỡ tiền tố thương hiệu workspace Vinsmart Future (lỗi Probe 4).");
  }

  const skuRx = /15\s*%\s*niacinamide\s+giá niêm yết\s+486\.?000\s*đ/gi;
  if (skuRx.test(patched) && stripViAccents(patched).includes("n7")) {
    patched = patched.replace(skuRx, "7% Niacinamide giá niêm yết 295.000 đ");
    actions.push("Khớp lại nồng độ 7% Niacinamide và giá 295.000 đ cho mã N7.");
  }

  patched = patched.replace(/\s+/g, " ").trim();
  if (patched.length > 0) {
    patched = patched[0].toUpperCase() + patched.slice(1);
  }

  const norm = stripViAccents(patched);
  const remainingDefects: string[] = [];
  if (/\b(dac tri mun|tri mun tan goc|tri mun|chua mun|het mun 100\s*%)/.test(norm)) {
    remainingDefects.push("G0-LEGAL-MED (Cần Tầng 1 Node Viết sửa tuyên bố y tế)");
  }
  if (/\b(vinsmart future|vinfast|vingroup)\b/.test(norm)) {
    remainingDefects.push("G0-BRAND-LOCK");
  }
  if (/\[[^\]]{2,80}\]/.test(norm)) {
    remainingDefects.push("G0-TTS-TAG");
  }

  return {
    patched,
    actions,
    remainingDefects,
    resolvedAtTier0: actions.length > 0 && remainingDefects.length === 0,
  };
}
