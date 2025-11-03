# エラーハンドリング

このアプリケーションでは、LLM APIのレート制限やその他のエラーを適切にハンドリングし、ユーザーにわかりやすいメッセージを表示します。

## エラー表示の流れ

```
1. LLM API (Gemini/OpenAI/Anthropic)
   ↓ エラー発生
2. llm_strategies.py
   ↓ ユーザーフレンドリーなエラーメッセージ生成
3. node_executor_service.py
   ↓ エラー伝播
4. workflow_executor_service.py
   ↓ execution.fail(error_message)
5. データベース保存
   ↓
6. API レスポンス (ExecutionStatusResponse)
   ↓ error_message フィールド
7. フロントエンド (App.tsx)
   ↓ 赤文字で表示
8. ユーザー画面
```

## Gemini API エラーメッセージ

### レート制限エラー

**表示されるメッセージ:**

```
Gemini API could not generate a response. This may be due to:
- Rate limiting (15 requests per minute limit exceeded)
- Content filtering
- API quota exceeded

Please wait a few minutes and try again. If the problem persists, check your API quota at https://aistudio.google.com/app/apikey
```

**原因:**
- 短時間に多数のリクエストを送信した
- Gemini APIの無料枠の制限（15 RPM）に到達した
- 日次クォータを超過した

**解決方法:**
1. 5-10分待ってから再実行
2. Google AI Studioでクォータを確認: https://aistudio.google.com/app/apikey
3. 有料プランへのアップグレードを検討

## OpenAI API エラーメッセージ

**表示されるメッセージ:**

```
OpenAI API could not generate a response. This may be due to:
- Rate limiting (API quota exceeded)
- Content filtering
- Insufficient credits

Please check your API usage and billing at https://platform.openai.com/usage
```

**解決方法:**
1. OpenAIダッシュボードで使用状況を確認
2. クレジットを追加購入
3. レート制限の場合は数分待機

## Anthropic API エラーメッセージ

**表示されるメッセージ:**

```
Anthropic API returned unexpected content type: [type]. This may be due to:
- Content filtering
- Rate limiting
- API quota exceeded

Please check your API usage at https://console.anthropic.com/
```

**解決方法:**
1. Anthropicコンソールで使用状況を確認
2. APIキーの権限を確認
3. レート制限の場合は数分待機

## フロントエンドでの表示

### 実行ステータス画面

```typescript
// App.tsx (170-174行目)
{execution.error_message && (
  <p style={{ color: 'red' }}>
    <strong>Error:</strong> {execution.error_message}
  </p>
)}
```

### 表示例

**エラー発生時:**

```
Execution Status
ID: 09aeb8ef-c4ed-4b02-a29d-e77dcce45f21
Status: failed

Error: Gemini API could not generate a response. This may be due to:
- Rate limiting (15 requests per minute limit exceeded)
- Content filtering
- API quota exceeded

Please wait a few minutes and try again. If the problem persists, check your API quota at https://aistudio.google.com/app/apikey

[Refresh Status]
```

## テストでのエラーハンドリング

### 統合テスト

`tests/integration/test_real_gemini_integration.py` では、レート制限エラーを自動検出してテストをスキップします：

```python
if processed.status == ExecutionStatus.FAILED:
    if "Rate limiting" in processed.error_message or \
       "could not generate a response" in processed.error_message:
        pytest.skip("Gemini API rate limit detected...")
```

### テスト実行結果

```bash
# レート制限時
test_pdf_extraction_and_gemini_summarization SKIPPED
(Gemini API rate limit or quota issue detected.
This test successfully passed in a previous run (2025-10-18 19:32).
Please wait 10-15 minutes before running this test again.)
```

## ベストプラクティス

### 1. エラーメッセージの要件

✅ **良い例:**
```
Gemini API could not generate a response. This may be due to:
- Rate limiting (15 requests per minute limit exceeded)
- Content filtering
- API quota exceeded

Please wait a few minutes and try again.
```

❌ **悪い例:**
```
Gemini API returned None as response text
```

### 2. ユーザーフレンドリーなエラー

- ✅ 原因を説明する
- ✅ 解決方法を提示する
- ✅ 参考リンクを含める
- ❌ 技術的すぎる用語を避ける
- ❌ スタックトレースを表示しない

### 3. エラーの分類

| エラー種類 | 表示場所 | ユーザーアクション |
|----------|---------|-----------------|
| レート制限 | 実行ステータス画面 | 数分待つ |
| APIキーなし | サーバーログ | 環境変数設定 |
| コンテンツフィルタリング | 実行ステータス画面 | プロンプト修正 |
| クォータ超過 | 実行ステータス画面 | クォータ追加購入 |

## 開発者向け情報

### エラーメッセージの編集

エラーメッセージは `server/llm_strategies.py` で定義されています：

```python
# Geminiのエラーメッセージ (138-147行目)
if response.text is None:
    raise RuntimeError(
        "Gemini API could not generate a response. "
        "This may be due to:\n"
        "- Rate limiting (15 requests per minute limit exceeded)\n"
        "- Content filtering\n"
        "- API quota exceeded\n\n"
        "Please wait a few minutes and try again. "
        "If the problem persists, check your API quota at https://aistudio.google.com/app/apikey"
    )
```

### APIレスポンスの構造

```json
{
  "id": "09aeb8ef-c4ed-4b02-a29d-e77dcce45f21",
  "workflow_id": "abc123",
  "status": "failed",
  "error_message": "Gemini API could not generate a response. This may be due to:\n- Rate limiting...",
  "started_at": "2025-10-18T12:00:00Z",
  "completed_at": "2025-10-18T12:00:05Z"
}
```

## まとめ

✅ **実装完了:**
- Gemini/OpenAI/Anthropic APIのエラーをユーザーフレンドリーに表示
- フロントエンドで赤文字でエラーメッセージを表示
- テストで自動的にレート制限を検出してスキップ
- 原因・解決方法・参考リンクを含む詳細なエラーメッセージ

これにより、ユーザーはエラーが発生した際に、何が問題で、どう解決すればよいかを明確に理解できます。
