"""
ユースケースの単体テスト

アプリケーション層のビジネスロジックをテストします。
"""
import pytest
from unittest.mock import Mock
from uuid import uuid4

from domain.entities import Workflow, Node, WorkflowExecution, UploadedFile, NodeType, ExecutionStatus
from application.use_cases.workflow_use_cases import (
    CreateWorkflowUseCase,
    GetWorkflowUseCase,
    AddNodeUseCase
)
from application.use_cases.execution_use_cases import (
    StartWorkflowExecutionUseCase,
    AssignCeleryTaskIdUseCase,
    ProcessWorkflowExecutionUseCase,
    GetExecutionStatusUseCase,
)
from application.use_cases.file_use_cases import UploadFileUseCase, GetFileUseCase


class TestCreateWorkflowUseCase:
    """CreateWorkflowUseCaseのテスト"""

    def test_execute_success(self, mock_workflow_repository):
        """ワークフロー作成の成功"""
        # モックの戻り値を設定
        created_workflow = Workflow(
            id=str(uuid4()),
            name="Test Workflow",
            nodes=[]
        )
        mock_workflow_repository.create.return_value = created_workflow

        # ユースケースを実行
        use_case = CreateWorkflowUseCase(mock_workflow_repository)
        result = use_case.execute("Test Workflow")

        # リポジトリが呼ばれたことを確認
        mock_workflow_repository.create.assert_called_once()
        assert result.name == "Test Workflow"

    def test_execute_empty_name(self, mock_workflow_repository):
        """空の名前でワークフローを作成"""
        use_case = CreateWorkflowUseCase(mock_workflow_repository)

        with pytest.raises(ValueError, match="Workflow name is required"):
            use_case.execute("")


class TestGetWorkflowUseCase:
    """GetWorkflowUseCaseのテスト"""

    def test_execute_success(self, mock_workflow_repository, workflow):
        """ワークフロー取得の成功"""
        mock_workflow_repository.get_by_id.return_value = workflow

        use_case = GetWorkflowUseCase(mock_workflow_repository)
        result = use_case.execute(workflow.id)

        mock_workflow_repository.get_by_id.assert_called_once_with(workflow.id)
        assert result == workflow

    def test_execute_not_found(self, mock_workflow_repository):
        """ワークフローが存在しない"""
        mock_workflow_repository.get_by_id.return_value = None

        use_case = GetWorkflowUseCase(mock_workflow_repository)
        result = use_case.execute("non-existent-id")

        assert result is None


class TestAddNodeUseCase:
    """AddNodeUseCaseのテスト"""

    def test_execute_success(self, mock_workflow_repository, workflow):
        """ノード追加の成功"""
        mock_workflow_repository.get_by_id.return_value = workflow

        added_node = Node(
            id=str(uuid4()),
            workflow_id=workflow.id,
            node_type=NodeType.EXTRACT_TEXT,
            config={"file_path": "/DesignDocSample.pdf"},
            order=0
        )
        mock_workflow_repository.add_node.return_value = added_node

        use_case = AddNodeUseCase(mock_workflow_repository)
        result = use_case.execute(
            workflow.id,
            NodeType.EXTRACT_TEXT,
            {"file_path": "/DesignDocSample.pdf"}
        )

        mock_workflow_repository.get_by_id.assert_called_once_with(workflow.id)
        mock_workflow_repository.add_node.assert_called_once()
        assert result.node_type == NodeType.EXTRACT_TEXT

    def test_execute_workflow_not_found(self, mock_workflow_repository):
        """ワークフローが存在しない"""
        mock_workflow_repository.get_by_id.return_value = None

        use_case = AddNodeUseCase(mock_workflow_repository)

        with pytest.raises(ValueError, match="Workflow not found"):
            use_case.execute(
                "non-existent-id",
                NodeType.EXTRACT_TEXT,
                {"file_path": "/DesignDocSample.pdf"}
            )

    def test_execute_invalid_config(self, mock_workflow_repository, workflow):
        """不正な設定のノード"""
        mock_workflow_repository.get_by_id.return_value = workflow

        use_case = AddNodeUseCase(mock_workflow_repository)

        with pytest.raises(ValueError):
            use_case.execute(
                workflow.id,
                NodeType.EXTRACT_TEXT,
                {}  # file_pathが欠けている
            )


