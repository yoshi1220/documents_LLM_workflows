"""
LLMプロバイダーのStrategy Pattern実装
各プロバイダーを独立したクラスとして実装し、拡張性と保守性を向上
"""
from abc import ABC, abstractmethod
from typing import Dict, Any
import os


class LLMStrategy(ABC):
    """
    LLMプロバイダーの抽象基底クラス
    Template Methodパターンにより共通処理を基底クラスで実装
    """

    def generate(self, prompt: str, config: Dict[str, Any]) -> str:
        """
        テキストを生成（Template Method）

        共通の処理フローを定義し、プロバイダー固有の処理は
        サブクラスの_call_api()に委譲する

        Args:
            prompt: 入力プロンプト
            config: 生成設定（model, temperature, max_tokensなど）

        Returns:
            生成されたテキスト
        """
        # 1. パラメータ取得（共通処理）
        params = self._prepare_parameters(config)

        # 2. LLM API呼び出し（プロバイダー固有）
        response_text = self._call_api(prompt, params)

        # 3. 後処理（共通処理）
        return self._post_process(response_text)

    def _prepare_parameters(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        API呼び出しパラメータを準備（共通処理）

        Args:
            config: ユーザー設定

        Returns:
            準備されたパラメータ
        """
        return {
            "api_key": self._get_api_key(self._get_api_key_env_var()),
            "model": config.get("model", self.get_default_model()),
            "temperature": config.get("temperature", 0.7),
            "max_tokens": config.get("max_tokens", 1000),
        }

    def _get_api_key(self, env_var: str) -> str:
        """
        環境変数からAPIキーを取得（共通処理）

        Args:
            env_var: 環境変数名

        Returns:
            APIキー

        Raises:
            RuntimeError: APIキーが設定されていない場合
        """
        api_key = os.getenv(env_var)
        if not api_key:
            raise RuntimeError(
                f"API key not found. Please set {env_var} environment variable."
            )
        return api_key

    def _post_process(self, response_text: str) -> str:
        """
        レスポンスの後処理（共通処理）

        デフォルトでは何もしないが、サブクラスでオーバーライド可能
        例: トリミング、フォーマット、ログ記録など

        Args:
            response_text: LLMからのレスポンステキスト

        Returns:
            処理後のテキスト
        """
        return response_text

    @abstractmethod
    def get_default_model(self) -> str:
        """
        デフォルトモデル名を返す（プロバイダー固有）

        Returns:
            デフォルトモデル名
        """
        pass

    @abstractmethod
    def _get_api_key_env_var(self) -> str:
        """
        APIキーの環境変数名を返す（プロバイダー固有）

        Returns:
            環境変数名
        """
        pass

    @abstractmethod
    def _call_api(self, prompt: str, params: Dict[str, Any]) -> str:
        """
        LLM APIを呼び出す（プロバイダー固有の実装）

        Args:
            prompt: 入力プロンプト
            params: API呼び出しパラメータ（api_key, model, temperature, max_tokens）

        Returns:
            生成されたテキスト
        """
        pass


class GeminiStrategy(LLMStrategy):
    """Google Gemini API実装 (google-genai SDK使用)"""

    def get_default_model(self) -> str:
        return os.getenv("DEFAULT_GEMINI_MODEL", "gemini-2.0-flash")

    def _get_api_key_env_var(self) -> str:
        return "GEMINI_API_KEY"

    def _call_api(self, prompt: str, params: Dict[str, Any]) -> str:
        """Gemini APIを呼び出す (google-genai SDK)"""
        try:
            from google import genai
            from google.genai import types
        except ImportError as e:
            raise RuntimeError(
                "google-genai is required to use the Gemini provider. "
                "Please run 'pip install google-genai'"
            ) from e

        print(f"[Gemini API] Calling model: {params['model']}")
        print(f"[Gemini API] Prompt length: {len(prompt)} characters")

        try:
            # Clientを作成（APIキーは引数で渡す）
            client = genai.Client(api_key=params["api_key"])

            # GenerateContentConfigを作成（dictとして渡すことで型チェック問題を回避）
            config = types.GenerateContentConfig(
                temperature=params["temperature"],  # type: ignore
                max_output_tokens=params["max_tokens"],  # type: ignore
            )

            # コンテンツ生成
            response = client.models.generate_content(
                model=params["model"],
                contents=prompt,
                config=config,
            )

            print(f"[Gemini API] Response received")

            # レスポンステキストを取得
            if hasattr(response, 'text') and response.text:
                print(f"[Gemini API] Success: {len(response.text)} characters")
                return response.text

            # candidatesから取得を試みる
            if hasattr(response, 'candidates') and response.candidates:
                text_parts = []
                for candidate in response.candidates:
                    if hasattr(candidate, 'content') and candidate.content:
                        if hasattr(candidate.content, 'parts') and candidate.content.parts:
                            for part in candidate.content.parts:
                                if hasattr(part, 'text') and part.text:
                                    text_parts.append(part.text)

                if text_parts:
                    result = "\n".join(text_parts)
                    print(f"[Gemini API] Success from candidates: {len(result)} characters")
                    return result

            # エラー詳細を収集
            error_msg = "Gemini API returned an empty response."
            if hasattr(response, 'prompt_feedback'):
                error_msg += f"\nPrompt feedback: {response.prompt_feedback}"
            if hasattr(response, 'candidates') and response.candidates:
                for i, candidate in enumerate(response.candidates):
                    if hasattr(candidate, 'finish_reason'):
                        error_msg += f"\nCandidate {i} finish_reason: {candidate.finish_reason}"

            print(f"[Gemini API] ERROR: {error_msg}")
            raise RuntimeError(error_msg)

        except RuntimeError:
            # 既に適切にフォーマットされたエラーをそのまま再スロー
            raise

        except Exception as e:
            error_msg = str(e)
            error_type = type(e).__name__
            print(f"[Gemini API] ERROR: {error_type}: {error_msg}")

            # エラータイプ別の詳細なエラーハンドリング
            if "404" in error_msg or "not found" in error_msg.lower():
                raise RuntimeError(
                    f"Gemini model '{params['model']}' was not found. "
                    f"Available models: gemini-2.0-flash, gemini-2.5-flash, gemini-2.5-pro, gemini-2.5-flash-lite. "
                    f"Note: Gemini 1.5 models were retired in April 2025. "
                    f"See https://ai.google.dev/gemini-api/docs/models for latest models."
                )
            elif "401" in error_msg or "unauthorized" in error_msg.lower() or ("invalid" in error_msg.lower() and "api" in error_msg.lower()):
                raise RuntimeError(
                    f"Authentication failed. Please verify:\n"
                    f"1. GEMINI_API_KEY is set in .env file\n"
                    f"2. API key is valid (get one at https://aistudio.google.com/app/apikey)\n"
                    f"Error: {error_msg}"
                )
            elif "429" in error_msg or "quota" in error_msg.lower() or ("resource" in error_msg.lower() and "exhaust" in error_msg.lower()):
                raise RuntimeError(
                    f"Rate limit or quota exceeded.\n"
                    f"Gemini 2.0 Flash: 15 RPM, 1500 RPD\n"
                    f"Gemini 2.5 Flash: 15 RPM, 1500 RPD\n"
                    f"Gemini 2.5 Pro: 5 RPM, 100 RPD\n"
                    f"Please wait and retry. Error: {error_msg}"
                )
            else:
                # その他のエラーは詳細情報とともに返す
                raise RuntimeError(
                    f"Gemini API error ({error_type}): {error_msg}\n"
                    f"Model: {params['model']}\n"
                    f"If this persists, check https://ai.google.dev/gemini-api/docs for API status."
                )


class OpenAIStrategy(LLMStrategy):
    """OpenAI API実装"""

    def get_default_model(self) -> str:
        return os.getenv("DEFAULT_OPENAI_MODEL", "gpt-5")

    def _get_api_key_env_var(self) -> str:
        return "OPENAI_API_KEY"

    def _call_api(self, prompt: str, params: Dict[str, Any]) -> str:
        """OpenAI APIを呼び出す"""
        from openai import OpenAI

        client = OpenAI(api_key=params["api_key"])
        response = client.chat.completions.create(
            model=params["model"],
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=params["temperature"],
            max_tokens=params["max_tokens"],
        )

        content = response.choices[0].message.content
        if content is None:
            raise RuntimeError(
                "OpenAI API could not generate a response. "
                "This may be due to:\n"
                "- Rate limiting (API quota exceeded)\n"
                "- Content filtering\n"
                "- Insufficient credits\n\n"
                "Please check your API usage and billing at https://platform.openai.com/usage"
            )

        return content


class AnthropicStrategy(LLMStrategy):
    """Anthropic Claude API実装"""

    def get_default_model(self) -> str:
        return os.getenv("DEFAULT_ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")

    def _get_api_key_env_var(self) -> str:
        return "ANTHROPIC_API_KEY"

    def _call_api(self, prompt: str, params: Dict[str, Any]) -> str:
        """Anthropic APIを呼び出す"""
        from anthropic import Anthropic
        from anthropic.types import TextBlock

        client = Anthropic(api_key=params["api_key"])
        response = client.messages.create(
            model=params["model"],
            max_tokens=params["max_tokens"],
            temperature=params["temperature"],
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        # content[0]がTextBlockであることを確認
        first_block = response.content[0]
        if not isinstance(first_block, TextBlock):
            raise RuntimeError(
                f"Anthropic API returned unexpected content type: {type(first_block).__name__}. "
                "This may be due to:\n"
                "- Content filtering\n"
                "- Rate limiting\n"
                "- API quota exceeded\n\n"
                "Please check your API usage at https://console.anthropic.com/"
            )

        return first_block.text


class LLMStrategyFactory:
    """
    LLMストラテジーのファクトリークラス
    プロバイダー名から適切なストラテジーを生成
    """

    _strategies: Dict[str, type[LLMStrategy]] = {
        "gemini": GeminiStrategy,
        "openai": OpenAIStrategy,
        "anthropic": AnthropicStrategy,
    }

    @classmethod
    def create(cls, provider: str) -> LLMStrategy:
        """
        プロバイダー名から対応するストラテジーを生成

        Args:
            provider: プロバイダー名 (gemini, openai, anthropic)

        Returns:
            LLMStrategy実装

        Raises:
            ValueError: サポートされていないプロバイダーの場合
        """
        strategy_class = cls._strategies.get(provider)
        if not strategy_class:
            supported = ", ".join(cls._strategies.keys())
            raise ValueError(
                f"Unsupported provider: {provider}. "
                f"Supported providers: {supported}"
            )
        return strategy_class()

    @classmethod
    def register_strategy(cls, provider: str, strategy_class: type[LLMStrategy]):
        """
        新しいストラテジーを登録（プラグイン機構として利用可能）

        Args:
            provider: プロバイダー名
            strategy_class: LLMStrategy実装クラス
        """
        cls._strategies[provider] = strategy_class

    @classmethod
    def get_supported_providers(cls) -> list[str]:
        """サポートされているプロバイダー一覧を取得"""
        return list(cls._strategies.keys())
