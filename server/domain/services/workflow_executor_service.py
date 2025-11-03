"""ワークフロー実行サービス"""
from typing import Dict, Any
import time
import os
from ..entities import Workflow, WorkflowExecution, NodeType
from .node_executor_service import NodeExecutorService


class WorkflowExecutorService:
    """ワークフロー内のノードを順番に実行"""

    def __init__(self, node_executor: NodeExecutorService):
        self.node_executor = node_executor

    def _get_wait_time_for_node(self, node_type: NodeType, config: Dict[str, Any]) -> float:
        """ノードタイプに応じた待機時間を取得（秒）"""
        if node_type != NodeType.GENERATIVE_AI:
            return 0.0

        # 環境変数で待機時間を上書き可能
        env_wait_time = os.getenv("LLM_RATE_LIMIT_WAIT_TIME")
        if env_wait_time:
            try:
                return float(env_wait_time)
            except ValueError:
                pass

        provider = config.get("provider", "gemini")
        model = config.get("model", "")

        # プロバイダー別のレート制限に基づく待機時間
        # 実際のレート制限は厳しいため、保守的な値を使用
        if provider == "gemini":
            if "pro" in model.lower():
                # Gemini Pro: RPM=5 → 安全のため20秒待機
                return 20.0
            else:
                # Gemini Flash: RPM=15 → 安全のため10秒待機
                # 理論上は4秒だが、バースト制限を避けるため長めに設定
                return 10.0
        elif provider == "openai":
            # OpenAI: 安全のため5秒待機
            return 5.0
        elif provider == "anthropic":
            # Anthropic: 安全のため5秒待機
            return 5.0
        else:
            # 不明なプロバイダー: 5秒待機
            return 5.0

    def execute(
        self,
        workflow: Workflow,
        execution: WorkflowExecution,
        *,
        start_execution: bool = True,
    ) -> WorkflowExecution:
        """ワークフローを実行し、実行結果を返す"""
        try:
            workflow.validate()

            if start_execution:
                execution.start()

            # ノードを順番に実行し、各ノードの結果を保存
            data = {"text": ""}
            nodes = workflow.get_sorted_nodes()
            node_results = {}

            for i, node in enumerate(nodes):
                # レート制限対策: LLMノード実行前に待機
                if i > 0:  # 最初のノード以外
                    wait_time = self._get_wait_time_for_node(node.node_type, node.config)
                    if wait_time > 0:
                        print(f"[Rate Limit] Waiting {wait_time}s before executing {node.node_type.value}...")
                        time.sleep(wait_time)

                data = self.node_executor.execute(node, data)
                node_results[node.id] = {
                    "node_type": node.node_type.value,
                    "order": node.order,
                    "output": data.copy()
                }

            execution.complete(data, node_results=node_results)

        except Exception as e:
            execution.fail(str(e))

        return execution