class TestStartWorkflowExecutionUseCase:
    """StartWorkflowExecutionUseCaseのテスト"""

    def test_execute_success(
        self,
        mock_workflow_repository,
        mock_execution_repository,
        workflow,
    ):
        """実行レコードの作成成功"""
        mock_workflow_repository.get_by_id.return_value = workflow

        created_execution = WorkflowExecution(
            id=str(uuid4()),
            workflow_id=workflow.id,
            status=ExecutionStatus.PENDING,
        )
        mock_execution_repository.create.return_value = created_execution

        use_case = StartWorkflowExecutionUseCase(
            workflow_repository=mock_workflow_repository,
            execution_repository=mock_execution_repository,
        )

        result = use_case.execute(workflow.id)

        mock_workflow_repository.get_by_id.assert_called_once_with(workflow.id)
        mock_execution_repository.create.assert_called_once()
        assert result == created_execution

    def test_execute_workflow_not_found(
        self,
        mock_workflow_repository,
        mock_execution_repository,
    ):
        """ワークフローが存在しない"""
        mock_workflow_repository.get_by_id.return_value = None

        use_case = StartWorkflowExecutionUseCase(
            workflow_repository=mock_workflow_repository,
            execution_repository=mock_execution_repository,
        )

        with pytest.raises(ValueError, match="Workflow not found"):
            use_case.execute("non-existent-id")


class TestProcessWorkflowExecutionUseCase:
    """ProcessWorkflowExecutionUseCaseのテスト"""

    def test_execute_success(
        self,
        mock_workflow_repository,
        mock_execution_repository,
        workflow_executor_service,
        workflow,
    ):
        """ワークフロー実行の成功"""
        execution = WorkflowExecution(
            id=str(uuid4()),
            workflow_id=workflow.id,
            status=ExecutionStatus.PENDING,
        )

        # 実行対象のワークフローとノードを設定
        workflow.nodes.append(
            Node(
                id=str(uuid4()),
                workflow_id=workflow.id,
                node_type=NodeType.FORMATTER,
                config={"rules": [{"type": "to_uppercase"}]},
                order=0,
            )
        )

        mock_execution_repository.get_by_id.return_value = execution
        mock_workflow_repository.get_by_id.return_value = workflow

        def update_side_effect(exec_obj):
            return exec_obj

        mock_execution_repository.update.side_effect = update_side_effect

        use_case = ProcessWorkflowExecutionUseCase(
            workflow_repository=mock_workflow_repository,
            execution_repository=mock_execution_repository,
            workflow_executor=workflow_executor_service,
        )

        result = use_case.execute(execution.id)

        assert result.status == ExecutionStatus.COMPLETED
        assert result.started_at is not None
        assert result.completed_at is not None
        # updateが少なくとも2回呼ばれる (run開始時と完了時)
        assert mock_execution_repository.update.call_count >= 2

    def test_execute_workflow_not_found(
        self,
        mock_workflow_repository,
        mock_execution_repository,
        workflow_executor_service,
    ):
        """ワークフローが存在しない場合は失敗状態で更新"""
        execution = WorkflowExecution(
            id=str(uuid4()),
            workflow_id="missing-workflow",
            status=ExecutionStatus.PENDING,
        )

        mock_execution_repository.get_by_id.return_value = execution
        mock_workflow_repository.get_by_id.return_value = None
        mock_execution_repository.update.return_value = execution

        use_case = ProcessWorkflowExecutionUseCase(
            workflow_repository=mock_workflow_repository,
            execution_repository=mock_execution_repository,
            workflow_executor=workflow_executor_service,
        )

        result = use_case.execute(execution.id)

        assert result.status == ExecutionStatus.FAILED
        assert result.error_message is not None
        assert "Workflow not found" in result.error_message
        mock_execution_repository.update.assert_called_once()

    def test_execute_node_failure(
        self,
        mock_workflow_repository,
        mock_execution_repository,
        workflow_executor_service,
        workflow,
    ):
        """ノード実行エラーでも失敗で更新される"""
        execution = WorkflowExecution(
            id=str(uuid4()),
            workflow_id=workflow.id,
            status=ExecutionStatus.PENDING,
        )

        # 不正なノードを追加して実行時にエラーを発生させる
        workflow.nodes.append(
            Node(
                id=str(uuid4()),
                workflow_id=workflow.id,
                node_type=NodeType.EXTRACT_TEXT,
                config={},  # file_pathが欠けているためエラー
                order=0,
            )
        )

        mock_execution_repository.get_by_id.return_value = execution
        mock_workflow_repository.get_by_id.return_value = workflow

        def update_side_effect(exec_obj):
            return exec_obj

        mock_execution_repository.update.side_effect = update_side_effect

        use_case = ProcessWorkflowExecutionUseCase(
            workflow_repository=mock_workflow_repository,
            execution_repository=mock_execution_repository,
            workflow_executor=workflow_executor_service,
        )

        result = use_case.execute(execution.id)

        assert result.status == ExecutionStatus.FAILED
        assert result.error_message is not None
        assert mock_execution_repository.update.call_count >= 2


