import { useState } from "react";
import { Lock, SlidersHorizontal, TrendingDown } from "lucide-react";
import { Badge } from "@/components/ui/shadcn/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/shadcn/card";
import { Slider } from "@/components/ui/shadcn/slider";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/shadcn/table";
import { formatVnNumber, type RepairCase } from "@/data/day4Data";

interface EconomicsTabProps {
  cases: RepairCase[];
}

export function EconomicsTab({ cases }: EconomicsTabProps) {
  const [batchSize, setBatchSize] = useState(36);
  const [defectRatePct, setDefectRatePct] = useState(35);

  // Mô phỏng dựa trên phân bổ thật 6/7 lỗi sửa được ở Tầng 1 (0 cr), 1/7 đẩy Tầng 2 (2.165 cr)
  // Đơn giá thực đo Day 2: ảnh Seedream P5 = 380 cr, lặp mù trung bình 1 ca lỗi = 1.032 cr (7.224 / 7)
  const failedAssets = Math.round((batchSize * defectRatePct) / 100);
  const naiveExtraPerFail = 1032;
  const pipelineExtraPerFail = 310.1; // 2.170,7 / 7 từ 7 ca đo thật
  const naiveTotal = Math.round(failedAssets * naiveExtraPerFail);
  const pipelineTotal = Math.round(failedAssets * pipelineExtraPerFail);
  const savedCredits = Math.max(0, naiveTotal - pipelineTotal);
  const savedPct = naiveTotal > 0 ? (savedCredits / naiveTotal) * 100 : 0;
  const barRatio = naiveTotal > 0 ? Math.max(4, Math.round((pipelineTotal / naiveTotal) * 100)) : 0;

  return (
    <div className="space-y-5">
      {/* Bộ tính nhanh chi phí theo quy mô chiến dịch */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <SlidersHorizontal className="size-4" />
            Mô phỏng chi phí sửa lỗi theo quy mô chiến dịch (đơn giá thực đo Day 2)
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
            <div className="space-y-2.5">
              <div className="flex items-center justify-between text-sm">
                <span className="text-muted-foreground">Số creative trong chiến dịch</span>
                <strong className="num-tabular">{batchSize} sản phẩm</strong>
              </div>
              <Slider
                value={[batchSize]}
                min={12}
                max={120}
                step={6}
                onValueChange={(v) => setBatchSize(v[0] ?? 36)}
                aria-label="Số lượng creative trong chiến dịch"
              />
            </div>

            <div className="space-y-2.5">
              <div className="flex items-center justify-between text-sm">
                <span className="text-muted-foreground">Tỷ lệ phát sinh lỗi ban đầu</span>
                <strong className="num-tabular">{defectRatePct}% ({failedAssets} ca lỗi)</strong>
              </div>
              <Slider
                value={[defectRatePct]}
                min={15}
                max={60}
                step={5}
                onValueChange={(v) => setDefectRatePct(v[0] ?? 35)}
                aria-label="Tỷ lệ phát sinh lỗi ban đầu"
              />
            </div>
          </div>

          <div className="num-tabular grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="rounded-lg border border-border bg-muted/30 p-3.5">
              <p className="text-xs text-muted-foreground">Chi phí sửa lặp mù</p>
              <p className="mt-1 text-xl font-bold text-foreground">{formatVnNumber(naiveTotal)} cr</p>
            </div>
            <div className="rounded-lg border border-border bg-muted/30 p-3.5">
              <p className="text-xs text-muted-foreground">Chi phí pipeline 3 tầng</p>
              <p className="mt-1 text-xl font-bold text-emerald-600 dark:text-emerald-400">
                {formatVnNumber(pipelineTotal)} cr
              </p>
            </div>
            <div className="rounded-lg border border-border bg-muted/30 p-3.5">
              <p className="text-xs text-muted-foreground">Ngân sách giữ lại</p>
              <p className="mt-1 flex items-center gap-1.5 text-xl font-bold text-foreground">
                <TrendingDown className="size-4 text-emerald-600 dark:text-emerald-400" />
                {formatVnNumber(savedCredits)} cr ({formatVnNumber(savedPct, 1)}%)
              </p>
            </div>
          </div>

          <div className="space-y-2 text-xs">
            <div className="flex items-center justify-between text-muted-foreground">
              <span>So sánh tỷ lệ chi phí phát sinh do lỗi</span>
              <span className="num-tabular">{barRatio}% so với lặp mù</span>
            </div>
            <div className="space-y-1.5">
              <div className="h-3 w-full overflow-hidden rounded bg-muted">
                <div className="h-full w-full bg-rose-500/80" />
              </div>
              <div className="h-3 w-full overflow-hidden rounded bg-muted">
                <div className="h-full bg-emerald-600" style={{ width: `${barRatio}%` }} />
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Bảng chi phí từng ca đo thực tế */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <Lock className="size-4" />
            Đối chiếu chi phí thực tế trên 7 ca kiểm thử và cầu chì 2/2
          </CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <Table className="num-tabular">
            <TableHeader>
              <TableRow>
                <TableHead>Ca kiểm thử</TableHead>
                <TableHead>Nguồn số liệu</TableHead>
                <TableHead className="text-right">Lặp mù (cr)</TableHead>
                <TableHead className="text-right">Pipeline (cr)</TableHead>
                <TableHead className="text-right">Thời gian</TableHead>
                <TableHead>Kết quả</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {cases.map((c) => (
                <TableRow key={c.id}>
                  <TableCell className="whitespace-nowrap font-medium">{c.short_label}</TableCell>
                  <TableCell className="whitespace-nowrap">
                    <Badge variant={c.data_mode === "REAL_MEASURED" ? "secondary" : "outline"}>
                      {c.data_mode === "REAL_MEASURED" ? "Đo thực tế" : "Mô phỏng VLM"}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">{formatVnNumber(c.credits_naive)}</TableCell>
                  <TableCell className="text-right">
                    {formatVnNumber(c.credits_pipeline, c.credits_pipeline % 1 !== 0 ? 1 : 0)}
                  </TableCell>
                  <TableCell className="text-right">{formatVnNumber(c.elapsed_ms, 1)} ms</TableCell>
                  <TableCell className="whitespace-nowrap">
                    {c.final_status === "AUTO_FIXED_TIER1" ? "Đạt ở Tầng 1" : "Dừng 2/2, HITL"}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
            Cơ chế Partial Replay băm SHA-256 đầu vào từng node để giữ nguyên 4/5 node trước khi lỗi chỉ nằm ở node render cuối, tránh chạy lại toàn bộ đồ thị. Lưu ý minh bạch: 6 ca đầu đo và sửa trực tiếp trên tệp thật; riêng Ca 7 dùng ảnh thật để khoanh vùng HITL nhưng điểm hình học qua 2 vòng VLM là mô phỏng do không gọi API render trả phí tại máy cục bộ.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
