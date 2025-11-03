import React, { useState, useEffect } from 'react';
import {
  listWorkflows,
  createWorkflow,
  getWorkflow,
  deleteWorkflow,
  runWorkflow,
  uploadFile,
  getExecutionStatus,
  getExecutionHistory,
} from './api';
import {
  Workflow,
  WorkflowListItem,
  ExecutionStatusResponse,
  ProviderKey,
  FormatRule,
  CaseConversion,
  OtherFormatRule,
  SummaryLanguage,
} from './types';

const PROVIDER_OPTIONS: { value: ProviderKey; label: string }[] = [
  { value: 'gemini', label: 'Gemini' },
  { value: 'openai', label: 'OpenAI' },
  { value: 'anthropic', label: 'Anthropic' },
];

const MODEL_OPTIONS: Record<ProviderKey, { value: string; label: string }[]> = {
  gemini: [
    { value: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash' },
    { value: 'gemini-2.5-pro', label: 'Gemini 2.5 Pro' },
    { value: 'gemini-2.0-flash', label: 'Gemini 2.0 Flash' },
  ],
  openai: [
    { value: 'gpt-5', label: 'GPT-5' },
    { value: 'gpt-4o-mini', label: 'GPT-4o mini' },
  ],
  anthropic: [
    { value: 'claude-sonnet-4-5-20250929', label: 'Claude Sonnet 4.5' },
    { value: 'claude-haiku-4-5', label: 'Claude Haiku 4.5' },
  ],
};

function App() {
  const [workflowList, setWorkflowList] = useState<WorkflowListItem[]>([]);
  const [workflowId, setWorkflowId] = useState<string | null>(null);
  const [workflow, setWorkflow] = useState<Workflow | null>(null);
  const [workflowName, setWorkflowName] = useState('');
  const [execution, setExecution] = useState<ExecutionStatusResponse | null>(
    null
  );
  const [executionHistory, setExecutionHistory] = useState<
    ExecutionStatusResponse[]
  >([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [enableAI, setEnableAI] = useState(true);
  const [enableFormat, setEnableFormat] = useState(false);
  const [status, setStatus] = useState<{
    message: string;
    tone: 'success' | 'error';
  } | null>(null);

  // LLM設定 - ローカルストレージから復元
  const [provider, setProvider] = useState<ProviderKey>(() => {
    const saved = localStorage.getItem('llm_provider');
    return (saved as ProviderKey) || 'gemini';
  });
  const [model, setModel] = useState<string>(() => {
    const saved = localStorage.getItem('llm_model');
    return saved || MODEL_OPTIONS['gemini'][0].value;
  });
  const [summaryLanguage, setSummaryLanguage] = useState<SummaryLanguage>(
    () => {
      const saved = localStorage.getItem('summary_language');
      return (saved as SummaryLanguage) || 'ja';
    }
  );

  // フォーマット設定 - ローカルストレージから復元
  const [enableCaseConversion, setEnableCaseConversion] = useState<boolean>(
    () => {
      const saved = localStorage.getItem('enable_case_conversion');
      return saved === 'true';
    }
  );

  const [caseConversion, setCaseConversion] = useState<CaseConversion>(() => {
    const saved = localStorage.getItem('case_conversion');
    return (saved as CaseConversion) || 'uppercase';
  });

  const [otherFormatRules, setOtherFormatRules] = useState<OtherFormatRule[]>(
    () => {
      const saved = localStorage.getItem('other_format_rules');
      return saved ? JSON.parse(saved) : [];
    }
  );

  const showStatus = (
    message: string,
    tone: 'success' | 'error' = 'success'
  ) => {
    setStatus({ message, tone });
  };

  const toErrorMessage = (error: unknown) => {
    if (error instanceof Error) return error.message;
    if (typeof error === 'string') return error;
    try {
      return JSON.stringify(error);
    } catch {
      return String(error);
    }
  };

  const handleProviderChange = (
    event: React.ChangeEvent<HTMLSelectElement>
  ) => {
    const nextProvider = event.target.value as ProviderKey;
    setProvider(nextProvider);
    localStorage.setItem('llm_provider', nextProvider);
    const defaultModel = MODEL_OPTIONS[nextProvider][0]?.value ?? '';
    setModel(defaultModel);
    localStorage.setItem('llm_model', defaultModel);
  };

  const handleModelChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    const nextModel = event.target.value;
    setModel(nextModel);
    localStorage.setItem('llm_model', nextModel);
  };

  const handleSummaryLanguageChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const nextLanguage = event.target.value as SummaryLanguage;
    setSummaryLanguage(nextLanguage);
    localStorage.setItem('summary_language', nextLanguage);
  };

  const handleEnableCaseConversionChange = (enabled: boolean) => {
    setEnableCaseConversion(enabled);
    localStorage.setItem('enable_case_conversion', String(enabled));
  };

  const handleCaseConversionChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const conversion = event.target.value as CaseConversion;
    setCaseConversion(conversion);
    localStorage.setItem('case_conversion', conversion);
  };

  const handleOtherFormatRuleToggle = (rule: OtherFormatRule) => {
    const nextRules = otherFormatRules.includes(rule)
      ? otherFormatRules.filter((r) => r !== rule)
      : [...otherFormatRules, rule];
    setOtherFormatRules(nextRules);
    localStorage.setItem('other_format_rules', JSON.stringify(nextRules));
  };

  // ページ読み込み時にワークフロー一覧を取得
  useEffect(() => {
    loadWorkflowList();
  }, []);

  async function loadWorkflowList() {
    try {
      const workflows = await listWorkflows();
      setWorkflowList(workflows);
    } catch (error) {
      console.error('Failed to load workflow list:', error);
      showStatus(
        `Failed to load workflow list: ${toErrorMessage(error)}`,
        'error'
      );
    }
  }

  async function handleCreateWorkflow() {
    if (!workflowName) return;
    try {
      const result = await createWorkflow({ name: workflowName });
      setWorkflowId(result.id);
      setWorkflow(null);
      await loadWorkflowList();
      showStatus(`Workflow created: ${result.name}`, 'success');
      setWorkflowName('');
    } catch (error) {
      console.error('Error creating workflow:', error);
      showStatus(
        `Failed to create workflow: ${toErrorMessage(error)}`,
        'error'
      );
    }
  }

  async function handleSelectWorkflow(wfId: string) {
    setWorkflowId(wfId);
    setWorkflow(null);
    setExecution(null);

    // ワークフローを即座に取得
    try {
      const wf = await getWorkflow(wfId);
      console.log('Fetched workflow:', wf);
      setWorkflow(wf);

      // 実行履歴も取得
      const history = await getExecutionHistory(wfId);
      setExecutionHistory(history);
    } catch (error) {
      console.error('Error fetching workflow:', error);
      showStatus(`Failed to fetch workflow: ${toErrorMessage(error)}`, 'error');
    }
  }

  async function handleDeleteWorkflow(wfId: string, wfName: string) {
    if (!confirm(`Are you sure you want to delete workflow "${wfName}"?`)) {
      return;
    }

    try {
      await deleteWorkflow(wfId);
      showStatus(`Workflow "${wfName}" deleted successfully`, 'success');

      // 削除したワークフローが選択中の場合、クリア
      if (workflowId === wfId) {
        setWorkflowId(null);
        setWorkflow(null);
        setExecution(null);
        setExecutionHistory([]);
      }

      // 一覧を再読み込み
      await loadWorkflowList();
    } catch (error) {
      showStatus(
        `Failed to delete workflow: ${toErrorMessage(error)}`,
        'error'
      );
      console.error('Error deleting workflow:', error);
    }
  }

  async function handleFetchWorkflow() {
    if (!workflowId) return;
    try {
      const wf = await getWorkflow(workflowId);
      console.log('Fetched workflow:', wf);
      setWorkflow(wf);
      await loadExecutionHistory();
    } catch (error) {
      showStatus(`Failed to fetch workflow: ${toErrorMessage(error)}`, 'error');
      console.error('Error fetching workflow:', error);
    }
  }

  async function loadExecutionHistory() {
    if (!workflowId) return;
    const history = await getExecutionHistory(workflowId);
    setExecutionHistory(history);
  }

  useEffect(() => {
    if (workflowId) {
      loadExecutionHistory();
    }
  }, [workflowId]);

  // 実行中のステータスを自動更新
  useEffect(() => {
    if (
      !execution ||
      execution.status === 'completed' ||
      execution.status === 'failed'
    ) {
      return;
    }

    // 5秒ごとにステータスをポーリング
    const intervalId = setInterval(async () => {
      try {
        const status = await getExecutionStatus(
          execution.workflow_id,
          execution.id
        );
        setExecution(status);

        // 完了またはエラーになったら履歴も更新
        if (status.status === 'completed' || status.status === 'failed') {
          await loadExecutionHistory();
          await handleFetchWorkflow();
        }
      } catch (error) {
        console.error('Failed to refresh status:', error);
      }
    }, 5000);

    return () => clearInterval(intervalId);
  }, [execution?.id, execution?.status]);

  async function handleFileUpload() {
    if (!workflowId || !selectedFile) return;
    try {
      const result = await uploadFile(workflowId, selectedFile);
      showStatus(`File uploaded: ${result.filename}`, 'success');
      setSelectedFile(null);
    } catch (error) {
      showStatus(`Failed to upload file: ${toErrorMessage(error)}`, 'error');
      console.error('Error in file upload:', error);
    }
  }

  async function handleRunWorkflow() {
    if (!workflowId) return;
    try {
      // Build format rules array for backend API
      const formatRules: FormatRule[] = [
        ...(enableCaseConversion ? [`to_${caseConversion}` as FormatRule] : []),
        ...otherFormatRules,
      ];

      const result = await runWorkflow(workflowId, {
        enableAI,
        enableFormat,
        provider,
        model,
        summaryLanguage,
        formatRules,
      });

      // ExecutionStartResponseをExecutionStatusResponseに変換
      const status = await getExecutionStatus(workflowId, result.execution_id);
      setExecution(status);
      await loadExecutionHistory();
      await handleFetchWorkflow();
      showStatus(`Execution started: ${result.execution_id}`, 'success');
    } catch (error) {
      showStatus(`Failed to run workflow: ${toErrorMessage(error)}`, 'error');
      console.error('Error running workflow:', error);
    }
  }

  async function handleCheckStatus() {
    if (!workflowId || !execution) return;
    const status = await getExecutionStatus(workflowId, execution.id);
    setExecution(status);
    await loadExecutionHistory();
  }

  async function handleSelectExecution(exec: ExecutionStatusResponse) {
    setExecution(exec);
  }

  function formatUTCDateTime(dateString: string): string {
    const date = new Date(dateString);
    return date.toISOString().replace('T', ' ').substring(0, 19) + ' UTC';
  }

  return (
    <div style={{ margin: '20px', fontFamily: 'Arial, sans-serif' }}>
      <h1>Workflow Editor</h1>

      {status && (
        <div
          style={{
            marginBottom: '16px',
            padding: '10px 14px',
            borderRadius: 6,
            border: `1px solid ${
              status.tone === 'success' ? '#c3e6cb' : '#f5c6cb'
            }`,
            backgroundColor: status.tone === 'success' ? '#e6ffed' : '#ffe6e6',
            color: status.tone === 'success' ? '#155724' : '#721c24',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <span>{status.message}</span>
          <button
            onClick={() => setStatus(null)}
            style={{
              border: 'none',
              background: 'transparent',
              color: 'inherit',
              fontSize: '16px',
              cursor: 'pointer',
              marginLeft: 12,
            }}
            aria-label="Close notification"
          >
            ×
          </button>
        </div>
      )}

      <div
        style={{
          marginBottom: '20px',
          padding: '10px',
          border: '1px solid #ddd',
          backgroundColor: '#f9f9f9',
        }}
      >
        <h2>Workflow List ({workflowList.length})</h2>
        {workflowList.length === 0 ? (
          <p style={{ color: '#666' }}>No workflows yet. Create one below.</p>
        ) : (
          <div style={{ maxHeight: '200px', overflowY: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ backgroundColor: '#e0e0e0' }}>
                  <th
                    style={{
                      padding: '8px',
                      border: '1px solid #ccc',
                      textAlign: 'left',
                    }}
                  >
                    Name
                  </th>
                  <th
                    style={{
                      padding: '8px',
                      border: '1px solid #ccc',
                      textAlign: 'center',
                    }}
                  >
                    Nodes
                  </th>
                  <th
                    style={{
                      padding: '8px',
                      border: '1px solid #ccc',
                      textAlign: 'left',
                    }}
                  >
                    Created (UTC)
                  </th>
                  <th
                    style={{
                      padding: '8px',
                      border: '1px solid #ccc',
                      textAlign: 'center',
                    }}
                  >
                    Action
                  </th>
                </tr>
              </thead>
              <tbody>
                {workflowList.map((wf) => (
                  <tr
                    key={wf.id}
                    style={{
                      backgroundColor:
                        workflowId === wf.id ? '#e3f2fd' : 'white',
                    }}
                  >
                    <td style={{ padding: '8px', border: '1px solid #ccc' }}>
                      {wf.name}
                    </td>
                    <td
                      style={{
                        padding: '8px',
                        border: '1px solid #ccc',
                        textAlign: 'center',
                      }}
                    >
                      {wf.node_count}
                    </td>
                    <td style={{ padding: '8px', border: '1px solid #ccc' }}>
                      {formatUTCDateTime(wf.created_at)}
                    </td>
                    <td
                      style={{
                        padding: '8px',
                        border: '1px solid #ccc',
                        textAlign: 'center',
                      }}
                    >
                      <button
                        onClick={() => handleSelectWorkflow(wf.id)}
                        style={{ padding: '5px 10px', marginRight: '5px' }}
                      >
                        Select
                      </button>
                      <button
                        onClick={() => handleDeleteWorkflow(wf.id, wf.name)}
                        style={{
                          padding: '5px 10px',
                          backgroundColor: '#f44336',
                          color: 'white',
                        }}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div style={{ marginBottom: '20px' }}>
        <h2>Create New Workflow</h2>
        <input
          type="text"
          placeholder="Workflow name"
          value={workflowName}
          onChange={(e) => setWorkflowName(e.target.value)}
          style={{ marginRight: '10px', padding: '5px' }}
        />
        <button onClick={handleCreateWorkflow} style={{ padding: '5px 10px' }}>
          Create Workflow
        </button>
      </div>

      {workflowId && (
        <>
          <div
            style={{
              marginBottom: '20px',
              padding: '10px',
              border: '2px solid #4CAF50',
              backgroundColor: '#f1f8f4',
            }}
          >
            <h2>Selected Workflow</h2>
            <p>
              <strong>ID:</strong> {workflowId}
            </p>
            <button
              onClick={handleFetchWorkflow}
              style={{ padding: '5px 10px' }}
            >
              Refresh Workflow
            </button>
          </div>

          <div style={{ marginBottom: '20px' }}>
            <h2>1. Upload PDF File</h2>

            {workflow && workflow.files && workflow.files.length > 0 && (
              <div
                style={{
                  marginBottom: '15px',
                  padding: '10px',
                  border: '1px solid #4CAF50',
                  backgroundColor: '#f1f8f4',
                }}
              >
                <strong>📎 Uploaded Files:</strong>
                <ul style={{ margin: '5px 0', paddingLeft: '20px' }}>
                  {workflow.files.map((file) => (
                    <li key={file.id} style={{ marginBottom: '5px' }}>
                      <strong>{file.filename}</strong> (
                      {(file.file_size / 1024).toFixed(2)} KB)
                      <span
                        style={{
                          marginLeft: '10px',
                          color: '#666',
                          fontSize: '12px',
                        }}
                      >
                        Uploaded: {new Date(file.uploaded_at).toLocaleString()}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <input
              type="file"
              accept=".pdf"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              style={{ marginRight: '10px' }}
            />
            <button onClick={handleFileUpload} style={{ padding: '5px 10px' }}>
              Upload PDF
            </button>
            {!workflow?.files || workflow.files.length === 0 ? (
              <p style={{ color: '#999', fontSize: '14px', marginTop: '8px' }}>
                No files uploaded yet
              </p>
            ) : null}
          </div>

          <div style={{ marginBottom: '20px' }}>
            <h2>2. Configure Workflow</h2>
            <p style={{ color: '#666', marginBottom: '10px' }}>
              Select which processing steps to include:
            </p>

            <div style={{ marginBottom: '8px' }}>
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  cursor: 'not-allowed',
                  color: '#999',
                }}
              >
                <input
                  type="checkbox"
                  checked={true}
                  disabled={true}
                  style={{ marginRight: '8px', cursor: 'not-allowed' }}
                />
                <span style={{ fontWeight: 'bold' }}>
                  📄 Extract Text (Required)
                </span>
              </label>
            </div>

            <div style={{ marginBottom: '15px' }}>
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  cursor: 'pointer',
                }}
              >
                <input
                  type="checkbox"
                  checked={enableAI}
                  onChange={(e) => setEnableAI(e.target.checked)}
                  style={{ marginRight: '8px', cursor: 'pointer' }}
                />
                <span style={{ fontWeight: 'bold' }}>🤖 AI Summary</span>
                <span
                  style={{ marginLeft: '8px', color: '#666', fontSize: '14px' }}
                >
                  (Summarize text)
                </span>
              </label>

              {enableAI && (
                <div
                  style={{
                    marginLeft: '28px',
                    marginTop: '8px',
                    padding: '10px',
                    backgroundColor: '#f9f9f9',
                    borderRadius: '4px',
                  }}
                >
                  <div
                    style={{
                      fontSize: '14px',
                      fontWeight: '500',
                      marginBottom: '6px',
                      color: '#444',
                    }}
                  >
                    Summary Language:
                  </div>
                  <label
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      cursor: 'pointer',
                      marginBottom: '4px',
                    }}
                  >
                    <input
                      type="radio"
                      value="ja"
                      checked={summaryLanguage === 'ja'}
                      onChange={handleSummaryLanguageChange}
                      style={{ marginRight: '6px', cursor: 'pointer' }}
                    />
                    <span>日本語 (Japanese)</span>
                  </label>
                  <label
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      cursor: 'pointer',
                    }}
                  >
                    <input
                      type="radio"
                      value="en"
                      checked={summaryLanguage === 'en'}
                      onChange={handleSummaryLanguageChange}
                      style={{ marginRight: '6px', cursor: 'pointer' }}
                    />
                    <span>English</span>
                  </label>
                </div>
              )}
            </div>

            <div style={{ marginBottom: '8px' }}>
              <label
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  cursor: 'pointer',
                }}
              >
                <input
                  type="checkbox"
                  checked={enableFormat}
                  onChange={(e) => setEnableFormat(e.target.checked)}
                  style={{ marginRight: '8px', cursor: 'pointer' }}
                />
                <span style={{ fontWeight: 'bold' }}>✏️ Text Formatter</span>
                <span
                  style={{ marginLeft: '8px', color: '#666', fontSize: '14px' }}
                >
                  (Select rules below)
                </span>
              </label>

              {enableFormat && (
                <div
                  style={{
                    marginLeft: '28px',
                    marginTop: '8px',
                    padding: '10px',
                    backgroundColor: '#f9f9f9',
                    borderRadius: '4px',
                  }}
                >
                  <div
                    style={{
                      fontSize: '14px',
                      fontWeight: '500',
                      marginBottom: '6px',
                      color: '#444',
                    }}
                  >
                    Format Rules:
                  </div>

                  {/* Case Conversion */}
                  <div style={{ marginBottom: '8px' }}>
                    <label
                      style={{
                        display: 'flex',
                        alignItems: 'center',
                        cursor: 'pointer',
                        marginBottom: '4px',
                      }}
                    >
                      <input
                        type="checkbox"
                        checked={enableCaseConversion}
                        onChange={(e) =>
                          handleEnableCaseConversionChange(e.target.checked)
                        }
                        style={{ marginRight: '6px', cursor: 'pointer' }}
                      />
                      <span style={{ fontWeight: '500' }}>
                        文字変換 (Case Conversion)
                      </span>
                    </label>
                    {enableCaseConversion && (
                      <div
                        style={{
                          marginLeft: '28px',
                          padding: '8px',
                          backgroundColor: '#ffffff',
                          borderRadius: '4px',
                          border: '1px solid #e0e0e0',
                        }}
                      >
                        <label
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            cursor: 'pointer',
                            marginBottom: '4px',
                          }}
                        >
                          <input
                            type="radio"
                            value="uppercase"
                            checked={caseConversion === 'uppercase'}
                            onChange={handleCaseConversionChange}
                            style={{ marginRight: '6px', cursor: 'pointer' }}
                          />
                          <span>大文字 (Uppercase)</span>
                        </label>
                        <label
                          style={{
                            display: 'flex',
                            alignItems: 'center',
                            cursor: 'pointer',
                          }}
                        >
                          <input
                            type="radio"
                            value="lowercase"
                            checked={caseConversion === 'lowercase'}
                            onChange={handleCaseConversionChange}
                            style={{ marginRight: '6px', cursor: 'pointer' }}
                          />
                          <span>小文字 (Lowercase)</span>
                        </label>
                      </div>
                    )}
                  </div>

                  {/* Other Format Rules */}
                  <label
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      cursor: 'pointer',
                      marginBottom: '4px',
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={otherFormatRules.includes('trim_whitespace')}
                      onChange={() =>
                        handleOtherFormatRuleToggle('trim_whitespace')
                      }
                      style={{ marginRight: '6px', cursor: 'pointer' }}
                    />
                    <span>空白削除 (Trim Whitespace)</span>
                  </label>
                  <label
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      cursor: 'pointer',
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={otherFormatRules.includes('half_to_full_width')}
                      onChange={() =>
                        handleOtherFormatRuleToggle('half_to_full_width')
                      }
                      style={{ marginRight: '6px', cursor: 'pointer' }}
                    />
                    <span>半角→全角 (Half to Full Width)</span>
                  </label>
                </div>
              )}
            </div>

            <p
              style={{ fontSize: '14px', color: '#666', marginBottom: '10px' }}
            >
              Execution order: Extract Text
              {enableAI ? ' -> AI Summary' : ''}
              {enableFormat ? ' -> Formatter' : ''}
            </p>
          </div>

          <div style={{ marginBottom: '20px' }}>
            <h2>3. Run Workflow</h2>

            <div style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
              <label
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  fontSize: '14px',
                  color: '#444',
                }}
              >
                Provider
                <select
                  value={provider}
                  onChange={handleProviderChange}
                  style={{
                    marginTop: '4px',
                    padding: '6px',
                    minWidth: '160px',
                  }}
                >
                  {PROVIDER_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  fontSize: '14px',
                  color: '#444',
                }}
              >
                Model
                <select
                  value={model}
                  onChange={handleModelChange}
                  style={{
                    marginTop: '4px',
                    padding: '6px',
                    minWidth: '220px',
                  }}
                >
                  {MODEL_OPTIONS[provider].map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <button
              onClick={handleRunWorkflow}
              style={{
                padding: '10px 20px',
                backgroundColor: '#4CAF50',
                color: 'white',
                fontSize: '16px',
                fontWeight: 'bold',
              }}
            >
              Run Workflow
            </button>
          </div>
        </>
      )}

      {executionHistory.length > 0 && (
        <div
          style={{
            marginTop: '20px',
            padding: '10px',
            border: '1px solid #ddd',
          }}
        >
          <h2>Execution History ({executionHistory.length})</h2>
          <div style={{ maxHeight: '300px', overflowY: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ backgroundColor: '#f0f0f0' }}>
                  <th style={{ padding: '8px', border: '1px solid #ccc' }}>
                    Created At (UTC)
                  </th>
                  <th style={{ padding: '8px', border: '1px solid #ccc' }}>
                    Status
                  </th>
                  <th style={{ padding: '8px', border: '1px solid #ccc' }}>
                    Action
                  </th>
                </tr>
              </thead>
              <tbody>
                {executionHistory
                  .sort(
                    (a, b) =>
                      new Date(b.created_at).getTime() -
                      new Date(a.created_at).getTime()
                  )
                  .map((exec) => (
                    <tr
                      key={exec.id}
                      style={{
                        backgroundColor:
                          execution?.id === exec.id ? '#e3f2fd' : 'white',
                      }}
                    >
                      <td style={{ padding: '8px', border: '1px solid #ccc' }}>
                        {formatUTCDateTime(exec.created_at)}
                      </td>
                      <td style={{ padding: '8px', border: '1px solid #ccc' }}>
                        <span
                          style={{
                            color:
                              exec.status === 'completed'
                                ? 'green'
                                : exec.status === 'failed'
                                ? 'red'
                                : exec.status === 'running'
                                ? 'blue'
                                : 'gray',
                          }}
                        >
                          {exec.status}
                        </span>
                      </td>
                      <td style={{ padding: '8px', border: '1px solid #ccc' }}>
                        <button
                          onClick={() => handleSelectExecution(exec)}
                          style={{ padding: '5px 10px' }}
                        >
                          View Details
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {execution && (
        <div
          style={{
            marginTop: '20px',
            padding: '10px',
            border: '1px solid #ccc',
          }}
        >
          <h2>Execution Details</h2>
          <p>
            <strong>ID:</strong> {execution.id}
          </p>
          <p>
            <strong>Status:</strong> {execution.status}
            {(execution.status === 'pending' ||
              execution.status === 'running') && (
              <span
                style={{ marginLeft: '10px', color: '#666', fontSize: '14px' }}
              >
                (Auto-refreshing every 5 seconds...)
              </span>
            )}
          </p>
          <p>
            <strong>Created At (UTC):</strong>{' '}
            {formatUTCDateTime(execution.created_at)}
          </p>
          {execution.started_at && (
            <p>
              <strong>Started At (UTC):</strong>{' '}
              {formatUTCDateTime(execution.started_at)}
            </p>
          )}
          {execution.completed_at && (
            <p>
              <strong>Completed At (UTC):</strong>{' '}
              {formatUTCDateTime(execution.completed_at)}
            </p>
          )}
          {execution.node_results &&
            Object.keys(execution.node_results).length > 0 && (
              <div style={{ marginTop: '15px' }}>
                <strong>Step-by-Step Results:</strong>
                {Object.entries(execution.node_results)
                  .sort(([, a], [, b]) => a.order - b.order)
                  .map(([nodeId, result]) => (
                    <div
                      key={nodeId}
                      style={{
                        marginTop: '10px',
                        padding: '10px',
                        border: '1px solid #ddd',
                        backgroundColor: '#f9f9f9',
                      }}
                    >
                      <h4 style={{ margin: '0 0 5px 0' }}>
                        {result.node_type === 'extract_text' &&
                          '📄 Extract Text'}
                        {result.node_type === 'generative_ai' &&
                          '🤖 AI Summary'}
                        {result.node_type === 'formatter' && '✏️ Formatter'}
                        {' (Step ' + (result.order + 1) + ')'}
                      </h4>
                      <pre
                        style={{
                          backgroundColor: '#fff',
                          padding: '8px',
                          overflow: 'auto',
                          margin: 0,
                          fontSize: '12px',
                          maxHeight: '200px',
                        }}
                      >
                        {result.output.text ||
                          JSON.stringify(result.output, null, 2)}
                      </pre>
                    </div>
                  ))}
              </div>
            )}
          {execution.output_data && (
            <div style={{ marginTop: '15px' }}>
              <strong>Final Output:</strong>
              <pre
                style={{
                  backgroundColor: '#f5f5f5',
                  padding: '10px',
                  overflow: 'auto',
                }}
              >
                {JSON.stringify(execution.output_data, null, 2)}
              </pre>
            </div>
          )}
          {execution.error_message && (
            <div style={{ color: 'red' }}>
              <strong>Error:</strong>
              <pre
                style={{
                  backgroundColor: '#ffebee',
                  padding: '10px',
                  overflow: 'auto',
                }}
              >
                {execution.error_message}
              </pre>
            </div>
          )}
          <button onClick={handleCheckStatus} style={{ padding: '5px 10px' }}>
            Refresh Status
          </button>
        </div>
      )}
    </div>
  );
}

export default App;
