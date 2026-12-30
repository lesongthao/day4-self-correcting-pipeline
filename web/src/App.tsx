import { useEffect, useState } from "react";
import { initFlowbite } from "flowbite";
import {
  Activity,
  GitBranch,
  Moon,
  ShieldCheck,
  SlidersHorizontal,
  Sun,
  Wrench,
} from "lucide-react";
import { BacklogRunsTab } from "@/components/BacklogRunsTab";
import { LineageWorkflowTab } from "@/components/LineageWorkflowTab";
import { OpsOverviewTab } from "@/components/OpsOverviewTab";
import { SimulatorBreakerTab } from "@/components/SimulatorBreakerTab";
import { formatVi, resolvePublicUrl } from "@/lib/repairUtils";
import type {
  Day4Contract,
  RemediationRun,
  RepairReport,
  WorkflowDoc,
} from "@/types";

interface LoadedDay4 {
  report: RepairReport;
  runs: RemediationRun[];
  contract: Day4Contract;
  workflow: WorkflowDoc;
}

const TABS = [
  { id: "overview", label: "Tổng quan và Cầu dao", icon: Activity },
  { id: "backlog", label: "8 ca tự sửa Ngày 3", icon: Wrench },
  { id: "simulator", label: "Mô phỏng Tự vá", icon: SlidersHorizontal },
  { id: "lineage", label: "Workflow và Chuỗi bài", icon: GitBranch },
] as const;

export function App() {
  const [activeTab, setActiveTab] = useState<string>("overview");
  const [dark, setDark] = useState<boolean>(false);
  const [data, setData] = useState<LoadedDay4 | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  useEffect(() => {
    initFlowbite();
  }, [activeTab, data]);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const [rRes, runsRes, conRes] = await Promise.all([
          fetch(resolvePublicUrl("data/day4/repair_report.json")),
          fetch(resolvePublicUrl("data/day4/remediation_runs.json")),
          fetch(resolvePublicUrl("data/day4/day4_self_correct_contract.json")),
        ]);
        if (!rRes.ok || !runsRes.ok || !conRes.ok) {
          throw new Error("Không thể tải dữ liệu đường ống tự sửa Ngày 4.");
        }
        const [report, runsPayload, contract]: [
          RepairReport,
          { runs: RemediationRun[] },
          Day4Contract,
        ] = await Promise.all([rRes.json(), runsRes.json(), conRes.json()]);

        const wfRes = await fetch(resolvePublicUrl(report.workflow_meta.relative_path));
        if (!wfRes.ok) {
          throw new Error("Không tải được tệp workflow tự sửa Ngày 4.");
        }
        const workflow: WorkflowDoc = await wfRes.json();
        if (active) {
          setData({ report, runs: runsPayload.runs, contract, workflow });
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Lỗi tải dữ liệu Ngày 4.");
        }
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900 dark:bg-gray-900 dark:text-gray-100">
      <header className="sticky top-0 z-20 border-b border-gray-200 bg-white/95 backdrop-blur-xs dark:border-gray-700 dark:bg-gray-800/95">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <span className="inline-flex shrink-0 items-center gap-1 rounded-md bg-emerald-600 px-2.5 py-1 text-xs font-semibold whitespace-nowrap text-white">
              <ShieldCheck className="size-3.5" />
              Ngày 4
            </span>
            <div>
              <h1 className="text-sm font-semibold leading-tight text-gray-900 sm:text-base dark:text-white">
                Đường ống sáng tạo tự sửa lỗi 3 tầng (Cocoon Bí Đao)
              </h1>
              <p className="text-xs text-gray-500 dark:text-gray-400">
                Học viên Lê Sông Thao (2A202603534), ưu tiên 0-Credit-First nối mạch Ngày 1, 2 và 3
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setDark((prev) => !prev)}
            aria-label="Chuyển chế độ sáng hoặc tối"
            className="inline-flex shrink-0 cursor-pointer items-center gap-x-2 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-xs font-medium whitespace-nowrap text-gray-800 hover:bg-gray-50 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-200 dark:hover:bg-gray-600"
          >
            {dark ? <Sun className="size-4" /> : <Moon className="size-4" />}
            {dark ? "Giao diện sáng" : "Giao diện tối"}
          </button>
        </div>

        <nav
          aria-label="Điều hướng vận hành Ngày 4"
          role="tablist"
          className="mx-auto flex max-w-7xl flex-wrap gap-2 px-4 pb-3 sm:flex-nowrap sm:overflow-x-auto sm:px-6"
        >
          {TABS.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex shrink-0 cursor-pointer items-center gap-x-2 rounded-lg px-3.5 py-2 text-xs font-medium whitespace-nowrap sm:text-sm ${
                  active
                    ? "bg-emerald-600 text-white"
                    : "border border-gray-200 bg-white text-gray-700 hover:bg-gray-100 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-200 dark:hover:bg-gray-700"
                }`}
              >
                <Icon className="size-4 shrink-0" />
                {tab.label}
              </button>
            );
          })}
        </nav>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {error ? (
          <div className="rounded-lg border border-red-200 bg-white p-5 text-sm text-red-700 dark:border-red-900/50 dark:bg-gray-800 dark:text-red-400">
            {error}
          </div>
        ) : !data ? (
          <div className="rounded-lg border border-gray-200 bg-white p-5 text-sm text-gray-600 dark:border-gray-700 dark:bg-gray-800 dark:text-gray-400">
            Đang nạp dữ liệu đường ống tự sửa Ngày 4...
          </div>
        ) : (
          <>
            {activeTab === "overview" && (
              <OpsOverviewTab report={data.report} onJumpTab={setActiveTab} />
            )}
            {activeTab === "backlog" && <BacklogRunsTab runs={data.runs} />}
            {activeTab === "simulator" && <SimulatorBreakerTab />}
            {activeTab === "lineage" && (
              <LineageWorkflowTab
                report={data.report}
                contract={data.contract}
                workflow={data.workflow}
              />
            )}
          </>
        )}
      </main>

      <footer className="mt-10 border-t border-gray-200 bg-white dark:border-gray-700 dark:bg-gray-800">
        <div className="mx-auto flex max-w-7xl flex-col gap-1 px-4 py-4 text-xs text-gray-500 sm:flex-row sm:items-center sm:justify-between sm:px-6 dark:text-gray-400">
          <span>Báo cáo Ngày 4, lược đồ day4-self-correct-contract/v1.</span>
          <span className="tabular-nums">
            {data
              ? `${data.report.summary_metrics.zero_credit_repaired}/${data.report.summary_metrics.backlog_processed} ca tự vá 0 credit, tiết kiệm ${formatVi(data.report.summary_metrics.credit_saving_pct, 2)}% chi phí sửa.`
              : "Đang nạp dữ liệu vận hành."}
          </span>
        </div>
      </footer>
    </div>
  );
}

export default App;
