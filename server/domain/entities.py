"""ドメインエンティティ"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, List, Optional
from enum import Enum


class NodeType(str, Enum):
    EXTRACT_TEXT = "extract_text"
    GENERATIVE_AI = "generative_ai"
    FORMATTER = "formatter"


class ExecutionStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Node:
    id: str
    workflow_id: str
    node_type: NodeType
    config: Dict[str, Any]
    order: int

    def validate_config(self) -> None:
        if self.node_type == NodeType.EXTRACT_TEXT:
            if "file_path" not in self.config:
                raise ValueError("file_path is required for extract_text node")

        elif self.node_type == NodeType.GENERATIVE_AI:
            if "prompt" not in self.config:
                raise ValueError("prompt is required for generative_ai node")

        elif self.node_type == NodeType.FORMATTER:
            if "rules" not in self.config:
                raise ValueError("rules is required for formatter node")
            if not isinstance(self.config["rules"], list):
                raise ValueError("rules must be a list")


@dataclass
class Workflow:
    id: str
    name: str
    nodes: List[Node] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def add_node(self, node: Node) -> None:
        node.validate_config()
        self.nodes.append(node)
        self.updated_at = datetime.utcnow()

    def get_sorted_nodes(self) -> List[Node]:
        return sorted(self.nodes, key=lambda n: n.order)

    def validate(self) -> None:
        if not self.name:
            raise ValueError("Workflow name is required")
        for node in self.nodes:
            node.validate_config()


@dataclass
class WorkflowExecution:
    id: str
    workflow_id: str
    status: ExecutionStatus
    celery_task_id: Optional[str] = None
    input_data: Optional[Dict[str, Any]] = None
    output_data: Optional[Dict[str, Any]] = None
    node_results: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def start(self) -> None:
        self.status = ExecutionStatus.RUNNING
        self.started_at = datetime.utcnow()

    def complete(self, output_data: Dict[str, Any], node_results: Optional[Dict[str, Any]] = None) -> None:
        self.status = ExecutionStatus.COMPLETED
        self.output_data = output_data
        self.node_results = node_results
        self.completed_at = datetime.utcnow()

    def fail(self, error_message: str) -> None:
        self.status = ExecutionStatus.FAILED
        self.error_message = error_message
        self.completed_at = datetime.utcnow()

    def is_finished(self) -> bool:
        return self.status in [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED]


@dataclass
class UploadedFile:
    id: str
    workflow_id: Optional[str]
    filename: str
    file_path: str
    content_type: str
    file_size: int
    uploaded_at: datetime = field(default_factory=datetime.utcnow)

    def validate(self) -> None:
        if not self.filename:
            raise ValueError("filename is required")
        if not self.file_path:
            raise ValueError("file_path is required")
        if self.file_size < 0:
            raise ValueError("file_size must be positive")
        if not self.content_type.startswith("application/pdf"):
            raise ValueError("Only PDF files are allowed")
