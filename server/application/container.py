"""
アプリケーションサービスのコンテナ

FastAPIエンドポイントやCeleryタスクから共通で利用するユースケースを
生成するためのヘルパーを提供します。
"""
from dataclasses import dataclass
from sqlalchemy.orm import Session
import os

from domain.services.node_executor_service import NodeExecutorService
from domain.services.workflow_executor_service import WorkflowExecutorService

from infrastructure.repositories.workflow_repository import WorkflowRepository
from infrastructure.repositories.execution_repository import ExecutionRepository
from infrastructure.repositories.file_repository import FileRepository
from infrastructure.services.pdf_extractor import PdfTextExtractor
from infrastructure.services.llm_service import LLMService
from infrastructure.services.text_formatter import TextFormatterService

from application.use_cases.workflow_use_cases import (
    CreateWorkflowUseCase,
    GetWorkflowUseCase,
    AddNodeUseCase,
    ClearNodesUseCase,
)
from application.use_cases.file_use_cases import UploadFileUseCase, GetFileUseCase
from application.use_cases.execution_use_cases import (
    StartWorkflowExecutionUseCase,
    AssignCeleryTaskIdUseCase,
    ProcessWorkflowExecutionUseCase,
    GetExecutionStatusUseCase,
)


@dataclass
class UseCaseContainer:
    """ユースケースをまとめたコンテナ"""

    create_workflow: CreateWorkflowUseCase
    get_workflow: GetWorkflowUseCase
    add_node: AddNodeUseCase
    clear_nodes: ClearNodesUseCase
    upload_file: UploadFileUseCase
    get_file: GetFileUseCase
    start_workflow_execution: StartWorkflowExecutionUseCase
    assign_celery_task_id: AssignCeleryTaskIdUseCase
    process_workflow_execution: ProcessWorkflowExecutionUseCase
    get_execution_status: GetExecutionStatusUseCase

    # リポジトリへの直接アクセス
    execution_repository: "ExecutionRepository"
    workflow_repository: "WorkflowRepository"
    file_repository: "FileRepository"


def build_use_case_container(session: Session) -> UseCaseContainer:
    """
    データベースセッションからユースケースのコンテナを生成
    """
    workflow_repository = WorkflowRepository(session)
    execution_repository = ExecutionRepository(session)
    file_repository = FileRepository(session)

    text_extractor = PdfTextExtractor()
    llm_service = LLMService()
    text_formatter = TextFormatterService()

    node_executor_service = NodeExecutorService(
        text_extractor=text_extractor,
        llm_service=llm_service,
        text_formatter=text_formatter,
    )
    workflow_executor_service = WorkflowExecutorService(
        node_executor=node_executor_service
    )

    upload_dir = os.getenv("UPLOAD_DIR", "./uploads")

    return UseCaseContainer(
        create_workflow=CreateWorkflowUseCase(workflow_repository),
        get_workflow=GetWorkflowUseCase(workflow_repository),
        add_node=AddNodeUseCase(workflow_repository),
        clear_nodes=ClearNodesUseCase(workflow_repository),
        upload_file=UploadFileUseCase(
            file_repository=file_repository,
            workflow_repository=workflow_repository,
            upload_dir=upload_dir,
        ),
        get_file=GetFileUseCase(file_repository),
        start_workflow_execution=StartWorkflowExecutionUseCase(
            workflow_repository=workflow_repository,
            execution_repository=execution_repository,
        ),
        assign_celery_task_id=AssignCeleryTaskIdUseCase(execution_repository),
        process_workflow_execution=ProcessWorkflowExecutionUseCase(
            workflow_repository=workflow_repository,
            execution_repository=execution_repository,
            workflow_executor=workflow_executor_service,
        ),
        get_execution_status=GetExecutionStatusUseCase(execution_repository),
        execution_repository=execution_repository,
        workflow_repository=workflow_repository,
        file_repository=file_repository,
    )
