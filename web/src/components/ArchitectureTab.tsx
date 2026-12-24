import { useState } from "react";
import { ArrowRight, CheckCircle2, ShieldCheck, Wrench } from "lucide-react";
import { Badge } from "@/components/ui/shadcn/badge";
import { Button } from "@/components/ui/shadcn/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/shadcn/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/shadcn/table";
import { SANITIZER_PRESETS, sanitizeOnClient, type HarnessMapRow } from "@/data/day4Data";

interface ArchitectureTabProps {
  harnessMap: Record<string, HarnessMapRow>;
}

export function ArchitectureTab({ harnessMap }: ArchitectureTabProps) {
  const [prompt, setPrompt] = useState(SANITIZER_PRESETS[0].prompt);
  const [firstFrameRatio, setFirstFrameRatio] = useState(SANITIZER_PRESETS[0].firstFrameRatio);
  const [videoRatio, setVideoRatio] = useState(SANITIZER_PRESETS[0].videoRatio);
  const [ttsScript, setTtsScript] = useState(SANITIZER_PRESETS[0].ttsScript);
  const [bgLuma, setBgLuma] = useState<"dark" | "light">(SANITIZER_PRESETS[0].bgLuma);

  const output = sanitizeOnClient({ prompt, firstFrameRatio, videoRatio, ttsScript, bgLuma });

  const applyPreset = (idx: number) => {
    const p = SANITIZER_PRESETS[idx];
    if (!p) return;
    setPrompt(p.prompt);
    setFirstFrameRatio(p.firstFrameRatio);
    setVideoRatio(p.videoRatio);
    setTtsScript(p.ttsScript);
    setBgLuma(p.bgLuma);
  };

  return (
    <div className="space-y-5">
      {/* Sơ đồ luồng tự sửa 3 tầng */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Luồng tự sửa 3 tầng ưu tiên 0 credit</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
            <div className="rounded-lg border border-border bg-muted/30 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <Badge variant="secondary">Tầng 0</Badge>
                <span className="text-xs font-medium text-emerald-600 dark:text-emerald-400">0 cr</span>
              </div>
              <p className="mt-2 text-sm font-semibold text-foreground">Tiền xử lý trước khi gọi AI</p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                Đồng bộ tỉ lệ video theo khung đầu, tách chỉ dẫn giọng, rà claim VN và gắn cực logo sáng tối.
              </p>
            </div>
            <div className="rounded-lg border border-border bg-muted/30 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <Badge variant="secondary">Tầng 1</Badge>
                <span className="text-xs font-medium text-emerald-600 dark:text-emerald-400">0 cr</span>
              </div>
              <p className="mt-2 text-sm font-semibold text-foreground">Tự sửa trực tiếp Sandbox</p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                Chỉnh khung Shopee, Safe-Zone 9:16, màu CIE ΔE00, tương phản WCAG, viền đen và cắt biên WAV.
              </p>
            </div>
            <div className="rounded-lg border border-border bg-muted/30 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <Badge variant="outline">Tầng 2</Badge>
                <span className="text-xs font-medium text-amber-600 dark:text-amber-400">Tối đa 2 vòng</span>
              </div>
              <p className="mt-2 text-sm font-semibold text-foreground">Partial Replay có cầu chì</p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                Lỗi hình học không sửa pixel được sẽ giữ cache node đạt, vá tham số và đổi model dự phòng.
              </p>
            </div>
            <div className="rounded-lg border border-border bg-muted/30 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <Badge variant="outline">Cổng HITL</Badge>
                <ShieldCheck className="size-4 text-foreground" />
              </div>
              <p className="mt-2 text-sm font-semibold text-foreground">Duyệt tay có khoanh vùng</p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                Chạm trần 2/2 là ngắt cứng, xuất ảnh khoanh đỏ vùng lỗi và tệp JSON nối thẳng node Quyết định.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Bộ thử nhanh Tầng 0 trực tiếp trên trình duyệt */}
      <Card>
        <CardHeader className="gap-2 pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle className="flex items-center gap-2 text-base">
              <Wrench className="size-4" />
              Thử nghiệm bộ tiền xử lý Tầng 0 trực tiếp
            </CardTitle>
            <div className="flex flex-wrap gap-1.5">
              {SANITIZER_PRESETS.map((p, idx) => (
                <Button key={p.label} type="button" size="sm" variant="outline" onClick={() => applyPreset(idx)}>
                  {p.label}
                </Button>
              ))}
            </div>
          </div>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="space-y-3 text-sm">
            <div className="space-y-1">
              <label className="text-xs font-medium text-muted-foreground" htmlFor="san-prompt">
                Prompt yêu cầu
              </label>
              <input
                id="san-prompt"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
              />
            </div>

            <div className="grid grid-cols-3 gap-2.5">
              <div className="space-y-1">
                <label className="text-xs font-medium text-muted-foreground" htmlFor="san-ff">
                  Tỉ lệ khung đầu
                </label>
                <select
                  id="san-ff"
                  value={firstFrameRatio}
                  onChange={(e) => setFirstFrameRatio(e.target.value)}
                  className="w-full rounded-md border border-input bg-background px-2.5 py-2 text-sm text-foreground"
                >
                  <option value="9:16">9:16</option>
                  <option value="1:1">1:1</option>
                  <option value="4:5">4:5</option>
                  <option value="16:9">16:9</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-muted-foreground" htmlFor="san-vr">
                  Tỉ lệ node Video
                </label>
                <select
                  id="san-vr"
                  value={videoRatio}
                  onChange={(e) => setVideoRatio(e.target.value)}
                  className="w-full rounded-md border border-input bg-background px-2.5 py-2 text-sm text-foreground"
                >
                  <option value="1:1">1:1</option>
                  <option value="9:16">9:16</option>
                  <option value="4:5">4:5</option>
                  <option value="16:9">16:9</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium text-muted-foreground" htmlFor="san-bg">
                  Độ sáng nền đích
                </label>
                <select
                  id="san-bg"
                  value={bgLuma}
                  onChange={(e) => setBgLuma(e.target.value as "dark" | "light")}
                  className="w-full rounded-md border border-input bg-background px-2.5 py-2 text-sm text-foreground"
                >
                  <option value="dark">Nền tối</option>
                  <option value="light">Nền sáng</option>
                </select>
              </div>
            </div>

            <div className="space-y-1">
              <label className="text-xs font-medium text-muted-foreground" htmlFor="san-tts">
                Lời thoại gửi TTS
              </label>
              <textarea
                id="san-tts"
                rows={3}
                value={ttsScript}
                onChange={(e) => setTtsScript(e.target.value)}
                className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring"
              />
            </div>
          </div>

          <div className="space-y-3 rounded-lg border border-border bg-muted/30 p-4 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="flex items-center gap-1.5 font-semibold text-foreground">
                <CheckCircle2 className="size-4 text-emerald-600 dark:text-emerald-400" />
                Đầu ra sau làm sạch ({output.actions.length} quy tắc áp dụng)
              </span>
              <Badge variant="secondary">0 credit</Badge>
            </div>
            <div className="space-y-1.5 text-foreground">
              <p>
                <span className="text-muted-foreground">Prompt chuẩn: </span>
                {output.cleanedPrompt}
              </p>
              <p>
                <span className="text-muted-foreground">Tỉ lệ khóa đồng bộ: </span>
                <strong>{output.syncedRatio}</strong>
              </p>
              <p>
                <span className="text-muted-foreground">Thoại sạch gửi TTS: </span>
                {output.cleanedTts}
              </p>
            </div>
            <div className="space-y-1.5 pt-1">
              {output.actions.map((act, i) => (
                <div key={`${act.rule}-${i}`} className="rounded border border-border bg-background p-2">
                  <p className="font-medium text-foreground">{act.rule}</p>
                  <p className="mt-0.5 flex flex-wrap items-center gap-1.5 text-muted-foreground">
                    <span>{act.before}</span>
                    <ArrowRight className="size-3 shrink-0" />
                    <span className="font-medium text-emerald-600 dark:text-emerald-400">{act.after}</span>
                  </p>
                </div>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Bảng ánh xạ mã lỗi sang tầng Harness Day 3 */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Ánh xạ mã lỗi sang toán tử sửa và tầng Harness (nối Day 3)</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Mã lỗi</TableHead>
                <TableHead>Tầng xử lý</TableHead>
                <TableHead>Toán tử tự sửa</TableHead>
                <TableHead>Tầng Harness phụ trách</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {Object.entries(harnessMap).map(([code, row]) => (
                <TableRow key={code}>
                  <TableCell className="whitespace-nowrap font-medium">
                    <code>{code}</code>
                  </TableCell>
                  <TableCell className="whitespace-nowrap">{row.tier}</TableCell>
                  <TableCell>{row.operator}</TableCell>
                  <TableCell className="text-muted-foreground">{row.harness_layer}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
