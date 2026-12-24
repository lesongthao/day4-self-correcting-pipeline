import { ExternalLink, FileJson, GitBranch, Info } from "lucide-react";
import { Badge } from "@/components/ui/shadcn/badge";
import { Button } from "@/components/ui/shadcn/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/shadcn/card";
import { CONTINUITY_STAGES, WORKFLOW_NODE_OVERVIEW, assetUrl } from "@/data/day4Data";

export function ContinuityTab() {
  return (
    <div className="space-y-5">
      {/* Chuỗi liên kết 5 ngày C0 đến D4 */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base">
            <GitBranch className="size-4" />
            Mạch xuyên suốt từ đề xuất gốc Challenge 0 đến Day 4
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-5">
            {CONTINUITY_STAGES.map((stage) => (
              <div
                key={stage.day}
                className={`flex flex-col rounded-lg border p-3.5 ${
                  stage.isCurrent ? "border-foreground bg-muted/50" : "border-border bg-card"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <Badge variant={stage.isCurrent ? "default" : "secondary"}>{stage.day}</Badge>
                </div>
                <p className="mt-2.5 text-sm font-semibold text-foreground">{stage.title}</p>
                <p className="mt-1 text-xs font-medium text-muted-foreground">{stage.proposalRef}</p>
                <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{stage.outputSummary}</p>
                <p className="mt-auto pt-3 text-xs font-semibold text-foreground">{stage.metricHighlight}</p>
                {stage.liveUrl && (
                  <a
                    href={stage.liveUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-foreground underline underline-offset-4 hover:opacity-80"
                  >
                    Mở bài đã nộp
                    <ExternalLink className="size-3" />
                  </a>
                )}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Tệp Workflow JSON chuẩn nhập thẳng vào Vita Dream */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="pb-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <CardTitle className="flex items-center gap-2 text-base">
                <FileJson className="size-4" />
                Sơ đồ Workflow 12 node chuẩn pam.workflow v1
              </CardTitle>
              <Button size="sm" asChild>
                <a href={assetUrl("day4_self_correcting_workflow.json")} download>
                  Tải tệp JSON
                </a>
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {WORKFLOW_NODE_OVERVIEW.map((node) => (
              <div key={node.id} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border px-3 py-2">
                <code className="font-semibold text-foreground">{node.id}</code>
                <span className="text-muted-foreground">{node.role}</span>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-base">
              <Info className="size-4" />
              Ranh giới dữ liệu và hướng phát triển tiếp
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs leading-relaxed text-muted-foreground">
            <p>
              <strong className="text-foreground">Phần đo và sửa thật (0 credit):</strong> Toàn bộ 6 ca Tầng 1 chạy thật bằng mã nguồn xử lý ảnh và tín hiệu âm thanh chuẩn hóa, dùng ảnh gốc sản phẩm từ Day 1 và dữ liệu đối chứng Challenge 0.
            </p>
            <p>
              <strong className="text-foreground">Phần mô phỏng minh bạch:</strong> Ca 7 mô phỏng điểm kiểm tra hình học từ cổng VLM qua 2 vòng tái sinh do môi trường cục bộ không gắn khóa API trả phí; phần tạo ảnh khoanh vùng HITL và mã băm cache vẫn chạy thật.
            </p>
            <p>
              <strong className="text-foreground">Rủi ro sáng tạo cần hiệu chuẩn:</strong> Các luật màu và tương phản cứng nên bật ở chế độ ghi log cảnh báo trước (Shadow Mode) với chiến dịch mang tính phá cách để giảm báo nhầm.
            </p>
            <p>
              <strong className="text-foreground">Bước tích hợp đề xuất:</strong> Đưa 6 toán tử tự sửa này vào worker nhẹ bên cạnh Sandbox Vita Dream và gắn cổng JSON <code>vita-qa-report/v2</code> vào node Quyết định trong Workflow.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
