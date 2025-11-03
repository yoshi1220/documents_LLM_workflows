"""ワークフローリポジトリの実装"""
from typing import Optional, List
from sqlalchemy.orm import Session
from datetime import datetime

from domain.entities import Workflow, Node, NodeType
from domain.repositories import IWorkflowRepository
from database import WorkflowDB, NodeDB


class WorkflowRepository(IWorkflowRepository):
    """SQLAlchemyを使用したワークフローの永続化"""

    def __init__(self, session: Session):
        self.session = session

    def create(self, workflow: Workflow) -> Workflow:
        db_workflow = WorkflowDB(
            id=workflow.id,
            name=workflow.name,
            created_at=workflow.created_at,
            updated_at=workflow.updated_at
        )

        self.session.add(db_workflow)
        self.session.commit()
        self.session.refresh(db_workflow)

        return self._to_entity(db_workflow)

    def get_by_id(self, workflow_id: str) -> Optional[Workflow]:
        db_workflow = self.session.query(WorkflowDB).filter(
            WorkflowDB.id == workflow_id
        ).first()

        if not db_workflow:
            return None

        return self._to_entity(db_workflow)

    def get_all(self) -> List[Workflow]:
        db_workflows = self.session.query(WorkflowDB).all()
        return [self._to_entity(wf) for wf in db_workflows]

    def update(self, workflow: Workflow) -> Workflow:
        db_workflow = self.session.query(WorkflowDB).filter(
            WorkflowDB.id == workflow.id
        ).first()

        if not db_workflow:
            raise ValueError(f"Workflow not found: {workflow.id}")

        db_workflow.name = workflow.name
        db_workflow.updated_at = datetime.utcnow()

        self.session.commit()
        self.session.refresh(db_workflow)

        return self._to_entity(db_workflow)

    def delete(self, workflow_id: str) -> bool:
        db_workflow = self.session.query(WorkflowDB).filter(
            WorkflowDB.id == workflow_id
        ).first()

        if not db_workflow:
            return False

        self.session.delete(db_workflow)
        self.session.commit()

        return True

    def add_node(self, workflow_id: str, node: Node) -> Node:
        db_node = NodeDB(
            id=node.id,
            workflow_id=workflow_id,
            node_type=node.node_type.value,
            config=node.config,
            order=node.order
        )

        self.session.add(db_node)
        self.session.commit()
        self.session.refresh(db_node)

        return self._node_to_entity(db_node)

    def clear_nodes(self, workflow_id: str) -> None:
        """ワークフローの全ノードを削除"""
        self.session.query(NodeDB).filter(
            NodeDB.workflow_id == workflow_id
        ).delete()
        self.session.commit()

    def _to_entity(self, db_workflow: WorkflowDB) -> Workflow:
        """データベースモデルをエンティティに変換"""
        nodes = [self._node_to_entity(node) for node in db_workflow.nodes]

        return Workflow(
            id=db_workflow.id,
            name=db_workflow.name,
            nodes=nodes,
            created_at=db_workflow.created_at,
            updated_at=db_workflow.updated_at
        )

    def _node_to_entity(self, db_node: NodeDB) -> Node:
        """データベースノードモデルをエンティティに変換"""
        return Node(
            id=db_node.id,
            workflow_id=db_node.workflow_id,
            node_type=NodeType(db_node.node_type),
            config=db_node.config,
            order=db_node.order
        )
