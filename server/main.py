from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import os

from models import NodeType
from schemas import (
    CreateWorkflowRequest,
    CreateWorkflowResponse,
    WorkflowDetailResponse,
    AddNodeRequest,
    AddNodeResponse,
    FileUploadResponse,
    RunWorkflowRequest,
    ExecutionStartResponse,
    ExecutionStatusResponse,
)
from database import (
    get_db,
    init_db,
)
from application.container import UseCaseContainer, build_use_case_container
from domain.entities import NodeType as DomainNodeType
from tasks import execute_workflow_task

app = FastAPI(title="Workflow App")

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_use_case_container(
    db: Session = Depends(get_db),
) -> UseCaseContainer:
    """現在のリクエスト用のユースケースコンテナを生成"""
    return build_use_case_container(db)


@app.on_event("startup")
def startup_event():
    """アプリケーション起動時にDBを初期化"""
    init_db()

    # アップロードディレクトリを作成
    upload_dir = os.getenv("UPLOAD_DIR", "./uploads")
    os.makedirs(upload_dir, exist_ok=True)


@app.get("/")
def read_root():
    return {"message": "Workflow API is running"}


@app.get("/workflows")
def list_workflows(
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ワークフロー一覧を取得"""
    workflows = container.workflow_repository.get_all()
    return [
        {
            "id": wf.id,
            "name": wf.name,
            "node_count": len(wf.nodes),
            "created_at": wf.created_at,
            "updated_at": wf.updated_at,
        }
        for wf in workflows
    ]


@app.post("/workflows", response_model=CreateWorkflowResponse)
def create_workflow(
    req: CreateWorkflowRequest,
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ワークフローを作成"""
    workflow = container.create_workflow.execute(req.name)
    return CreateWorkflowResponse(id=workflow.id, name=workflow.name)


@app.get("/workflows/{wf_id}", response_model=WorkflowDetailResponse)
def get_workflow(
    wf_id: str,
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ワークフローを取得"""
    workflow = container.get_workflow.execute(wf_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")

    nodes = [
        {
            "id": node.id,
            "node_type": node.node_type.value,
            "config": node.config,
            "order": node.order,
        }
        for node in workflow.nodes
    ]

    # ワークフローに関連するファイルを取得
    uploaded_files = container.file_repository.get_by_workflow_id(wf_id)
    from schemas import UploadedFileInfo
    files = [
        UploadedFileInfo(
            id=file.id,
            filename=file.filename,
            file_size=file.file_size,
            file_path=file.file_path,
            content_type=file.content_type,
            uploaded_at=file.uploaded_at,
        )
        for file in uploaded_files
    ]

    return WorkflowDetailResponse(
        id=workflow.id,
        name=workflow.name,
        nodes=nodes,
        files=files,
        created_at=workflow.created_at,
        updated_at=workflow.updated_at,
    )


@app.delete("/workflows/{wf_id}")
def delete_workflow(
    wf_id: str,
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ワークフローを削除"""
    success = container.workflow_repository.delete(wf_id)
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return {"message": "Workflow deleted successfully"}


@app.post("/workflows/{wf_id}/nodes", response_model=AddNodeResponse)
def add_node(
    wf_id: str,
    req: AddNodeRequest,
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ワークフローにノードを追加"""
    print(f"[DEBUG] add_node called with wf_id={wf_id}, node_type={req.node_type}, config={req.config}")

    try:
        node_type = DomainNodeType(req.node_type.value)
    except ValueError as exc:
        print(f"[ERROR] Invalid node type: {exc}")
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        node = container.add_node.execute(wf_id, node_type, req.config)
        print(f"[DEBUG] Node added successfully: {node.id}")
    except ValueError as exc:
        print(f"[ERROR] Failed to add node: {exc}")
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return AddNodeResponse(message="Node added", node_id=node.id)


@app.post("/workflows/{wf_id}/files", response_model=FileUploadResponse)
async def upload_file(
    wf_id: str,
    file: UploadFile = File(...),
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ファイルをアップロード"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    try:
        file_bytes = await file.read()
        uploaded = container.upload_file.execute(
            workflow_id=wf_id,
            filename=file.filename,
            content_type=file.content_type or "application/pdf",
            file_content=file_bytes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return FileUploadResponse(
        file_id=uploaded.id,
        filename=uploaded.filename,
        file_size=uploaded.file_size,
        file_path=uploaded.file_path,
    )


@app.post("/workflows/{wf_id}/run", response_model=ExecutionStartResponse)
def run_workflow(
    wf_id: str,
    req: RunWorkflowRequest,
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ワークフローを実行（非同期処理として起動）"""
    try:
        # 既存のノードをすべて削除
        container.clear_nodes.execute(wf_id)

        # 最新のアップロードファイルを取得
        files = container.file_repository.get_by_workflow_id(wf_id)
        if not files:
            raise ValueError("No file uploaded for this workflow")

        latest_file = max(files, key=lambda f: f.uploaded_at)

        # ノードを順番に追加
        order = 0

        # 1. Extract Text (必須)
        container.add_node.execute(
            wf_id,
            DomainNodeType.EXTRACT_TEXT,
            {"file_path": latest_file.file_path}
        )
        order += 1

        # 2. AI Summary (オプション)
        if req.enable_ai:
            provider_input = (req.provider or os.getenv("DEFAULT_LLM_PROVIDER", "gemini"))
            provider_key = provider_input.lower()
            default_models = {
                "gemini": os.getenv("DEFAULT_GEMINI_MODEL", "gemini-2.5-flash"),
                "openai": os.getenv("DEFAULT_OPENAI_MODEL", "gpt-5"),
                "anthropic": os.getenv("DEFAULT_ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929"),
            }

            selected_model = req.model or default_models.get(provider_key)
            if not selected_model:
                provider_key = "gemini"
                selected_model = default_models.get("gemini", "gemini-2.5-flash")

            # 要約プロンプトを言語に応じて設定
            summary_prompts = {
                "ja": "以下のテキストを日本語で要約してください。",
                "en": "Summarize the following text in English."
            }
            summary_prompt = summary_prompts.get(req.summary_language, summary_prompts["ja"])

            container.add_node.execute(
                wf_id,
                DomainNodeType.GENERATIVE_AI,
                {
                    "provider": provider_key,
                    "model": selected_model,
                    "prompt": summary_prompt,
                    "temperature": 0.7,
                    "max_tokens": 4096,
                }
            )
            order += 1

        # 3. Formatter (オプション)
        if req.enable_format and req.format_rules:
            # ユーザーが選択したフォーマットルールを適用
            rules = [{"type": rule} for rule in req.format_rules]
            container.add_node.execute(
                wf_id,
                DomainNodeType.FORMATTER,
                {
                    "rules": rules
                }
            )
            order += 1

        execution = container.start_workflow_execution.execute(wf_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    task = execute_workflow_task.delay(execution.id)
    execution = container.assign_celery_task_id.execute(execution.id, task.id)

    return ExecutionStartResponse(
        execution_id=execution.id,
        workflow_id=execution.workflow_id,
        status=execution.status.value,
        created_at=execution.created_at,
    )


@app.get("/workflows/{wf_id}/executions")
def get_execution_history(
    wf_id: str,
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """ワークフローの実行履歴一覧を取得"""
    executions = container.execution_repository.get_by_workflow_id(wf_id)

    return [
        ExecutionStatusResponse(
            id=execution.id,
            workflow_id=execution.workflow_id,
            status=execution.status.value,
            celery_task_id=execution.celery_task_id,
            input_data=execution.input_data,
            output_data=execution.output_data,
            node_results=execution.node_results,
            error_message=execution.error_message,
            started_at=execution.started_at,
            completed_at=execution.completed_at,
            created_at=execution.created_at,
        )
        for execution in executions
    ]


@app.get("/workflows/{wf_id}/executions/{exec_id}", response_model=ExecutionStatusResponse)
def get_execution_status(
    wf_id: str,
    exec_id: str,
    container: UseCaseContainer = Depends(get_use_case_container),
):
    """実行状態を取得"""
    execution = container.get_execution_status.execute(exec_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    if execution.workflow_id != wf_id:
        raise HTTPException(status_code=404, detail="Execution not found")

    return ExecutionStatusResponse(
        id=execution.id,
        workflow_id=execution.workflow_id,
        status=execution.status.value,
        celery_task_id=execution.celery_task_id,
        input_data=execution.input_data,
        output_data=execution.output_data,
        node_results=execution.node_results,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
    )
