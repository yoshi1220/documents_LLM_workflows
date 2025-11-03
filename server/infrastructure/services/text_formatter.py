"""テキスト整形サービス実装"""
from domain.services.node_executor_service import ITextFormatter


class TextFormatterService(ITextFormatter):
    """複数のルールを順番に適用してテキストを整形"""

    def format(self, text: str, rules: list) -> str:
        formatted_text = text

        for rule in rules:
            if not isinstance(rule, dict):
                raise ValueError(f"Rule must be a dictionary: {rule}")

            rule_type = rule.get("type")
            if not rule_type:
                raise ValueError("Rule type is required")

            formatted_text = self._apply_rule(formatted_text, rule_type)

        return formatted_text

    def _apply_rule(self, text: str, rule_type: str) -> str:
        if rule_type == "to_uppercase":
            return text.upper()

        elif rule_type == "to_lowercase":
            return text.lower()

        elif rule_type == "trim_whitespace":
            return text.strip()

        elif rule_type == "half_to_full_width":
            # 半角英数字を全角に変換
            return text.translate(
                str.maketrans(
                    "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
                    "０１２３４５６７８９ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ",
                )
            )

        else:
            raise ValueError(f"Unknown rule type: {rule_type}")
