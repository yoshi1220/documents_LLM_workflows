import axios from 'axios';
import {
  CreateWorkflowRequest,
  CreateWorkflowResponse,
  Workflow,
  WorkflowListItem,
  NodeType,
  RunWorkflowOptions,
  FileUploadResponse,
  ExecutionStartResponse,
  ExecutionStatusResponse,
} from './types';

const API_BASE = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

export async function listWorkflows(): Promise<WorkflowListItem[]> {
  const res = await api.get('/workflows');
  return res.data;
}

export async function createWorkflow(req: CreateWorkflowRequest): Promise<CreateWorkflowResponse> {
  const res = await api.post('/workflows', req);
  return res.data;
}

export async function getWorkflow(wfId: string): Promise<Workflow> {
  const res = await api.get(`/workflows/${wfId}`);
  return res.data;
}

export async function deleteWorkflow(wfId: string): Promise<void> {
  await api.delete(`/workflows/${wfId}`);
}

export async function addNode(
  wfId: string,
  nodeType: NodeType,
  config: Record<string, any>
): Promise<{ message: string; node_id: string }> {
  const res = await api.post(`/workflows/${wfId}/nodes`, {
    node_type: nodeType,
    config,
  });
  return res.data;
}

export async function uploadFile(wfId: string, file: File): Promise<FileUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const res = await axios.post(`${API_BASE}/workflows/${wfId}/files`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return res.data;
}

export async function runWorkflow(
  wfId: string,
  options: RunWorkflowOptions
): Promise<ExecutionStartResponse> {
  const res = await api.post(`/workflows/${wfId}/run`, {
    enable_ai: options.enableAI,
    enable_format: options.enableFormat,
    provider: options.provider,
    model: options.model,
    summary_language: options.summaryLanguage,
    format_rules: options.formatRules,
  });
  return res.data;
}

export async function getExecutionStatus(
  wfId: string,
  execId: string
): Promise<ExecutionStatusResponse> {
  const res = await api.get(`/workflows/${wfId}/executions/${execId}`);
  return res.data;
}

export async function getExecutionHistory(wfId: string): Promise<ExecutionStatusResponse[]> {
  const res = await api.get(`/workflows/${wfId}/executions`);
  return res.data;
}
