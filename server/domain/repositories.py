"""リポジトリインターフェース"""
from abc import ABC, abstractmethod
from typing import Optional, List
from .entities import Workflow, Node, WorkflowExecution, UploadedFile


class IWorkflowRepository(ABC):
    """ワークフローリポジトリのインターフェース"""

    @abstractmethod
    def create(self, workflow: Workflow) -> Workflow:
        pass

    @abstractmethod
    def get_by_id(self, workflow_id: str) -> Optional[Workflow]:
        pass

    @abstractmethod
    def get_all(self) -> List[Workflow]:
        pass

    @abstractmethod
    def update(self, workflow: Workflow) -> Workflow:
        pass

    @abstractmethod
    def delete(self, workflow_id: str) -> bool:
        pass

    @abstractmethod
    def add_node(self, workflow_id: str, node: Node) -> Node:
        pass

    @abstractmethod
    def clear_nodes(self, workflow_id: str) -> None:
        pass


class IExecutionRepository(ABC):
    """実行履歴リポジトリのインターフェース"""

    @abstractmethod
    def create(self, execution: WorkflowExecution) -> WorkflowExecution:
        pass

    @abstractmethod
    def get_by_id(self, execution_id: str) -> Optional[WorkflowExecution]:
        pass

    @abstractmethod
    def get_by_workflow_id(self, workflow_id: str) -> List[WorkflowExecution]:
        pass

    @abstractmethod
    def update(self, execution: WorkflowExecution) -> WorkflowExecution:
        pass


class IFileRepository(ABC):
    """ファイルリポジトリのインターフェース"""

    @abstractmethod
    def create(self, file: UploadedFile) -> UploadedFile:
        pass

    @abstractmethod
    def get_by_id(self, file_id: str) -> Optional[UploadedFile]:
        pass

    @abstractmethod
    def get_by_workflow_id(self, workflow_id: str) -> List[UploadedFile]:
        pass

    @abstractmethod
    def delete(self, file_id: str) -> bool:
        pass
