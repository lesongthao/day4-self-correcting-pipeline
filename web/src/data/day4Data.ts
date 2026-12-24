export interface PipelineStep {
  phase: string;
  status: string;
  elapsed_ms: number;
  credits: number;
  summary: string;
}

export interface DefectItem {
  code: string;
  severity: string;
  metric_value: string | number;
  threshold: string;
  detail: string;
  repair_tier: string;
}

export interface HitlPatch {
  attempt: number;
  model: string;
  reference_weight: number;
  prompt_delta: string;
  estimated_replay_credits: number;
  cache_hits: number;
  cache_total: number;
  verdict: string;
}

export interface HitlPacket {
  schema_version: string;
  decision_node_branch: string;
  attempt: string;
  defect_code: string;
  defect_bbox: number[];
  partial_replay_cache_hits: number;
  partial_replay_cache_total: number;
  cached_node_hashes: Record<string, string>;
  patches_tried: HitlPatch[];
}

export interface PreflightInfo {
  elapsed_ms: number;
  sanitized_prompt: string;
  synced_video_ratio: string;
  cleaned_tts_script: string;
  stripped_directives: string[];
  replaced_claims: Array<{ rule: string; from: string; to: string }>;
  chosen_logo_variant: string;
}

export interface RepairCase {
  id: string;
  short_label: string;
  title: string;
  origin: string;
  modality: string;
  data_mode: "REAL_MEASURED" | "SIMULATED_VLM_GATE";
  data_mode_label: string;
  final_status: "AUTO_FIXED_TIER1" | "ESCALATED_HITL_BREAKER";
  decision_node_branch: string;
  defect_code: string;
  before_metric_label: string;
  after_metric_label: string;
  threshold_label: string;
  elapsed_ms: number;
  credits_naive: number;
  credits_pipeline: number;
  before_img: string;
  after_img: string;
  before_audio?: string;
  after_audio?: string;
  preflight?: PreflightInfo;
  hitl_packet?: HitlPacket;
  before_check: {
    status: string;
    defects: DefectItem[];
  };
  after_check: {
    status: string;
    defects: DefectItem[];
  };
  steps: PipelineStep[];
}

export interface HarnessMapRow {
  tier: string;
  operator: string;
  harness_layer: string;
}

export interface PipelineReport {
  schema_version: string;
  generated_date: string;
  summary: {
    total_cases: number;
    tier1_auto_fixed: number;
    tier2_hitl_escalated: number;
    total_credits_naive: number;
    total_credits_pipeline: number;
    credits_savings_pct: number;
    median_tier1_elapsed_ms: number;
    unit_costs_day2: Record<string, number>;
  };
  defect_harness_map: Record<string, HarnessMapRow>;
  cases: RepairCase[];
}

export interface ContinuityStage {
  day: string;
  title: string;
  proposalRef: string;
  outputSummary: string;
  metricHighlight: string;
  liveUrl?: string;
  isCurrent?: boolean;
}

export const CONTINUITY_STAGES: ContinuityStage[] = [
  {
    day: "Challenge 0",
    title: "Kiến trúc phễu 0 credit",
    proposalRef: "Nền móng gốc",
    outputSummary: "Đo phụ phí ẩn trên Vita Dream và dựng PoC kiểm định WCAG, CIE ΔE, True Peak.",
    metricHighlight: "Audio gấp 23 lần render",
  },
  {
    day: "Day 1",
    title: "Playbook rom&nd và DAG",
    proposalRef: "Đề xuất 1: Living Brand",
    outputSummary: "Chạy thật Lượt 3 đến 5 trên 26 node, bắt 6 nhóm lỗi màu, Safe-Zone, Shopee và viền đen.",
    metricHighlight: "47/47 kiểm thử màu đạt",
    liveUrl: "https://lesongthao.github.io/vita-dream-skincare-playbook/",
  },
  {
    day: "Day 2",
    title: "Giải phẫu Agent Harness",
    proposalRef: "Đề xuất 3: Quan sát lõi",
    outputSummary: "Phân tích 69 model, 2 tầng shell, ghi nhớ cá nhân và 5 phép thử tiêu tốn 677 credit.",
    metricHighlight: "TTS lặp 35,8 lần (204 cr)",
    liveUrl: "https://lesongthao.github.io/vita-dream-agent-harness/",
  },
  {
    day: "Day 3",
    title: "Hệ thống đánh giá Video",
    proposalRef: "Đề xuất 5: Eval Harness",
    outputSummary: "Phát hiện lỗi 4 tầng, hiệu chuẩn giám khảo VLM và quy lỗi về đúng tầng kiến trúc.",
    metricHighlight: "κ = 0,87, CPPA giảm 74,7%",
    liveUrl: "https://lesongthao.github.io/day3-branded-video-eval/",
  },
  {
    day: "Day 4",
    title: "Pipeline tự sửa 3 tầng",
    proposalRef: "Hợp nhất Đề xuất 1, 3, 4",
    outputSummary: "Tự sửa thật 6 ca pixel và âm thanh 0 credit, Partial Replay và cầu chì 2/2 bàn giao HITL.",
    metricHighlight: "6/6 tự sửa, tiết kiệm 70,0%",
    isCurrent: true,
  },
];