class TestAssignCeleryTaskIdUseCase:
    """AssignCeleryTaskIdUseCaseのテスト"""

    def test_execute_success(
        self,
        mock_execution_repository,
        workflow_execution,
    ):
        """タスクIDの紐付け"""
        mock_execution_repository.get_by_id.return_value = workflow_execution
        mock_execution_repository.update.side_effect = lambda exec_obj: exec_obj

        use_case = AssignCeleryTaskIdUseCase(mock_execution_repository)
        result = use_case.execute(workflow_execution.id, "celery-task-123")

        assert result.celery_task_id == "celery-task-123"
        mock_execution_repository.update.assert_called_once()

    def test_execute_execution_not_found(self, mock_execution_repository):
        """実行レコードが存在しない"""
        mock_execution_repository.get_by_id.return_value = None
        use_case = AssignCeleryTaskIdUseCase(mock_execution_repository)

        with pytest.raises(ValueError, match="Execution not found"):
            use_case.execute("missing", "task-id")


class TestGetExecutionStatusUseCase:
    """GetExecutionStatusUseCaseのテスト"""

    def test_execute_success(self, mock_execution_repository, workflow_execution):
        """実行状態取得の成功"""
        mock_execution_repository.get_by_id.return_value = workflow_execution

        use_case = GetExecutionStatusUseCase(mock_execution_repository)
        result = use_case.execute(workflow_execution.id)

        mock_execution_repository.get_by_id.assert_called_once_with(
            workflow_execution.id
        )
        assert result == workflow_execution

    def test_execute_not_found(self, mock_execution_repository):
        """実行が存在しない"""
        mock_execution_repository.get_by_id.return_value = None

        use_case = GetExecutionStatusUseCase(mock_execution_repository)
        result = use_case.execute("non-existent-id")

        assert result is None


class TestUploadFileUseCase:
    """UploadFileUseCaseのテスト"""

    def test_execute_success(
        self,
        mock_file_repository,
        mock_workflow_repository,
        workflow,
        tmp_path
    ):
        """ファイルアップロードの成功"""
        # 一時ディレクトリを使用
        upload_dir = str(tmp_path)

        mock_workflow_repository.get_by_id.return_value = workflow

        uploaded_file = UploadedFile(
            id=str(uuid4()),
            workflow_id=workflow.id,
            filename="DesignDocSample.pdf",
            file_path=f"{upload_dir}/DesignDocSample.pdf",
            content_type="application/pdf",
            file_size=100
        )
        mock_file_repository.create.return_value = uploaded_file

        use_case = UploadFileUseCase(
            mock_file_repository,
            mock_workflow_repository,
            upload_dir
        )
        result = use_case.execute(
            workflow.id,
            "DesignDocSample.pdf",
            "application/pdf",
            b"test content"
        )

        mock_workflow_repository.get_by_id.assert_called_once_with(workflow.id)
        mock_file_repository.create.assert_called_once()
        assert result.filename == "DesignDocSample.pdf"

    def test_execute_workflow_not_found(
        self,
        mock_file_repository,
        mock_workflow_repository,
        tmp_path
    ):
        """ワークフローが存在しない"""
        upload_dir = str(tmp_path)
        mock_workflow_repository.get_by_id.return_value = None

        use_case = UploadFileUseCase(
            mock_file_repository,
            mock_workflow_repository,
            upload_dir
        )

        with pytest.raises(ValueError, match="Workflow not found"):
            use_case.execute(
                "non-existent-id",
                "DesignDocSample.pdf",
                "application/pdf",
                b"test content"
            )


class TestGetFileUseCase:
    """GetFileUseCaseのテスト"""

    def test_execute_success(self, mock_file_repository, uploaded_file):
        """ファイル取得の成功"""
        mock_file_repository.get_by_id.return_value = uploaded_file

        use_case = GetFileUseCase(mock_file_repository)
        result = use_case.execute(uploaded_file.id)

        mock_file_repository.get_by_id.assert_called_once_with(uploaded_file.id)
        assert result == uploaded_file

    def test_execute_not_found(self, mock_file_repository):
        """ファイルが存在しない"""
        mock_file_repository.get_by_id.return_value = None

        use_case = GetFileUseCase(mock_file_repository)
        result = use_case.execute("non-existent-id")

        assert result is None
