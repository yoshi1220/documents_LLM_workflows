"""ワークフロー実行関連のユースケース"""
from typing import Optional
from uuid import uuid4
from datetime import datetime

from domain.entities import WorkflowExecution, ExecutionStatus
from domain.repositories import IWorkflowRepository, IExecutionRepository
from domain.services.workflow_executor_service import WorkflowExecutorService


class StartWorkflowExecutionUseCase:
    """ワークフロー実行開始ユースケース（非同期実行のトリガー）"""

    def __init__(
        self,
        workflow_repository: IWorkflowRepository,
        execution_repository: IExecutionRepository,
    ):
        self.workflow_repository = workflow_repository
        self.execution_repository = execution_repository

    def execute(self, workflow_id: str) -> WorkflowExecution:
        """実行レコードを作成し、ステータスpendingで保存"""
        workflow = self.workflow_repository.get_by_id(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        execution = WorkflowExecution(
            id=str(uuid4()),
            workflow_id=workflow_id,
            status=ExecutionStatus.PENDING,
            created_at=datetime.utcnow(),
        )
        return self.execution_repository.create(execution)


class AssignCeleryTaskIdUseCase:
    """CeleryタスクIDを紐付けるユースケース"""

    def __init__(self, execution_repository: IExecutionRepository):
        self.execution_repository = execution_repository

    def execute(self, execution_id: str, celery_task_id: str) -> WorkflowExecution:
        execution = self.execution_repository.get_by_id(execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")

        execution.celery_task_id = celery_task_id
        return self.execution_repository.update(execution)


class ProcessWorkflowExecutionUseCase:
    """実際のワークフロー処理を担当するユースケース"""

    def __init__(
        self,
        workflow_repository: IWorkflowRepository,
        execution_repository: IExecutionRepository,
        workflow_executor: WorkflowExecutorService,
    ):
        self.workflow_repository = workflow_repository
        self.execution_repository = execution_repository
        self.workflow_executor = workflow_executor

    def execute(self, execution_id: str) -> WorkflowExecution:
        """実行IDを受け取り、ワークフローを処理"""
        execution = self.execution_repository.get_by_id(execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")

        workflow = self.workflow_repository.get_by_id(execution.workflow_id)
        if not workflow:
            execution.fail(f"Workflow not found: {execution.workflow_id}")
            return self.execution_repository.update(execution)

        # 実行を開始してステータスを永続化
        execution.start()
        self.execution_repository.update(execution)

        # ワークフローを処理
        execution = self.workflow_executor.execute(
            workflow,
            execution,
            start_execution=False,
        )

        return self.execution_repository.update(execution)


class GetExecutionStatusUseCase:
    """実行状態取得ユースケース"""

    def __init__(self, execution_repository: IExecutionRepository):
        self.execution_repository = execution_repository

    def execute(self, execution_id: str) -> Optional[WorkflowExecution]:
        return self.execution_repository.get_by_id(execution_id)
