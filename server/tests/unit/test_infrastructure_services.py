"""
インフラストラクチャサービスの単体テスト

PDF抽出、テキスト整形、LLMサービスの実装をテストします。
"""
import pytest
from unittest.mock import Mock, patch, MagicMock

from infrastructure.services.pdf_extractor import PdfTextExtractor
from infrastructure.services.text_formatter import TextFormatterService
from infrastructure.services.llm_service import LLMService


class TestPdfTextExtractor:
    """PdfTextExtractorのテスト"""

    @patch('pdfplumber.open')
    def test_extract_with_pdfplumber_success(self, mock_pdfplumber_open, tmp_path):
        """pdfplumberでの抽出成功"""
        # 一時PDFファイルを作成
        pdf_file = tmp_path / "DesignDocSample.pdf"
        pdf_file.write_bytes(b"dummy pdf content")

        # pdfplumberのモックを設定
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "Extracted text"
        mock_pdf = MagicMock()
        mock_pdf.pages = [mock_page]
        mock_pdfplumber_open.return_value.__enter__.return_value = mock_pdf

        extractor = PdfTextExtractor()
        result = extractor.extract_from_pdf(str(pdf_file))

        assert result == "Extracted text"
        mock_pdfplumber_open.assert_called_once_with(str(pdf_file))

    @patch('infrastructure.services.pdf_extractor.PdfReader')
    @patch('pdfplumber.open')
    def test_extract_fallback_to_pypdf2(
        self,
        mock_pdfplumber_open,
        mock_pdf_reader,
        tmp_path
    ):
        """pdfplumber失敗時のPyPDF2へのフォールバック"""
        pdf_file = tmp_path / "DesignDocSample.pdf"
        pdf_file.write_bytes(b"dummy pdf content")

        # pdfplumberがエラーを発生させる
        mock_pdfplumber_open.side_effect = Exception("pdfplumber error")

        # PyPDF2のモックを設定
        mock_page = MagicMock()
        mock_page.extract_text.return_value = "PyPDF2 extracted text"
        mock_reader_instance = MagicMock()
        mock_reader_instance.pages = [mock_page]
        mock_pdf_reader.return_value = mock_reader_instance

        extractor = PdfTextExtractor()
        result = extractor.extract_from_pdf(str(pdf_file))

        assert result == "PyPDF2 extracted text"
        mock_pdf_reader.assert_called_once_with(str(pdf_file))

    def test_extract_file_not_found(self):
        """ファイルが存在しない場合"""
        extractor = PdfTextExtractor()

        with pytest.raises(ValueError, match="File not found"):
            extractor.extract_from_pdf("/non/existent/file.pdf")

    @patch('infrastructure.services.pdf_extractor.PdfReader')
    @patch('pdfplumber.open')
    def test_extract_both_methods_fail(
        self,
        mock_pdfplumber_open,
        mock_pdf_reader,
        tmp_path
    ):
        """pdfplumberとPyPDF2の両方が失敗"""
        pdf_file = tmp_path / "DesignDocSample.pdf"
        pdf_file.write_bytes(b"dummy pdf content")

        # 両方がエラーを発生させる
        mock_pdfplumber_open.side_effect = Exception("pdfplumber error")
        mock_pdf_reader.side_effect = Exception("PyPDF2 error")

        extractor = PdfTextExtractor()

        with pytest.raises(RuntimeError, match="Failed to extract text from PDF"):
            extractor.extract_from_pdf(str(pdf_file))


class TestTextFormatterService:
    """TextFormatterServiceのテスト"""

    def test_format_to_uppercase(self):
        """大文字変換"""
        formatter = TextFormatterService()
        result = formatter.format("hello world", [{"type": "to_uppercase"}])
        assert result == "HELLO WORLD"

    def test_format_to_lowercase(self):
        """小文字変換"""
        formatter = TextFormatterService()
        result = formatter.format("HELLO WORLD", [{"type": "to_lowercase"}])
        assert result == "hello world"

    def test_format_trim_whitespace(self):
        """前後空白削除"""
        formatter = TextFormatterService()
        result = formatter.format("  hello world  ", [{"type": "trim_whitespace"}])
        assert result == "hello world"

    def test_format_half_to_full_width(self):
        """半角→全角変換"""
        formatter = TextFormatterService()
        result = formatter.format("ABC123", [{"type": "half_to_full_width"}])
        assert result == "ＡＢＣ１２３"

    def test_format_multiple_rules(self):
        """複数のルールを適用"""
        formatter = TextFormatterService()
        result = formatter.format(
            "  hello world  ",
            [
                {"type": "trim_whitespace"},
                {"type": "to_uppercase"}
            ]
        )
        assert result == "HELLO WORLD"

    def test_format_unknown_rule_type(self):
        """未知のルールタイプ"""
        formatter = TextFormatterService()

        with pytest.raises(ValueError, match="Unknown rule type"):
            formatter.format("test", [{"type": "unknown_rule"}])

    def test_format_rule_without_type(self):
        """typeが欠けているルール"""
        formatter = TextFormatterService()

        with pytest.raises(ValueError, match="Rule type is required"):
            formatter.format("test", [{}])

    def test_format_invalid_rule_format(self):
        """不正なルール形式"""
        formatter = TextFormatterService()

        with pytest.raises(ValueError, match="Rule must be a dictionary"):
            formatter.format("test", ["invalid_rule"])


class TestLLMService:
    """LLMServiceのテスト"""

    @patch('infrastructure.services.llm_service.LLMStrategyFactory')
    def test_generate_success(self, mock_factory):
        """LLM生成の成功"""
        # モックストラテジーを設定
        mock_strategy = Mock()
        mock_strategy.generate.return_value = "Generated text"
        mock_factory.create.return_value = mock_strategy

        service = LLMService()
        result = service.generate("Test prompt", {"provider": "gemini"})

        assert result == "Generated text"
        mock_factory.create.assert_called_once_with("gemini")
        mock_strategy.generate.assert_called_once_with(
            "Test prompt",
            {"provider": "gemini"}
        )

    @patch('infrastructure.services.llm_service.LLMStrategyFactory')
    @patch.dict('os.environ', {"DEFAULT_LLM_PROVIDER": "openai"})
    def test_generate_default_provider(self, mock_factory):
        """デフォルトプロバイダーの使用"""
        mock_strategy = Mock()
        mock_strategy.generate.return_value = "Generated text"
        mock_factory.create.return_value = mock_strategy

        service = LLMService()
        result = service.generate("Test prompt", {})

        mock_factory.create.assert_called_once_with("openai")

    @patch('infrastructure.services.llm_service.LLMStrategyFactory')
    def test_generate_invalid_provider(self, mock_factory):
        """不正なプロバイダー"""
        mock_factory.create.side_effect = ValueError("Unsupported provider")

        service = LLMService()

        with pytest.raises(ValueError, match="Invalid LLM provider"):
            service.generate("Test prompt", {"provider": "invalid"})

    @patch('infrastructure.services.llm_service.LLMStrategyFactory')
    def test_generate_api_failure(self, mock_factory):
        """API呼び出しの失敗"""
        mock_strategy = Mock()
        mock_strategy.generate.side_effect = Exception("API error")
        mock_factory.create.return_value = mock_strategy

        service = LLMService()

        with pytest.raises(RuntimeError, match="Failed to generate text"):
            service.generate("Test prompt", {"provider": "gemini"})
