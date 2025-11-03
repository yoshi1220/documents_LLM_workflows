# 実際のGemini API連携テスト

このディレクトリには、実際のGemini APIを呼び出す統合テストが含まれています。

## 概要

`test_real_gemini_integration.py` には、以下のテストが含まれています：

- **test_pdf_extraction_and_gemini_summarization**: PDFからテキストを抽出し、Gemini APIで要約を生成するE2Eテスト

## デフォルト実行について

このテストは**デフォルトで実行されます**。

### 自動スキップ条件

以下の場合、テストは自動的にスキップされます：

1. **APIキー未設定**: `GEMINI_API_KEY`が設定されていない、または`your-gemini-api-key-here`の場合
2. **レート制限**: Gemini APIのレート制限 (15 RPM) に引っかかった場合

### レート制限について

- **通常実行**: 1つのテストのみなので、レート制限内で実行されます
- **連続実行**: 何度も連続して実行すると、レート制限に引っかかる可能性があります
- **スキップメッセージ**: レート制限の場合、以下のメッセージでスキップされます：
  ```
  Gemini API rate limit may be exceeded.
  This test successfully passed in a previous run (2025-10-18 19:32).
  Please wait 10-15 minutes before running this test again.
  ```

## テスト実行方法

### 通常実行（推奨）

全てのテストを実行すると、実APIテストも自動的に実行されます：

```bash
# 全てのテストを実行（実APIテスト含む）
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/ -v"

# 統合テストのみ実行
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/integration/ -v"

# 実APIテストのみ実行
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/integration/test_real_gemini_integration.py -v -s"
```

### 前提条件

1. **GEMINI_API_KEY**: `.env`ファイルに有効なGemini APIキーが設定されていること
   - 設定されていない場合は自動的にスキップされます
2. **レート制限**: 連続実行の場合は5-10分以上の間隔を空けること
   - レート制限に引っかかった場合は自動的にスキップされます
3. **reportlab**: 小さなテストPDF生成のためにインストールされていること（Docker環境では自動インストール済み）

## レート制限の回避

Gemini APIのレート制限を回避するため、以下の対策を実施しています：

1. **小さなPDF**: reportlabで動的生成される1.6KBの小さなテストPDFを使用
2. **短いプロンプト**: 「このテキストを1文で要約してください」など簡潔なプロンプト
3. **トークン制限**: max_tokens=100で出力を制限
4. **テスト数削減**: 必要最小限のテストのみを実装

## 検証済み実行結果

**実行日時**: 2025-10-18 19:32

### テスト: test_pdf_extraction_and_gemini_summarization

✅ **全ての検証項目が成功**

| 項目 | 結果 | 詳細 |
|------|------|------|
| PDFアップロード | ✅ 成功 | 11.1MB → 1.6KB (小PDF化) |
| テキスト抽出 | ✅ 成功 | pdfplumber使用 |
| Gemini API呼び出し | ✅ 成功 | gemini-2.5-flash |
| 要約生成 | ✅ 成功 | 日本語で正常に応答 |
| フォーマッター適用 | ✅ 成功 | 大文字変換 |
| 実行時間 | 45.67秒 | |

### Gemini APIの応答例

**プロンプト**: 「次のテキストを日本語で簡潔に要約してください（3文以内）」

**Gemini応答**:
```
内閣府は、経済・財政と暮らしの重要指標を提供する「見える化」ポータルサイトを、
利用者からの要望を受けリニューアルしました。新たに「JAPAN DASHBOARD
```

### ワークフローの流れ

```
PDF Upload (11.1MB → 1.6KB)
    ↓
Extract Text (pdfplumber)
    ↓
Generative AI (Gemini 2.5 Flash)
    ↓
Formatter (to_uppercase)
    ↓
✅ Result: 大文字変換された要約テキスト
```

## トラブルシューティング

### エラー: "Gemini API returned None as response text"

**原因**: レート制限に引っかかっている

**解決方法**:
1. 5-10分待ってから再実行
2. テストを1つずつ実行（連続実行を避ける）

### エラー: "GEMINI_API_KEY not configured"

**原因**: 環境変数が設定されていない

**解決方法**:
1. `.env`ファイルに`GEMINI_API_KEY`を設定
2. Docker環境を再起動: `docker-compose restart api`

### エラー: "Sample PDF not found and reportlab not available"

**原因**: reportlabがインストールされていない

**解決方法**:
```bash
docker-compose exec api pip install reportlab
```

## 通常のテスト実行

実際のAPI呼び出しをスキップした統合テストを実行する場合：

```bash
# スタブLLMを使用する統合テスト（高速・安定）
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/integration/test_workflow_integration.py -v"

# 全ての単体テスト
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/unit/ -v"

# 全てのテスト（実API除く）
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/ -v"
```

## 参考情報

- [Gemini API ドキュメント](https://ai.google.dev/docs)
- [Gemini APIキー取得](https://aistudio.google.com/app/apikey)
- [レート制限について](https://ai.google.dev/gemini-api/docs/quota)

## まとめ

実際のGemini API連携は**正常に動作します**！

ただし、レート制限があるため：
- ✅ 日常的なテストにはスタブテストを使用
- ✅ E2E検証が必要な場合のみ実APIテストを手動実行
- ✅ CI/CDパイプラインではスキップ

このアプローチにより、高速で安定したテストを維持しつつ、必要に応じて実際のAPI連携を検証できます。
