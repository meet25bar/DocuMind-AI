export interface DocumentInfo {
  doc_id: string;
  filename: string;
  title: string;
  page_count: number;
  chunk_count: number;
  file_size_mb: number;
  status: "indexed" | "processing" | "error" | "pending";
  meets_40_page_requirement: boolean;
  indexed_at: string | null;
  chunk_size_tokens: number;
  chunk_overlap_tokens: number;
  is_default: boolean;
  source_note: string | null;
}

export interface Citation {
  rank: number;
  chunk_id: string;
  doc_id: string;
  document_name: string;
  page_number: number;
  passage: string;
  retrieval_score: number;
  dense_score: number | null;
  bm25_score: number | null;
  retrieval_method: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  is_refusal?: boolean;
  refusal_reason?: string | null;
  latency_ms?: number;
  retrieval_ms?: number;
  generation_ms?: number;
  retrieval_mode?: string;
  max_dense_score?: number;
  model?: string;
  streaming?: boolean;
}

export interface SystemStatus {
  app_name: string;
  tagline: string;
  model: {
    name: string;
    parameters: string;
    quantization: string;
    runtime: string;
    status: "ready" | "loading" | "unavailable";
    memory_mb: number | null;
    vram_mb: number | null;
    is_under_4b: boolean;
    available_models: string[];
    error: string | null;
  };
  hardware: {
    os: string;
    cpu_count: number;
    ram_total_gb: number;
    ram_used_gb: number;
    ram_available_gb: number;
    process_ram_mb: number;
    gpu_name: string | null;
    gpu_vram_total_mb: number | null;
    gpu_vram_used_mb: number | null;
  };
  privacy: {
    local_inference: boolean;
    local_embeddings: boolean;
    local_vector_db: boolean;
    external_llm_apis_used: boolean;
    cloud_inference: boolean;
    embedding_model: string;
    vector_db_engine: string;
    document_storage_path: string;
    vector_storage_path: string;
  };
  total_documents: number;
  total_indexed_pages: number;
  total_chunks: number;
  questions_asked: number;
  average_latency_ms: number;
  vector_db_status: "ready" | "empty" | "error";
  default_doc_id: string | null;
}

export interface EvalSummary {
  total_questions: number;
  correct: number;
  partially_correct: number;
  incorrect: number;
  strict_accuracy_pct: number;
  weighted_accuracy_pct: number;
  hallucination_count: number;
  hallucination_rate_pct: number;
  ood_total: number;
  ood_correct_refusals: number;
  ood_hallucination_rate_pct: number;
  latency_avg_ms: number;
  latency_median_ms: number;
  latency_min_ms: number;
  latency_max_ms: number;
  ram_avg_mb: number;
  ram_peak_mb: number;
  precision_at_k: number;
  recall_at_k: number;
  mrr: number;
  model_memory_mb?: number | null;
  model_vram_mb?: number | null;
  peak_gpu_mem_mb?: number | null;
  by_category: Record<
    string,
    { total: number; correct: number; partial: number; incorrect: number; weighted_accuracy_pct: number }
  >;
}

export interface EvalRecord {
  id: string;
  category: string;
  question: string;
  expected_answer: string;
  actual_answer: string;
  target_pages: number[];
  retrieved_pages: number[];
  max_dense_score: number;
  is_refusal: boolean;
  correctness_label: string;
  correctness_score: number;
  hallucination_status: string;
  precision_at_k: number | null;
  recall_at_k: number | null;
  mrr: number | null;
  latency_ms: number;
  process_ram_mb: number;
  notes: string;
}

export interface FailureAnalysis {
  id: string;
  category: string;
  question: string;
  expected_answer: string;
  actual_answer: string;
  target_pages: number[];
  retrieved_pages: number[];
  correctness_label: string;
  failure_type: string;
  root_cause: string;
  proposed_solution: string;
  solution_tested: string;
  notes: string;
}

export interface EvaluationResponse {
  has_results: boolean;
  summary: {
    baseline: EvalSummary;
    improved: EvalSummary;
    baseline_config: Record<string, unknown>;
    improved_config: Record<string, unknown>;
    delta: Record<string, number>;
  } | null;
  baseline: { experiment_name: string; summary: EvalSummary; records: EvalRecord[] } | null;
  improved: { experiment_name: string; summary: EvalSummary; records: EvalRecord[] } | null;
  worst_failures: FailureAnalysis[] | null;
}

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";
