"""実行リポジトリの実装"""
from typing import Optional, List
from sqlalchemy.orm import Session
from datetime import datetime

from domain.entities import WorkflowExecution, ExecutionStatus
from domain.repositories import IExecutionRepository
from database import WorkflowExecutionDB


class ExecutionRepository(IExecutionRepository):
    """SQLAlchemyを使用した実行履歴の永続化"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, execution: WorkflowExecution) -> WorkflowExecution:
        db_execution = WorkflowExecutionDB(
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
            created_at=execution.created_at
        )

        self.session.add(db_execution)
        self.session.commit()
        self.session.refresh(db_execution)

        return self._to_entity(db_execution)

    def get_by_id(self, execution_id: str) -> Optional[WorkflowExecution]:
        db_execution = self.session.query(WorkflowExecutionDB).filter(
            WorkflowExecutionDB.id == execution_id
        ).first()

        if not db_execution:
            return None

        return self._to_entity(db_execution)

    def get_by_workflow_id(self, workflow_id: str) -> List[WorkflowExecution]:
        db_executions = self.session.query(WorkflowExecutionDB).filter(
            WorkflowExecutionDB.workflow_id == workflow_id
        ).all()

        return [self._to_entity(ex) for ex in db_executions]

    def update(self, execution: WorkflowExecution) -> WorkflowExecution:
        db_execution = self.session.query(WorkflowExecutionDB).filter(
            WorkflowExecutionDB.id == execution.id
        ).first()

        if not db_execution:
            raise ValueError(f"Execution not found: {execution.id}")

        db_execution.status = execution.status.value
        db_execution.celery_task_id = execution.celery_task_id
        db_execution.input_data = execution.input_data
        db_execution.output_data = execution.output_data
        db_execution.node_results = execution.node_results
        db_execution.error_message = execution.error_message
        db_execution.started_at = execution.started_at
        db_execution.completed_at = execution.completed_at

        self.session.commit()
        self.session.refresh(db_execution)

        return self._to_entity(db_execution)

    def _to_entity(self, db_execution: WorkflowExecutionDB) -> WorkflowExecution:
        """データベースモデルをエンティティに変換"""
        return WorkflowExecution(
            id=db_execution.id,
            workflow_id=db_execution.workflow_id,
            status=ExecutionStatus(db_execution.status),
            celery_task_id=db_execution.celery_task_id,
            input_data=db_execution.input_data,
            output_data=db_execution.output_data,
            node_results=db_execution.node_results,
            error_message=db_execution.error_message,
            started_at=db_execution.started_at,
            completed_at=db_execution.completed_at,
            created_at=db_execution.created_at,
        )
