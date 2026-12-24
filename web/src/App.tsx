import { useEffect, useState } from "react";
import { Download, FileJson, GitBranch, Layers, Moon, ShieldCheck, SlidersHorizontal, Sun, Wrench } from "lucide-react";
import { Badge } from "@/components/ui/shadcn/badge";
import { Button } from "@/components/ui/shadcn/button";
import { Card, CardContent } from "@/components/ui/shadcn/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/shadcn/tabs";
import { RepairStudioTab } from "@/components/RepairStudioTab";
import { ArchitectureTab } from "@/components/ArchitectureTab";
import { EconomicsTab } from "@/components/EconomicsTab";
import { ContinuityTab } from "@/components/ContinuityTab";
import { assetUrl, formatVnNumber, type PipelineReport } from "@/data/day4Data";

export default function App() {
  const [dark, setDark] = useState(false);
  const [activeTab, setActiveTab] = useState("studio");
  const [report, setReport] = useState<PipelineReport | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  useEffect(() => {
    fetch(assetUrl("pipeline_report.json"))
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<PipelineReport>;
      })
      .then((data) => {
        setReport(data);
        setLoadError(null);
      })
      .catch((err: unknown) => {
        setLoadError(err instanceof Error ? err.message : "Không tải được báo cáo.");
      });
  }, []);

  const handleExportReport = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "day4_pipeline_report.json";
    link.click();
    URL.revokeObjectURL(url);
  };

  const s = report?.summary;

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="sticky top-0 z-30 border-b border-border bg-background/95 backdrop-blur-sm">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span className="grid size-7 place-items-center rounded-md bg-primary text-primary-foreground">
              <ShieldCheck className="size-4" />
            </span>
            <span className="text-sm font-semibold tracking-tight">Day 4: Pipeline tự sửa lỗi creative</span>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setDark((d) => !d)}
              aria-label={dark ? "Chuyển nền sáng" : "Chuyển nền tối"}
            >
              {dark ? <Sun className="size-4" /> : <Moon className="size-4" />}
              <span className="hidden sm:inline">{dark ? "Sáng" : "Tối"}</span>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <a href={assetUrl("day4_self_correcting_workflow.json")} download>
                <FileJson className="size-4" />
                <span className="hidden sm:inline">Workflow</span>
              </a>
            </Button>
            <Button size="sm" onClick={handleExportReport} disabled={!report}>
              <Download className="size-4" />
              <span className="hidden sm:inline">Xuất JSON</span>
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-7 px-4 py-8 sm:px-6">
        <section className="space-y-5">
          <div className="space-y-2.5">
            <div className="flex flex-wrap gap-2">
              <Badge variant="secondary">Phương án A: Nối tiếp Challenge 0 đến Day 3</Badge>
              <Badge variant="outline">6 ca sửa thật trên ảnh rom&nd và âm thanh</Badge>
            </div>
            <h1 className="max-w-3xl text-2xl font-bold tracking-tight text-foreground sm:text-3xl">
              Đường ống tự phát hiện và tự sửa lỗi creative 3 tầng
            </h1>
            <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground">
              Ưu tiên tiền xử lý và tự sửa xác định bằng mã với 0 credit trước khi gọi mô hình tái sinh có khóa cache đồ thị và cầu chì dừng cứng ở 2 lượt thử.
            </p>
          </div>

          {s && (
            <div className="num-tabular grid grid-cols-2 gap-3 lg:grid-cols-4">
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">Tự sửa Tầng 1 (0 cr)</p>
                  <p className="mt-1 text-2xl font-bold text-foreground">
                    {s.tier1_auto_fixed}/{s.total_cases - s.tier2_hitl_escalated}
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">Đạt chuẩn sau 1 lượt sửa</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">Tiết kiệm chi phí sửa</p>
                  <p className="mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                    -{formatVnNumber(s.credits_savings_pct, 1)}%
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {formatVnNumber(s.total_credits_pipeline, 1)} / {formatVnNumber(s.total_credits_naive)} cr
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">Trung vị tốc độ xử lý</p>
                  <p className="mt-1 text-2xl font-bold text-foreground">
                    {formatVnNumber(s.median_tier1_elapsed_ms, 1)} ms
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">Đo cục bộ thuần CPU</p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-muted-foreground">Cầu chì vòng lặp</p>
                  <p className="mt-1 text-2xl font-bold text-foreground">N ≤ 2</p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {s.tier2_hitl_escalated} ca đẩy duyệt tay HITL
                  </p>
                </CardContent>
              </Card>
            </div>
          )}
        </section>

        {loadError && (
          <Card>
            <CardContent className="p-4 text-sm text-rose-600 dark:text-rose-400">
              Không tải được dữ liệu báo cáo ({loadError}). Vui lòng tải lại trang.
            </CardContent>
          </Card>
        )}

        {report && (
          <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-5">
            <TabsList className="grid w-full grid-cols-2 items-stretch gap-1.5 rounded-xl border border-border bg-muted/80 p-1.5 group-data-[orientation=horizontal]/tabs:h-auto sm:grid-cols-4">
              <TabsTrigger
                value="studio"
                className="h-auto gap-2 rounded-lg px-3 py-2 text-xs font-medium transition-colors data-[state=active]:bg-foreground data-[state=active]:text-background data-[state=active]:shadow-sm dark:data-[state=active]:border-transparent dark:data-[state=active]:bg-foreground dark:data-[state=active]:text-background sm:text-sm"
              >
                <Wrench className="size-4" />
                <span>1. Phòng tự sửa</span>
              </TabsTrigger>
              <TabsTrigger
                value="arch"
                className="h-auto gap-2 rounded-lg px-3 py-2 text-xs font-medium transition-colors data-[state=active]:bg-foreground data-[state=active]:text-background data-[state=active]:shadow-sm dark:data-[state=active]:border-transparent dark:data-[state=active]:bg-foreground dark:data-[state=active]:text-background sm:text-sm"
              >
                <Layers className="size-4" />
                <span>2. Kiến trúc 3 tầng</span>
              </TabsTrigger>
              <TabsTrigger
                value="econ"
                className="h-auto gap-2 rounded-lg px-3 py-2 text-xs font-medium transition-colors data-[state=active]:bg-foreground data-[state=active]:text-background data-[state=active]:shadow-sm dark:data-[state=active]:border-transparent dark:data-[state=active]:bg-foreground dark:data-[state=active]:text-background sm:text-sm"
              >
                <SlidersHorizontal className="size-4" />
                <span>3. Chi phí và cầu chì</span>
              </TabsTrigger>
              <TabsTrigger
                value="continuity"
                className="h-auto gap-2 rounded-lg px-3 py-2 text-xs font-medium transition-colors data-[state=active]:bg-foreground data-[state=active]:text-background data-[state=active]:shadow-sm dark:data-[state=active]:border-transparent dark:data-[state=active]:bg-foreground dark:data-[state=active]:text-background sm:text-sm"
              >
                <GitBranch className="size-4" />
                <span>4. Mạch C0 đến D4</span>
              </TabsTrigger>
            </TabsList>

            <TabsContent value="studio">
              <RepairStudioTab cases={report.cases} />
            </TabsContent>
            <TabsContent value="arch">
              <ArchitectureTab harnessMap={report.defect_harness_map} />
            </TabsContent>
            <TabsContent value="econ">
              <EconomicsTab cases={report.cases} />
            </TabsContent>
            <TabsContent value="continuity">
              <ContinuityTab />
            </TabsContent>
          </Tabs>
        )}
      </main>

      <footer className="mt-10 border-t border-border py-5 text-xs text-muted-foreground">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2 px-4 sm:px-6">
          <span>Lê Sông Thao, Challenge Day 4 (Phương án A)</span>
          <span>Số liệu đơn giá từ nhật ký thực nghiệm Vita Dream ngày 22/12/2026</span>
        </div>
      </footer>
    </div>
  );
}
