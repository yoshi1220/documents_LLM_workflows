"""ワークフロー関連のユースケース"""
from typing import Dict, Any, Optional
from uuid import uuid4
from datetime import datetime

from domain.entities import Workflow, Node, NodeType
from domain.repositories import IWorkflowRepository


class CreateWorkflowUseCase:
    """ワークフロー作成ユースケース"""

    def __init__(self, workflow_repository: IWorkflowRepository):
        self.workflow_repository = workflow_repository

    def execute(self, name: str) -> Workflow:
        if not name:
            raise ValueError("Workflow name is required")

        workflow = Workflow(
            id=str(uuid4()),
            name=name,
            nodes=[],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        return self.workflow_repository.create(workflow)


class GetWorkflowUseCase:
    """ワークフロー取得ユースケース"""

    def __init__(self, workflow_repository: IWorkflowRepository):
        self.workflow_repository = workflow_repository

    def execute(self, workflow_id: str) -> Optional[Workflow]:
        return self.workflow_repository.get_by_id(workflow_id)


class AddNodeUseCase:
    """ノード追加ユースケース"""

    def __init__(self, workflow_repository: IWorkflowRepository):
        self.workflow_repository = workflow_repository

    def execute(
        self,
        workflow_id: str,
        node_type: NodeType,
        config: Dict[str, Any]
    ) -> Node:
        workflow = self.workflow_repository.get_by_id(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        node = Node(
            id=str(uuid4()),
            workflow_id=workflow_id,
            node_type=node_type,
            config=config,
            order=len(workflow.nodes)
        )

        node.validate_config()
        return self.workflow_repository.add_node(workflow_id, node)


class ClearNodesUseCase:
    """ワークフローの全ノードをクリア"""

    def __init__(self, workflow_repository: IWorkflowRepository):
        self.workflow_repository = workflow_repository

    def execute(self, workflow_id: str) -> None:
        workflow = self.workflow_repository.get_by_id(workflow_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {workflow_id}")

        self.workflow_repository.clear_nodes(workflow_id)
