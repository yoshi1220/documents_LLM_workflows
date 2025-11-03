"""
ノード実行サービスの単体テスト

各ノードタイプの実行ロジックをテストします。
外部サービスはモックを使用します。
"""
import pytest
from unittest.mock import Mock
from uuid import uuid4

from domain.entities import Node, NodeType
from domain.services.node_executor_service import NodeExecutorService


class TestNodeExecutorService:
    """NodeExecutorServiceのテスト"""

    def test_execute_extract_text_success(
        self,
        node_executor_service,
        mock_text_extractor,
        extract_text_node
    ):
        """テキスト抽出ノードの正常実行"""
        input_data = {}
        result = node_executor_service.execute(extract_text_node, input_data)

        # モックが正しく呼ばれたことを確認
        mock_text_extractor.extract_from_pdf.assert_called_once_with(
            "/test/file.pdf"
        )

        # 結果を確認
        assert result == {"text": "Extracted text from PDF"}

    def test_execute_generative_ai_success(
        self,
        node_executor_service,
        mock_llm_service,
        generative_ai_node
    ):
        """生成AIノードの正常実行"""
        input_data = {"text": "Input text"}
        result = node_executor_service.execute(generative_ai_node, input_data)

        # モックが正しく呼ばれたことを確認
        mock_llm_service.generate.assert_called_once()
        call_args = mock_llm_service.generate.call_args

        # プロンプトが正しく結合されているか確認
        assert "Summarize the following text" in call_args[0][0]
        assert "Input text" in call_args[0][0]

        # 結果を確認
        assert result == {"text": "Generated text from LLM"}

    def test_execute_formatter_success(
        self,
        node_executor_service,
        mock_text_formatter,
        formatter_node
    ):
        """フォーマッターノードの正常実行"""
        input_data = {"text": "  hello world  "}
        result = node_executor_service.execute(formatter_node, input_data)

        # モックが正しく呼ばれたことを確認
        mock_text_formatter.format.assert_called_once_with(
            "  hello world  ",
            [{"type": "to_uppercase"}, {"type": "trim_whitespace"}]
        )

        # 結果を確認
        assert result == {"text": "FORMATTED TEXT"}

    def test_execute_unknown_node_type(self, node_executor_service):
        """未知のノードタイプ"""
        # 不正なノードタイプを持つノードを作成
        invalid_node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type="unknown",  # type: ignore
            config={},
            order=0
        )

        with pytest.raises(ValueError, match="Unknown node type"):
            node_executor_service.execute(invalid_node, {})

    def test_execute_invalid_config(
        self,
        node_executor_service,
        mock_text_extractor
    ):
        """不正な設定のノード"""
        invalid_node = Node(
            id=str(uuid4()),
            workflow_id=str(uuid4()),
            node_type=NodeType.EXTRACT_TEXT,
            config={},  # file_pathが欠けている
            order=0
        )

        with pytest.raises(ValueError):
            node_executor_service.execute(invalid_node, {})

    def test_execute_text_extraction_failure(
        self,
        node_executor_service,
        mock_text_extractor,
        extract_text_node
    ):
        """テキスト抽出の失敗"""
        # モックがエラーを発生させるように設定
        mock_text_extractor.extract_from_pdf.side_effect = RuntimeError(
            "Failed to extract text"
        )

        with pytest.raises(RuntimeError, match="Failed to extract text"):
            node_executor_service.execute(extract_text_node, {})

    def test_execute_llm_generation_failure(
        self,
        node_executor_service,
        mock_llm_service,
        generative_ai_node
    ):
        """LLM生成の失敗"""
        # モックがエラーを発生させるように設定
        mock_llm_service.generate.side_effect = RuntimeError(
            "Failed to generate text"
        )

        with pytest.raises(RuntimeError, match="Failed to generate text"):
            node_executor_service.execute(generative_ai_node, {"text": "test"})

    def test_execute_formatting_failure(
        self,
        node_executor_service,
        mock_text_formatter,
        formatter_node
    ):
        """テキスト整形の失敗"""
        # モックがエラーを発生させるように設定
        mock_text_formatter.format.side_effect = ValueError(
            "Unknown rule type"
        )

        with pytest.raises(ValueError, match="Unknown rule type"):
            node_executor_service.execute(formatter_node, {"text": "test"})
