"""
LLM Strategy Patternの単体テスト
Geminiプロバイダーの挙動を検証
"""
import os
from unittest.mock import MagicMock, patch

import pytest

from llm_strategies import LLMStrategy, LLMStrategyFactory, GeminiStrategy
from google.genai import errors as genai_errors


def _make_api_error(status: int, message: str) -> genai_errors.APIError:
    error = genai_errors.APIError.__new__(genai_errors.APIError)  # type: ignore[arg-type]
    error.code = status
    error.status = str(status)
    error.message = message
    error.details = {"message": message, "status": str(status)}
    error.response = None
    error.args = (message,)
    return error


class TestLLMStrategyFactory:
    """LLMStrategyFactoryのテスト"""

    def test_create_gemini_strategy(self):
        strategy = LLMStrategyFactory.create("gemini")
        assert isinstance(strategy, GeminiStrategy)

    def test_create_unsupported_provider(self):
        with pytest.raises(ValueError, match="Unsupported provider"):
            LLMStrategyFactory.create("unsupported")

    def test_get_supported_providers(self):
        providers = LLMStrategyFactory.get_supported_providers()
        assert "gemini" in providers


class TestGeminiStrategy:
    """GeminiStrategyの振る舞い検証"""

    @patch("google.genai.Client")
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True)
    def test_generate_success_text(self, mock_client_class):
        mock_response = MagicMock()
        mock_response.text = "Generated text from Gemini"

        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client

        strategy = GeminiStrategy()
        result = strategy.generate("Test prompt", {
            "temperature": 0.8,
            "max_tokens": 500,
            "model": "gemini-2.0-flash"
        })

        assert result == "Generated text from Gemini"

        kwargs = mock_client.models.generate_content.call_args.kwargs
        assert kwargs["model"] == "models/gemini-2.0-flash"
        assert kwargs["contents"] == "Test prompt"
        config = kwargs["config"]
        assert getattr(config, "temperature") == 0.8
        assert getattr(config, "max_output_tokens") == 500

    @patch("google.genai.Client")
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True)
    def test_generate_success_candidates(self, mock_client_class):
        candidate_part = MagicMock(text="Candidate output")
        candidate_content = MagicMock(parts=[candidate_part])
        candidate = MagicMock(content=candidate_content, finish_reason="STOP")

        mock_response = MagicMock(text=None, candidates=[candidate], prompt_feedback=None)

        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client

        strategy = GeminiStrategy()
        result = strategy.generate("Prompt", {"temperature": 0.3, "max_tokens": 256, "model": "gemini-2.5-flash"})

        assert result == "Candidate output"

    @patch("google.genai.Client")
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True)
    def test_rate_limit_error(self, mock_client_class):
        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = _make_api_error(429, "quota exceeded")
        mock_client_class.return_value = mock_client

        strategy = GeminiStrategy()

        with pytest.raises(RuntimeError, match="rate limit exceeded"):
            strategy.generate("Prompt", {})

    @patch.dict(os.environ, {}, clear=True)
    def test_generate_missing_api_key(self):
        strategy = GeminiStrategy()
        with pytest.raises(RuntimeError, match="API key not found"):
            strategy.generate("Test prompt", {})

    @patch.dict(os.environ, {"DEFAULT_GEMINI_MODEL": "gemini-2.5-pro"}, clear=True)
    def test_get_default_model_from_env(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "dummy"}, clear=False):
            strategy = GeminiStrategy()
            assert strategy.get_default_model() == "gemini-2.5-pro"


class TestStrategyIntegration:
    """ストラテジーインターフェースの整合性"""

    def test_gemini_strategy_implements_interface(self):
        strategy = LLMStrategyFactory.create("gemini")
        assert isinstance(strategy, LLMStrategy)
        assert hasattr(strategy, "generate")
        assert hasattr(strategy, "get_default_model")
        assert hasattr(strategy, "_call_api")
        assert hasattr(strategy, "_get_api_key_env_var")
