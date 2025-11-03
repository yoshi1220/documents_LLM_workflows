from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import datetime
from models import NodeType


# Workflow Schemas
class CreateWorkflowRequest(BaseModel):
    name: str


class CreateWorkflowResponse(BaseModel):
    id: str
    name: str


class WorkflowDetailResponse(BaseModel):
    id: str
    name: str
    nodes: List[dict]
    files: List["UploadedFileInfo"]
    created_at: datetime
    updated_at: datetime


# Node Schemas
class AddNodeRequest(BaseModel):
    node_type: NodeType
    config: dict


class AddNodeResponse(BaseModel):
    message: str
    node_id: str


# File Upload Schemas
class FileUploadResponse(BaseModel):
    file_id: str
    filename: str
    file_size: int
    file_path: str


class UploadedFileInfo(BaseModel):
    id: str
    filename: str
    file_size: int
    file_path: str
    content_type: str
    uploaded_at: datetime


# Execution Schemas
class RunWorkflowRequest(BaseModel):
    enable_ai: bool = False
    enable_format: bool = False
    provider: str | None = None
    model: str | None = None
    summary_language: str = "ja"  # "ja" or "en"
    format_rules: List[str] = []  # ["to_uppercase", "trim_whitespace", etc.]


class ExecutionStartResponse(BaseModel):
    execution_id: str
    workflow_id: str
    status: str
    created_at: datetime


class ExecutionStatusResponse(BaseModel):
    id: str
    workflow_id: str
    status: str
    celery_task_id: Optional[str] = None
    input_data: Optional[dict] = None
    output_data: Optional[dict] = None
    node_results: Optional[dict] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
