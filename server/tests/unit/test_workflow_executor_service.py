"""
ワークフロー実行サービスの単体テスト

ワークフロー全体の実行ロジックをテストします。
"""
import pytest
from uuid import uuid4

from domain.entities import Workflow, Node, WorkflowExecution, NodeType, ExecutionStatus


class TestWorkflowExecutorService:
    """WorkflowExecutorServiceのテスト"""

    def test_execute_success_single_node(
        self,
        workflow_executor_service,
        workflow,
        extract_text_node,
        workflow_execution
    ):
        """単一ノードのワークフロー実行"""
        workflow.add_node(extract_text_node)

        result = workflow_executor_service.execute(workflow, workflow_execution)

        # 実行が成功したことを確認
        assert result.status == ExecutionStatus.COMPLETED
        assert result.output_data == {"text": "Extracted text from PDF"}
        assert result.error_message is None
        assert result.started_at is not None
        assert result.completed_at is not None

    def test_execute_success_multiple_nodes(
        self,
        workflow_executor_service,
        workflow,
        extract_text_node,
        generative_ai_node,
        formatter_node,
        workflow_execution
    ):
        """複数ノードのワークフロー実行"""
        workflow.add_node(extract_text_node)
        workflow.add_node(generative_ai_node)
        workflow.add_node(formatter_node)

        result = workflow_executor_service.execute(workflow, workflow_execution)

        # 実行が成功したことを確認
        assert result.status == ExecutionStatus.COMPLETED
        assert result.output_data == {"text": "FORMATTED TEXT"}
        assert result.error_message is None

    def test_execute_failure_invalid_workflow(
        self,
        workflow_executor_service,
        workflow_execution
    ):
        """不正なワークフロー"""
        invalid_workflow = Workflow(
            id=str(uuid4()),
            name="",  # 空の名前
            nodes=[]
        )

        result = workflow_executor_service.execute(
            invalid_workflow,
            workflow_execution
        )

        # 実行が失敗したことを確認
        assert result.status == ExecutionStatus.FAILED
        assert "Workflow name is required" in result.error_message
        assert result.completed_at is not None

    def test_execute_failure_node_execution_error(
        self,
        workflow_executor_service,
        workflow,
        workflow_execution,
        node_executor_service
    ):
        """ノード実行エラー"""
        # 不正な設定のノードを追加
        invalid_node = Node(
            id=str(uuid4()),
            workflow_id=workflow.id,
            node_type=NodeType.EXTRACT_TEXT,
            config={},  # file_pathが欠けている
            order=0
        )
        workflow.nodes.append(invalid_node)

        result = workflow_executor_service.execute(workflow, workflow_execution)

        # 実行が失敗したことを確認
        assert result.status == ExecutionStatus.FAILED
        assert result.error_message is not None
        assert result.completed_at is not None

    def test_execute_nodes_in_order(
        self,
        workflow_executor_service,
        workflow,
        workflow_execution
    ):
        """ノードが順番に実行されることを確認"""
        # 順序を逆にして追加
        node1 = Node(
            id=str(uuid4()),
            workflow_id=workflow.id,
            node_type=NodeType.FORMATTER,
            config={"rules": [{"type": "to_uppercase"}]},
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

        workflow.nodes.extend([node1, node2, node3])

        result = workflow_executor_service.execute(workflow, workflow_execution)

        # orderの順番で実行されたことを確認（最終的な出力がFORMATTED TEXTになる）
        assert result.status == ExecutionStatus.COMPLETED
        assert result.output_data == {"text": "FORMATTED TEXT"}

    def test_execute_empty_workflow(
        self,
        workflow_executor_service,
        workflow,
        workflow_execution
    ):
        """空のワークフロー"""
        result = workflow_executor_service.execute(workflow, workflow_execution)

        # 成功するが、初期データのまま
        assert result.status == ExecutionStatus.COMPLETED
        assert result.output_data == {"text": ""}

    def test_execute_without_auto_start(
        self,
        workflow_executor_service,
        workflow,
        workflow_execution
    ):
        """外部で開始済みの場合はstart_execution=Falseで開始時刻を維持"""
        workflow_execution.start()
        original_started_at = workflow_execution.started_at

        workflow.nodes.append(
            Node(
                id=str(uuid4()),
                workflow_id=workflow.id,
                node_type=NodeType.FORMATTER,
                config={"rules": [{"type": "to_uppercase"}]},
                order=0,
            )
        )

        result = workflow_executor_service.execute(
            workflow,
            workflow_execution,
            start_execution=False,
        )

        assert result.status == ExecutionStatus.COMPLETED
        assert result.started_at == original_started_at
