"""ノード実行サービス"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List
import os
from ..entities import Node, NodeType


class ITextExtractor(ABC):
    """テキスト抽出サービスのインターフェース"""

    @abstractmethod
    def extract_from_pdf(self, file_path: str) -> str:
        pass


class ILLMService(ABC):
    """LLMサービスのインターフェース"""

    @abstractmethod
    def generate(self, prompt: str, config: Dict[str, Any]) -> str:
        pass


class ITextFormatter(ABC):
    """テキスト整形サービスのインターフェース"""

    @abstractmethod
    def format(self, text: str, rules: list) -> str:
        pass


class NodeExecutorService:
    """ノードタイプに応じた処理を実行"""

    def __init__(
        self,
        text_extractor: ITextExtractor,
        llm_service: ILLMService,
        text_formatter: ITextFormatter
    ):
        self.text_extractor = text_extractor
        self.llm_service = llm_service
        self.text_formatter = text_formatter

    def execute(self, node: Node, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """ノードタイプに応じた処理を実行し、結果を返す"""
        node.validate_config()

        if node.node_type == NodeType.EXTRACT_TEXT:
            return self._execute_extract_text(node, input_data)
        elif node.node_type == NodeType.GENERATIVE_AI:
            return self._execute_generative_ai(node, input_data)
        elif node.node_type == NodeType.FORMATTER:
            return self._execute_formatter(node, input_data)
        else:
            raise ValueError(f"Unknown node type: {node.node_type}")

    def _execute_extract_text(
        self,
        node: Node,
        input_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        file_path = node.config["file_path"]
        text = self.text_extractor.extract_from_pdf(file_path)
        return {"text": text}

    def _execute_generative_ai(
        self,
        node: Node,
        input_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        user_prompt = node.config.get('prompt', '')
        input_text = input_data.get('text', '')

        config = dict(node.config)
        chunk_threshold = int(os.getenv('LLM_SUMMARY_CHUNK_THRESHOLD', '4000'))
        chunk_size = int(os.getenv('LLM_SUMMARY_CHUNK_SIZE', '3000'))
        chunk_overlap = int(os.getenv('LLM_SUMMARY_CHUNK_OVERLAP', '300'))
        enable_chunking = os.getenv('LLM_SUMMARY_ENABLE_CHUNKING', '1') not in ('0', 'false', 'False')

        if enable_chunking and len(input_text) > max(chunk_threshold, chunk_size):
            chunk_summaries: List[str] = []
            for index, chunk in enumerate(self._chunk_text(input_text, chunk_size, chunk_overlap)):
                chunk_prompt = f"{user_prompt}\n\n{chunk}"
                summary = self.llm_service.generate(chunk_prompt, config).strip()
                if summary:
                    chunk_summaries.append(summary)

            if chunk_summaries:
                combined_prompt = (
                    f"{user_prompt}\n\n"
                    "The document was processed in sections. Here are the interim summaries:\n"
                    + "\n".join(f"Section {idx + 1}: {summary}" for idx, summary in enumerate(chunk_summaries))
                    + "\n\nProvide a concise overall summary."
                )
                generated_text = self.llm_service.generate(combined_prompt, config)
                return {'text': generated_text}

        full_prompt = f"{user_prompt}\n\n{input_text}"
        generated_text = self.llm_service.generate(full_prompt, config)
        return {'text': generated_text}

    @staticmethod
    def _chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
        if chunk_size <= 0:
            return [text]

        overlap = max(0, min(overlap, chunk_size - 1))
        step = max(chunk_size - overlap, 1)
        chunks: List[str] = []
        start_index = 0
        text_length = len(text)

        while start_index < text_length:
            end_index = min(start_index + chunk_size, text_length)
            chunks.append(text[start_index:end_index])
            if end_index >= text_length:
                break
            start_index += step

        return chunks

    def _execute_formatter(
        self,
        node: Node,
        input_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        text = input_data.get("text", "")
        rules = node.config.get("rules", [])
        formatted_text = self.text_formatter.format(text, rules)
        return {"text": formatted_text}
