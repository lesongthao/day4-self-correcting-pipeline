import { useState } from "react";
import { AlertTriangle, CheckCircle2, Clock, ShieldCheck, Volume2 } from "lucide-react";
import { Badge } from "@/components/ui/shadcn/badge";
import { Button } from "@/components/ui/shadcn/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/shadcn/card";
import { Slider } from "@/components/ui/shadcn/slider";
import { assetUrl, formatVnNumber, type RepairCase } from "@/data/day4Data";

interface RepairStudioTabProps {
  cases: RepairCase[];
}

export function RepairStudioTab({ cases }: RepairStudioTabProps) {
  const [selectedId, setSelectedId] = useState(cases[0]?.id ?? "");
  const [splitPct, setSplitPct] = useState(50);

  const active = cases.find((c) => c.id === selectedId) ?? cases[0];
  if (!active) return null;

  const isAutoFixed = active.final_status === "AUTO_FIXED_TIER1";
  const isAudio = active.modality === "audio";
  const savingPct =
    active.credits_naive > 0
      ? Math.round(((active.credits_naive - active.credits_pipeline) / active.credits_naive) * 100)
      : 0;

  return (
    <div className="space-y-5">
      {/* Thanh chọn 7 ca kiểm thử */}
      <div className="flex flex-wrap gap-2">
        {cases.map((item) => {
          const isSelected = item.id === active.id;
          return (
            <Button
              key={item.id}
              type="button"
              size="sm"
              variant={isSelected ? "default" : "outline"}
              onClick={() => {
                setSelectedId(item.id);
                setSplitPct(50);
              }}
              className="shrink-0 whitespace-nowrap"
            >
              {item.short_label}
            </Button>
          );
        })}
      </div>

      {/* Khối đối chiếu Trước/Sau và Nhật ký thực thi */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="gap-2 pb-3">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant={active.data_mode === "REAL_MEASURED" ? "secondary" : "outline"}>
                {active.data_mode_label}
              </Badge>
              <Badge
                className={
                  isAutoFixed
                    ? "bg-emerald-600 text-white hover:bg-emerald-600"
                    : "bg-amber-600 text-white hover:bg-amber-600"
                }
              >
                {isAutoFixed ? "Tự sửa đạt chuẩn" : "Chạm trần 2/2, đẩy HITL"}
              </Badge>
            </div>
            <CardTitle className="text-lg leading-snug">{active.title}</CardTitle>
            <p className="text-xs text-muted-foreground">{active.origin}</p>
          </CardHeader>

          <CardContent className="space-y-4">
            {/* Khung kéo so sánh trực tiếp Trước / Sau */}
            <div className="relative overflow-hidden rounded-lg border border-border bg-muted/40">
              <div className="relative mx-auto flex min-h-[300px] max-h-[460px] w-full items-center justify-center bg-zinc-950/5 dark:bg-zinc-950/40">
                <img
                  src={assetUrl(active.after_img)}
                  alt={`${active.title} sau sửa`}
                  className="block max-h-[440px] w-full object-contain"
                />
                <div
                  className="pointer-events-none absolute inset-0 overflow-hidden"
                  style={{ clipPath: `inset(0 ${100 - splitPct}% 0 0)` }}
                >
                  <img
                    src={assetUrl(active.before_img)}
                    alt={`${active.title} trước sửa`}
                    className="block h-full max-h-[440px] w-full object-contain"
                  />
                </div>
                <div
                  className="pointer-events-none absolute inset-y-0 w-0.5 bg-zinc-900 ring-1 ring-white/80"
                  style={{ left: `${splitPct}%` }}
                />
                <span className="pointer-events-none absolute top-2.5 left-2.5 rounded bg-background/90 px-2 py-0.5 text-xs font-medium text-foreground shadow-sm">
                  Trước sửa
                </span>
                <span className="pointer-events-none absolute top-2.5 right-2.5 rounded bg-background/90 px-2 py-0.5 text-xs font-medium text-foreground shadow-sm">
                  Sau sửa
                </span>
              </div>
            </div>

            <div className="space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs text-muted-foreground">
                  Kéo thanh để đối chiếu trước và sau ({splitPct}%)
                </span>
                <div className="flex gap-1.5">
                  <Button type="button" size="sm" variant="outline" onClick={() => setSplitPct(100)}>
                    Xem trước sửa
                  </Button>
                  <Button type="button" size="sm" variant="outline" onClick={() => setSplitPct(50)}>
                    Chia đôi
                  </Button>
                  <Button type="button" size="sm" variant="outline" onClick={() => setSplitPct(0)}>
                    Xem sau sửa
                  </Button>
                </div>
              </div>
              <Slider
                value={[splitPct]}
                min={0}
                max={100}
                step={1}
                onValueChange={(vals) => setSplitPct(vals[0] ?? 50)}
                aria-label="Thanh đối chiếu trước và sau khi tự sửa"
              />
            </div>

            {/* Trình phát âm thanh thật riêng cho Ca 6 */}
            {isAudio && active.before_audio && active.after_audio && (
              <div className="grid grid-cols-1 gap-3 pt-1 sm:grid-cols-2">
                <div className="rounded-lg border border-border bg-muted/40 p-3">
                  <div className="mb-2 flex items-center gap-1.5 text-xs font-medium text-foreground">
                    <Volume2 className="size-3.5 text-rose-600 dark:text-rose-400" />
                    <span>Nghe mẫu gốc bị cắt biên</span>
                  </div>
                  <audio controls className="h-9 w-full" src={assetUrl(active.before_audio)} />
                </div>
                <div className="rounded-lg border border-border bg-muted/40 p-3">
                  <div className="mb-2 flex items-center gap-1.5 text-xs font-medium text-foreground">
                    <Volume2 className="size-3.5 text-emerald-600 dark:text-emerald-400" />
                    <span>Nghe mẫu đã khử méo (-1,8 dBFS)</span>
                  </div>
                  <audio controls className="h-9 w-full" src={assetUrl(active.after_audio)} />
                </div>
              </div>
            )}

            {/* Gói tiền xử lý Tầng 0 của Ca 6 */}
            {active.preflight && (
              <div className="rounded-lg border border-border bg-muted/30 p-3 text-xs">
                <p className="font-semibold text-foreground">Kết quả tiền xử lý Tầng 0 cho câu thoại</p>
                <p className="mt-1 text-muted-foreground">
                  Đã tách chỉ dẫn: {active.preflight.stripped_directives.join(", ")}
                </p>
                <p className="mt-1 text-foreground">
                  Câu sạch gửi TTS: &ldquo;{active.preflight.cleaned_tts_script}&rdquo;
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Cột phải: Số đo định lượng & chuỗi bước thực thi */}
        <Card className="lg:col-span-5">
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Biên bản đo và chuỗi tự sửa</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="num-tabular grid grid-cols-2 gap-3">
              <div className="rounded-lg border border-border bg-muted/30 p-3">
                <p className="text-xs text-muted-foreground">Trước sửa</p>
                <p className="mt-1 text-sm font-semibold text-rose-600 dark:text-rose-400">
                  {active.before_metric_label.replace(/(\d)\.(\d)/g, "$1,$2")}
                </p>
              </div>
              <div className="rounded-lg border border-border bg-muted/30 p-3">
                <p className="text-xs text-muted-foreground">Sau sửa</p>
                <p className="mt-1 text-sm font-semibold text-emerald-600 dark:text-emerald-400">
                  {active.after_metric_label.replace(/(\d)\.(\d)/g, "$1,$2")}
                </p>
              </div>
              <div className="rounded-lg border border-border p-3">
                <p className="text-xs text-muted-foreground">Ngưỡng đạt</p>
                <p className="mt-1 text-sm font-medium text-foreground">{active.threshold_label}</p>
              </div>
              <div className="rounded-lg border border-border p-3">
                <p className="text-xs text-muted-foreground">Thời gian đo</p>
                <p className="mt-1 flex items-center gap-1 text-sm font-medium text-foreground">
                  <Clock className="size-3.5 text-muted-foreground" />
                  {formatVnNumber(active.elapsed_ms, 1)} ms
                </p>
              </div>
            </div>

            <div className="num-tabular rounded-lg border border-border bg-muted/30 p-3">
              <div className="flex items-center justify-between text-xs">
                <span className="text-muted-foreground">Chi phí lặp mù so với Pipeline</span>
                <Badge variant="secondary">Tiết kiệm {savingPct}%</Badge>
              </div>
              <p className="mt-1 text-sm font-semibold text-foreground">
                {formatVnNumber(active.credits_naive)} cr xuống {formatVnNumber(active.credits_pipeline, active.credits_pipeline % 1 !== 0 ? 1 : 0)} cr
              </p>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold text-foreground">Các bước xử lý tuần tự</p>
              {active.steps.map((step, idx) => {
                const ok = step.status === "PASS" || step.status === "DONE";
                const hitl = step.status === "HITL";
                return (
                  <div key={`${active.id}-step-${idx}`} className="rounded-lg border border-border p-2.5 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 font-medium text-foreground">
                        {ok ? (
                          <CheckCircle2 className="size-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                        ) : hitl ? (
                          <ShieldCheck className="size-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
                        ) : (
                          <AlertTriangle className="size-3.5 shrink-0 text-rose-600 dark:text-rose-400" />
                        )}
                        {step.phase}
                      </span>
                      <span className="num-tabular text-muted-foreground">
                        {formatVnNumber(step.credits, step.credits % 1 !== 0 ? 1 : 0)} cr
                      </span>
                    </div>
                    <p className="mt-1 leading-relaxed text-muted-foreground">{step.summary}</p>
                  </div>
                );
              })}
            </div>

            {active.hitl_packet && (
              <div className="rounded-lg border border-border bg-muted/30 p-3 text-xs">
                <p className="font-semibold text-foreground">
                  Gói bàn giao HITL ({active.hitl_packet.schema_version})
                </p>
                <p className="mt-1 text-muted-foreground">
                  Nhánh đồ thị: <code>{active.hitl_packet.decision_node_branch}</code>, giữ cache{" "}
                  {active.hitl_packet.partial_replay_cache_hits}/{active.hitl_packet.partial_replay_cache_total} node trước.
                </p>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
