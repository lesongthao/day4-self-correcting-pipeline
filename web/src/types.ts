export interface CircuitBreakerResult {
  state: "OPEN" | "CLOSED";
  tripped: boolean;
  next_action: string;
  reasons: string[];
}

export interface RemediationRun {
  case_id: string;
  origin: string;
  sku_id: string;
  title: string;
  initial_verdict: string;
  initial_score: number;
  original_script: string;
  patched_script: string;
  visual_patch: string;
  repair_tier: string;
  repair_strategy: string;
  repair_credit_cost: number;
  naive_rerun_cost: number;
  retries_used: number;
  post_repair_defects: string[];
  final_status: "REPAIRED_VERIFIED_PASS" | "HITL_APPROVAL_REQUIRED";
  circuit_breaker: CircuitBreakerResult;
  idempotency_key: string;
}

export interface RepairReport {
  schema: string;
  day: number;
  ui_style_code: string;
  title: string;
  upstream: {
    source_mode: string;
    day1: {
      brand_name: string;
      sku_codes: string[];
      net_credit_spent: number;
      live_image_delta_e00: number;
    };
    day2: {
      confirmed_count: number;
      probes_executed: number;
      probe_credits_spent: number;
      text_credits: number;
      agent_credits: number;
      probe01_rewrite_credits: number;
      probe03_cot_leak: string;
      probe04_tool_trace: string;
    };
    day3: {
      schema: string;
      judge_v2_kappa: number;
      paired_bootstrap_p_value?: number;
      backlog_count: number;
    };
  };
  summary_metrics: {
    backlog_processed: number;
    repaired_verified_pass: number;
    zero_credit_repaired: number;
    hitl_escalated: number;
    total_repair_credits: number;
    naive_full_rerun_credits: number;
    credit_saving_pct: number;
    idempotency_replay_hits: number;
  };
  circuit_breaker_policy: {
    max_retries: number;
    budget_cap_credits: number;
    stop_on_repeated_gate_failure: boolean;
    timeout_action: string;
    full_rerun_baseline_credits: number;
  };
  repair_tiers: Array<{
    tier: string;
    name: string;
    cost: string;
    scope: string;
  }>;
  workflow_meta: {
    filename: string;
    relative_path: string;
    node_count: number;
    edge_count: number;
    validation_errors: string[];
    estimated_live_credits: string;
  };
}

export interface Day4Contract {
  schema: string;
  day: number;
  ui_style_code: string;
  upstream_source_mode: string;
  summary_metrics: RepairReport["summary_metrics"];
  circuit_breaker_policy: RepairReport["circuit_breaker_policy"];
  workflow_file: string;
  downstream_handoff: {
    day5_to_day8: string;
  };
}

export interface WorkflowNode {
  id: string;
  type: string;
  label: string;
  config: Record<string, unknown>;
  position: { x: number; y: number };
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  port?: "then" | "else";
}

export interface WorkflowDoc {
  kind: string;
  version: number;
  exportedAt: string;
  workflow: {
    name: string;
    description: string;
    graph: { nodes: WorkflowNode[]; edges: WorkflowEdge[] };
  };
}
