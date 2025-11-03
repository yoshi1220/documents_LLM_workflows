export interface Workflow {
  id: string;
  name: string;
  nodes: Node[];
  files: UploadedFileInfo[];
  created_at: string;
  updated_at: string;
}

export interface UploadedFileInfo {
  id: string;
  filename: string;
  file_size: number;
  file_path: string;
  content_type: string;
  uploaded_at: string;
}

export interface Node {
  id: string;
  node_type: NodeType;
  config: Record<string, unknown>;
  order: number;
}

export type NodeType = "extract_text" | "generative_ai" | "formatter";

export type ProviderKey = 'gemini' | 'openai' | 'anthropic';

export interface CreateWorkflowRequest {
  name: string;
}

export interface CreateWorkflowResponse {
  id: string;
  name: string;
}

export interface AddNodeRequest {
  node_type: NodeType;
  config: Record<string, any>;
}

export interface FileUploadResponse {
  file_id: string;
  filename: string;
  file_size: number;
  file_path: string;
}

export interface ExecutionStartResponse {
  execution_id: string;
  workflow_id: string;
  status: string;
  created_at: string;
}

export interface ExecutionStatusResponse {
  id: string;
  workflow_id: string;
  status: "pending" | "running" | "completed" | "failed";
  celery_task_id?: string;
  input_data?: Record<string, any>;
  output_data?: Record<string, any>;
  node_results?: Record<string, NodeResult>;
  error_message?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

export interface NodeResult {
  node_type: string;
  order: number;
  output: Record<string, any>;
}

export interface WorkflowListItem {
  id: string;
  name: string;
  node_count: number;
  created_at: string;
  updated_at: string;
}

// Backend API format rule type (maintains compatibility)
export type FormatRule = 'to_uppercase' | 'to_lowercase' | 'trim_whitespace' | 'half_to_full_width';

// Frontend-specific types for better UX
export type CaseConversion = 'uppercase' | 'lowercase';
export type OtherFormatRule = 'trim_whitespace' | 'half_to_full_width';

export type SummaryLanguage = 'ja' | 'en';

export interface RunWorkflowOptions {
  enableAI: boolean;
  enableFormat: boolean;
  provider: ProviderKey;
  model: string;
  summaryLanguage: SummaryLanguage;
  formatRules: FormatRule[];
}
