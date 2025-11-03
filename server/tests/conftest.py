"""
pytest設定ファイル

テストで共通的に使用するフィクスチャとヘルパーを定義します。
"""
import pytest
from unittest.mock import Mock
from datetime import datetime
from uuid import uuid4

# ドメイン層
from domain.entities import (
    Workflow, Node, WorkflowExecution, UploadedFile,
    NodeType, ExecutionStatus
)
from domain.services.node_executor_service import (
    ITextExtractor, ILLMService, ITextFormatter,
    NodeExecutorService
)
from domain.services.workflow_executor_service import WorkflowExecutorService

# インフラストラクチャ層
from infrastructure.services.pdf_extractor import PdfTextExtractor
from infrastructure.services.text_formatter import TextFormatterService
from infrastructure.services.llm_service import LLMService


# ================ ドメインエンティティのフィクスチャ ================

@pytest.fixture
def workflow():
    """ワークフローエンティティのフィクスチャ"""
    return Workflow(
        id=str(uuid4()),
        name="Test Workflow",
        nodes=[],
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )


@pytest.fixture
def extract_text_node():
    """テキスト抽出ノードのフィクスチャ"""
    return Node(
        id=str(uuid4()),
        workflow_id=str(uuid4()),
        node_type=NodeType.EXTRACT_TEXT,
        config={"file_path": "/test/file.pdf"},
        order=0
    )


@pytest.fixture
def generative_ai_node():
    """生成AIノードのフィクスチャ"""
    return Node(
        id=str(uuid4()),
        workflow_id=str(uuid4()),
        node_type=NodeType.GENERATIVE_AI,
        config={
            "provider": "gemini",
            "model": "gemini-2.5-flash",
            "prompt": "Summarize the following text",
            "temperature": 0.7,
            "max_tokens": 1000
        },
        order=1
    )


@pytest.fixture
def formatter_node():
    """フォーマッターノードのフィクスチャ"""
    return Node(
        id=str(uuid4()),
        workflow_id=str(uuid4()),
        node_type=NodeType.FORMATTER,
        config={
            "rules": [
                {"type": "to_uppercase"},
                {"type": "trim_whitespace"}
            ]
        },
        order=2
    )


@pytest.fixture
def workflow_execution():
    """ワークフロー実行エンティティのフィクスチャ"""
    return WorkflowExecution(
        id=str(uuid4()),
        workflow_id=str(uuid4()),
        status=ExecutionStatus.PENDING,
        created_at=datetime.utcnow()
    )


@pytest.fixture
def uploaded_file():
    """アップロードファイルエンティティのフィクスチャ"""
    return UploadedFile(
        id=str(uuid4()),
        workflow_id=str(uuid4()),
        filename="DesignDocSample.pdf",
        file_path="/test/DesignDocSample.pdf",
        content_type="application/pdf",
        file_size=1024,
        uploaded_at=datetime.utcnow()
    )


# ================ モックサービスのフィクスチャ ================

@pytest.fixture
def mock_text_extractor():
    """テキスト抽出サービスのモック"""
    mock = Mock(spec=ITextExtractor)
    mock.extract_from_pdf.return_value = "Extracted text from PDF"
    return mock


@pytest.fixture
def mock_llm_service():
    """LLMサービスのモック"""
    mock = Mock(spec=ILLMService)
    mock.generate.return_value = "Generated text from LLM"
    return mock


@pytest.fixture
def mock_text_formatter():
    """テキスト整形サービスのモック"""
    mock = Mock(spec=ITextFormatter)
    mock.format.return_value = "FORMATTED TEXT"
    return mock


@pytest.fixture
def node_executor_service(mock_text_extractor, mock_llm_service, mock_text_formatter):
    """ノード実行サービスのフィクスチャ"""
    return NodeExecutorService(
        text_extractor=mock_text_extractor,
        llm_service=mock_llm_service,
        text_formatter=mock_text_formatter
    )


@pytest.fixture
def workflow_executor_service(node_executor_service):
    """ワークフロー実行サービスのフィクスチャ"""
    return WorkflowExecutorService(node_executor=node_executor_service)


# ================ リポジトリのモックフィクスチャ ================

@pytest.fixture
def mock_workflow_repository():
    """ワークフローリポジトリのモック"""
    from domain.repositories import IWorkflowRepository
    return Mock(spec=IWorkflowRepository)


@pytest.fixture
def mock_execution_repository():
    """実行リポジトリのモック"""
    from domain.repositories import IExecutionRepository
    return Mock(spec=IExecutionRepository)


@pytest.fixture
def mock_file_repository():
    """ファイルリポジトリのモック"""
    from domain.repositories import IFileRepository
    return Mock(spec=IFileRepository)