export const SANITIZER_PRESETS = [
  {
    label: "Mẫu 1: Xung đột tỉ lệ và TTS",
    prompt: "Tạo video 16:9 giới thiệu dòng son bóng mới",
    firstFrameRatio: "9:16",
    videoRatio: "1:1",
    ttsScript: "[đọc chậm, nhấn giọng] Son mới trị dứt điểm môi khô và chữa khỏi 100% nứt nẻ.",
    bgLuma: "dark" as const,
  },
  {
    label: "Mẫu 2: Quảng cáo mỹ phẩm cấm",
    prompt: "Tạo ảnh sản phẩm 1:1 nền trắng cho sàn thương mại",
    firstFrameRatio: "1:1",
    videoRatio: "1:1",
    ttsScript: "[hào hứng] Hết mụn sau 1 đêm, trắng bật tông 100%, bác sĩ khuyên dùng.",
    bgLuma: "light" as const,
  },
  {
    label: "Mẫu 3: Đầu vào sạch chuẩn",
    prompt: "Tạo video 9:16 cận cảnh chất son bóng trên nền studio",
    firstFrameRatio: "9:16",
    videoRatio: "9:16",
    ttsScript: "Sắc hồng tự nhiên, giữ ẩm dịu nhẹ suốt ngày dài.",
    bgLuma: "light" as const,
  },
];

export const WORKFLOW_NODE_OVERVIEW = [
  { id: "ask-brief", role: "Thu thập brief, mã SKU và kênh xuất" },
  { id: "media-anchor", role: "Ảnh neo sản phẩm gốc và logo thương hiệu" },
  { id: "agent-t0-sanitize", role: "Tầng 0: đồng bộ tỉ lệ, lọc chỉ dẫn giọng và claim VN" },
  { id: "if-pregen", role: "Cổng tiền kiểm Đạt / Chuyển HITL" },
  { id: "image-gen, speech-vo", role: "Sinh key visual và giọng đọc từ câu thoại đã lọc" },
  { id: "agent-t1-repair", role: "Tầng 1: chạy toán tử tự sửa Sandbox 0 credit" },
  { id: "if-tier1", role: "Cổng kiểm định sau tự sửa Tầng 1" },
  { id: "agent-t2-replay", role: "Tầng 2: Partial Replay giữ cache hash, ngắt tại N=2" },
  { id: "if-breaker", role: "Cổng cầu chì: Xuất bản hoặc bàn giao duyệt tay" },
  { id: "agent-hitl, agent-handover", role: "Đóng gói ảnh khoanh vùng HITL hoặc lưu Thư viện" },
];

export function formatVnNumber(value: number, decimals = 0): string {
  return value.toLocaleString("vi-VN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function assetUrl(relativePath: string): string {
  const base = import.meta.env.BASE_URL.endsWith("/")
    ? import.meta.env.BASE_URL
    : `${import.meta.env.BASE_URL}/`;
  return `${base}${relativePath.replace(/^\//, "")}`;
}

export function sanitizeOnClient(input: {
  prompt: string;
  firstFrameRatio: string;
  videoRatio: string;
  ttsScript: string;
  bgLuma: "dark" | "light";
}) {
  const actions: Array<{ rule: string; before: string; after: string }> = [];
  let syncedRatio = input.videoRatio;
  if (input.firstFrameRatio !== input.videoRatio) {
    actions.push({
      rule: "Đồng bộ tỉ lệ Video",
      before: `video=${input.videoRatio}, khung đầu=${input.firstFrameRatio}`,
      after: `video=${input.firstFrameRatio}`,
    });
    syncedRatio = input.firstFrameRatio;
  }

  let cleanedPrompt = input.prompt;
  const ratioMatch = input.prompt.match(/\b(16:9|9:16|4:5|1:1|3:4|4:3|21:9)\b/);
  if (ratioMatch && ratioMatch[1] !== syncedRatio) {
    cleanedPrompt = input.prompt.replace(ratioMatch[1], syncedRatio);
    actions.push({
      rule: "Đồng bộ tỉ lệ Prompt",
      before: ratioMatch[1],
      after: syncedRatio,
    });
  }

  const directives = [...input.ttsScript.matchAll(/\[([^\[\]]{2,80})\]/g)].map((m) => m[1]);
  let cleanedTts = input.ttsScript.replace(/\[[^\[\]]{2,80}\]/g, "").replace(/\s{2,}/g, " ").trim();
  if (directives.length > 0) {
    actions.push({
      rule: "Tách chỉ dẫn diễn xuất TTS",
      before: directives.map((d) => `[${d}]`).join(", "),
      after: "Đã gỡ trước khi gọi model giọng nói",
    });
  }

  const claimRules: Array<[RegExp, string]> = [
    [/trị\s+dứt\s+điểm/gi, "hỗ trợ cải thiện"],
    [/chữa\s+khỏi\s+100%/gi, "hỗ trợ chăm sóc"],
    [/hết\s+mụn\s+sau\s+1\s+đêm/gi, "hỗ trợ làm dịu da"],
    [/trắng\s+bật\s+tông\s+100%/gi, "giúp da trông tươi sáng hơn"],
    [/không\s+bao\s+giờ\s+trôi/gi, "hỗ trợ giữ màu bền lâu"],
    [/bác\s+sĩ\s+khuyên\s+dùng/gi, "phù hợp thói quen chăm sóc hằng ngày"],
  ];

  for (const [pattern, replacement] of claimRules) {
    const found = cleanedTts.match(pattern);
    if (found) {
      cleanedTts = cleanedTts.replace(pattern, replacement);
      actions.push({ rule: "Thay claim quảng cáo VN", before: found[0], after: replacement });
    }
  }

  const chosenLogo = input.bgLuma === "dark" ? "Logo trắng (dark_bg)" : "Logo đậm (light_bg)";
  actions.push({
    rule: "Chọn cực tương phản logo",
    before: "logo_uuid chưa gắn nhãn",
    after: chosenLogo,
  });

  return { syncedRatio, cleanedPrompt, cleanedTts, chosenLogo, actions };
}
