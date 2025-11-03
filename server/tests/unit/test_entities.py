"""
ドメインエンティティの単体テスト

エンティティのバリデーションとビジネスロジックをテストします。
"""
import pytest
from datetime import datetime
from uuid import uuid4

from domain.entities import (
    Workflow, Node, WorkflowExecution, UploadedFile,
    NodeType, ExecutionStatus
)


class TestNode:
    """Nodeエンティティのテスト"""

    def test_validate_config_extract_text_valid(self):
        """テキスト抽出ノードの正常な設定"""
        node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.EXTRACT_TEXT,
            config={"file_path": "/test/file.pdf"},
            order=0
        )
        # エラーが発生しないことを確認
        node.validate_config()

    def test_validate_config_extract_text_missing_file_path(self):
        """テキスト抽出ノードでfile_pathが欠けている場合"""
        node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.EXTRACT_TEXT,
            config={},
            order=0
        )
        with pytest.raises(ValueError, match="file_path is required"):
            node.validate_config()

    def test_validate_config_generative_ai_valid(self):
        """生成AIノードの正常な設定"""
        node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.GENERATIVE_AI,
            config={"prompt": "Test prompt"},
            order=0
        )
        node.validate_config()

    def test_validate_config_generative_ai_missing_prompt(self):
        """生成AIノードでpromptが欠けている場合"""
        node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.GENERATIVE_AI,
            config={},
            order=0
        )
        with pytest.raises(ValueError, match="prompt is required"):
            node.validate_config()

    def test_validate_config_formatter_valid(self):
        """フォーマッターノードの正常な設定"""
        node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.FORMATTER,
            config={"rules": [{"type": "to_uppercase"}]},
            order=0
        )
        node.validate_config()

    def test_validate_config_formatter_missing_rules(self):
        """フォーマッターノードでrulesが欠けている場合"""
        node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.FORMATTER,
            config={},
            order=0
        )
        with pytest.raises(ValueError, match="rules is required"):
            node.validate_config()

    def test_validate_config_formatter_rules_not_list(self):
        """フォーマッターノードでrulesがリストでない場合"""
        node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.FORMATTER,
            config={"rules": "not a list"},
            order=0
        )
        with pytest.raises(ValueError, match="rules must be a list"):
            node.validate_config()


class TestWorkflow:
    """Workflowエンティティのテスト"""

    def test_add_node(self, workflow, extract_text_node):
        """ノードの追加"""
        workflow.add_node(extract_text_node)
        assert len(workflow.nodes) == 1
        assert workflow.nodes[0] == extract_text_node

    def test_add_node_invalid_config(self, workflow):
        """不正な設定のノードを追加"""
        invalid_node = Node(
            id=str(uuid4()),
            workflow_id=workflow.id,
            node_type=NodeType.EXTRACT_TEXT,
            config={},  # file_pathが欠けている
            order=0
        )
        with pytest.raises(ValueError):
            workflow.add_node(invalid_node)

    def test_get_sorted_nodes(self, workflow):
        """ノードを実行順にソート"""
        node1 = Node(
            id=str(uuid4()),
            workflow_id=workflow.id,
            node_type=NodeType.FORMATTER,
            config={"rules": []},
            order=2
        )
        node2 = Node(
            id=str(uuid4()),
            workflow_id=workflow.id,
            node_type=NodeType.EXTRACT_TEXT,
            config={"file_path": "/DesignDocSample.pdf"},
            order=0
        )
        node3 = Node(
            id=str(uuid4()),
            workflow_id=workflow.id,
            node_type=NodeType.GENERATIVE_AI,
            config={"prompt": "test"},
            order=1
        )

        workflow.add_node(node1)
        workflow.add_node(node2)
        workflow.add_node(node3)

        sorted_nodes = workflow.get_sorted_nodes()
        assert sorted_nodes[0].order == 0
        assert sorted_nodes[1].order == 1
        assert sorted_nodes[2].order == 2

    def test_validate_empty_name(self):
        """空の名前でワークフローを検証"""
        workflow = Workflow(
            id=str(uuid4()),
            name="",
            nodes=[]
        )
        with pytest.raises(ValueError, match="Workflow name is required"):
            workflow.validate()

    def test_validate_valid_workflow(self, workflow, extract_text_node):
        """正常なワークフローを検証"""
        workflow.add_node(extract_text_node)
        workflow.validate()  # エラーが発生しないことを確認


class TestWorkflowExecution:
    """WorkflowExecutionエンティティのテスト"""

    def test_start(self, workflow_execution):
        """実行を開始"""
        workflow_execution.start()
        assert workflow_execution.status == ExecutionStatus.RUNNING
        assert workflow_execution.started_at is not None

    def test_complete(self, workflow_execution):
        """実行を完了"""
        output_data = {"text": "completed"}
        workflow_execution.complete(output_data)

        assert workflow_execution.status == ExecutionStatus.COMPLETED
        assert workflow_execution.output_data == output_data
        assert workflow_execution.completed_at is not None

    def test_fail(self, workflow_execution):
        """実行を失敗"""
        error_message = "Test error"
        workflow_execution.fail(error_message)

        assert workflow_execution.status == ExecutionStatus.FAILED
        assert workflow_execution.error_message == error_message
        assert workflow_execution.completed_at is not None

    def test_is_finished_pending(self, workflow_execution):
        """ペンディング状態では終了していない"""
        assert workflow_execution.is_finished() is False

    def test_is_finished_running(self, workflow_execution):
        """実行中状態では終了していない"""
        workflow_execution.start()
        assert workflow_execution.is_finished() is False

    def test_is_finished_completed(self, workflow_execution):
        """完了状態では終了している"""
        workflow_execution.complete({"text": "done"})
        assert workflow_execution.is_finished() is True

    def test_is_finished_failed(self, workflow_execution):
        """失敗状態では終了している"""
        workflow_execution.fail("error")
        assert workflow_execution.is_finished() is True


class TestUploadedFile:
    """UploadedFileエンティティのテスト"""

    def test_validate_valid_file(self, uploaded_file):
        """正常なファイル情報を検証"""
        uploaded_file.validate()  # エラーが発生しないことを確認

    def test_validate_empty_filename(self, uploaded_file):
        """空のファイル名"""
        uploaded_file.filename = ""
        with pytest.raises(ValueError, match="filename is required"):
            uploaded_file.validate()

    def test_validate_empty_file_path(self, uploaded_file):
        """空のファイルパス"""
        uploaded_file.file_path = ""
        with pytest.raises(ValueError, match="file_path is required"):
            uploaded_file.validate()

    def test_validate_negative_file_size(self, uploaded_file):
        """負のファイルサイズ"""
        uploaded_file.file_size = -1
        with pytest.raises(ValueError, match="file_size must be positive"):
            uploaded_file.validate()

    def test_validate_non_pdf_content_type(self, uploaded_file):
        """PDFでないコンテンツタイプ"""
        uploaded_file.content_type = "image/png"
        with pytest.raises(ValueError, match="Only PDF files are allowed"):
            uploaded_file.validate()
