from typing import List, Optional
from enum import Enum
from pydantic import BaseModel


class NodeType(str, Enum):
    EXTRACT_TEXT = "extract_text"
    GENERATIVE_AI = "generative_ai"
    FORMATTER = "formatter"


class Node(BaseModel):
    id: str
    node_type: NodeType
    config: dict  # Node-specific parameters


class Workflow(BaseModel):
    id: str
    name: str
    nodes: List[Node] = []


# Resolve forward reference
Workflow.model_rebuild()
