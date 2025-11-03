"""LLMサービス実装"""
import os
from typing import Dict, Any
from domain.services.node_executor_service import ILLMService
from llm_strategies import LLMStrategyFactory


class LLMService(ILLMService):
    """LLM Strategy Patternを利用したテキスト生成"""

    def generate(self, prompt: str, config: Dict[str, Any]) -> str:
        provider = config.get("provider", os.getenv("DEFAULT_LLM_PROVIDER", "gemini"))

        try:
            strategy = LLMStrategyFactory.create(provider)
        except ValueError as e:
            raise ValueError(f"Invalid LLM provider: {str(e)}")

        try:
            return strategy.generate(prompt, config)
        except Exception as e:
            raise RuntimeError(f"Failed to generate text: {str(e)}")
