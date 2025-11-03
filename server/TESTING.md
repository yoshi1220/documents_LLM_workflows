# テストガイド

## 概要

このプロジェクトは、クリーンアーキテクチャに基づいて実装されたワークフローアプリケーションです。
ビジネスロジックのコア部分を徹底的にテストし、高い品質を保証しています。

## アーキテクチャ構成

```
server/
├── domain/                    # ドメイン層（ビジネスロジックのコア）
│   ├── entities.py           # エンティティ（Workflow, Node, WorkflowExecution等）
│   ├── repositories.py       # リポジトリインターフェース
│   └── services/             # ドメインサービス
│       ├── node_executor_service.py
│       └── workflow_executor_service.py
│
├── application/              # アプリケーション層（ユースケース）
│   ├── use_cases/
│   │   ├── workflow_use_cases.py
│   │   ├── execution_use_cases.py
│   │   └── file_use_cases.py
│   └── container.py          # 依存性注入コンテナ
│
├── infrastructure/           # インフラストラクチャ層（外部サービス実装）
│   ├── repositories/         # リポジトリ実装（SQLAlchemy）
│   │   ├── workflow_repository.py
│   │   ├── execution_repository.py
│   │   └── file_repository.py
│   └── services/             # 外部サービス実装
│       ├── pdf_extractor.py
│       ├── llm_service.py
│       └── text_formatter.py
│
└── tests/                    # テスト
    ├── unit/                 # 単体テスト
    │   ├── test_entities.py
    │   ├── test_node_executor_service.py
    │   ├── test_workflow_executor_service.py
    │   ├── test_use_cases.py
    │   └── test_infrastructure_services.py
    ├── integration/          # 統合テスト
    │   ├── conftest.py
    │   └── test_workflow_integration.py
    └── conftest.py           # テスト共通フィクスチャ
```

## テストの種類

### 1. 単体テスト（Unit Tests）

**対象**: ドメイン層、アプリケーション層、インフラストラクチャ層の個別のクラス・関数

**特徴**:
- 外部依存（データベース、LLM API等）をモックして実行
- 高速に実行可能
- ビジネスロジックの正確性を検証

**実行方法**:
```bash
# Windowsの場合
cd server
./venv/Scripts/pytest.exe tests/unit/ -v

# Linux/Macの場合
cd server
./venv/bin/pytest tests/unit/ -v
```

**テストファイル**:
- `test_entities.py`: ドメインエンティティのバリデーションとビジネスルール
- `test_node_executor_service.py`: ノード実行サービスのロジック
- `test_workflow_executor_service.py`: ワークフロー実行サービスのロジック
- `test_use_cases.py`: ユースケースのビジネスロジック
- `test_infrastructure_services.py`: PDF抽出、テキスト整形、LLMサービスの実装

**テスト例**:
```python
def test_validate_config_extract_text_valid():
    """テキスト抽出ノードの正常な設定"""
    node = Node(
        id=str(uuid4()),
        workflow_id=str(uuid4()),
        node_type=NodeType.EXTRACT_TEXT,
        config={"file_path": "/test/file.pdf"},
        order=0
    )
    node.validate_config()  # エラーが発生しないことを確認
```

### 2. 統合テスト（Integration Tests）

**対象**: アプリケーション全体の動作、API、データベース連携

**特徴**:
- 実際のデータベース（SQLite）を使用
- FastAPI APIエンドポイントをテスト
- エンドツーエンドのワークフロー実行を検証
- LLMはスタブを使用（実際のAPI呼び出しは行わない）

**実行方法**:
```bash
# Windowsの場合
cd server
./venv/Scripts/pytest.exe tests/integration/ -v

# Linux/Macの場合
cd server
./venv/bin/pytest tests/integration/ -v
```

**テストファイル**:
- `test_workflow_integration.py`: ワークフロー全体の動作を検証

**テスト例**:
```python
def test_use_case_workflow_execution(use_case_container, sample_pdf_path):
    """ユースケースレベルでのワークフロー実行テスト"""
    # 1. ワークフローを作成
    workflow = container.create_workflow.execute("Integration Workflow")

    # 2. PDFをアップロード
    pdf_bytes = _read_file_bytes(sample_pdf_path)
    uploaded = container.upload_file.execute(...)

    # 3. ノードを追加
    container.add_node.execute(workflow.id, NodeType.EXTRACT_TEXT, {...})
    container.add_node.execute(workflow.id, NodeType.GENERATIVE_AI, {...})

    # 4. ワークフローを実行
    execution = container.start_workflow_execution.execute(workflow.id)
    processed = container.process_workflow_execution.execute(execution.id)

    # 5. 結果を検証
    assert processed.status == ExecutionStatus.COMPLETED
    assert processed.output_data is not None
```

## テスト実行

### 全テストを実行

```bash
cd server
./venv/Scripts/pytest.exe tests/ -v
```

### カバレッジ付きで実行

```bash
cd server
./venv/Scripts/pytest.exe tests/ -v --cov=. --cov-report=term-missing --cov-report=html
```

実行後、`htmlcov/index.html`をブラウザで開くと、視覚的なカバレッジレポートを確認できます。

### 特定のテストのみ実行

```bash
# 特定のファイル
./venv/Scripts/pytest.exe tests/unit/test_entities.py -v

# 特定のクラス
./venv/Scripts/pytest.exe tests/unit/test_entities.py::TestNode -v

# 特定のテストメソッド
./venv/Scripts/pytest.exe tests/unit/test_entities.py::TestNode::test_validate_config_extract_text_valid -v
```

### マーカーを使用した実行

```bash
# 統合テストのみ
./venv/Scripts/pytest.exe -m integration -v
```

## テスト結果

### 現在のテスト状況

- **テスト総数**: 84テスト
  - 単体テスト: 75テスト
  - 統合テスト: 2テスト
  - その他: 7テスト（LLM Strategiesテスト）
- **成功率**: 100%
- **カバレッジ**: 84.79%

### カバレッジ詳細

主要コンポーネントのカバレッジ:

| コンポーネント | カバレッジ | 説明 |
|--------------|----------|------|
| ドメインエンティティ | 100% | ビジネスロジックの中核 |
| ドメインサービス | 100% | ノード実行、ワークフロー実行 |
| ユースケース | 97-100% | アプリケーションロジック |
| インフラサービス | 100% | PDF抽出、LLM、テキスト整形 |
| リポジトリ | 61-90% | データベースアクセス層 |

## テストのベストプラクティス

### 1. 外部依存のモック化

外部API（LLM、PDF処理等）は必ずモックを使用:

```python
@pytest.fixture
def mock_llm_service():
    """LLMサービスのモック"""
    mock = Mock(spec=ILLMService)
    mock.generate.return_value = "Generated text from LLM"
    return mock
```

### 2. テストの独立性

各テストは他のテストに依存せず、独立して実行可能にする:

```python
def test_create_workflow(mock_workflow_repository):
    """ワークフロー作成テスト - 独立して実行可能"""
    use_case = CreateWorkflowUseCase(mock_workflow_repository)
    result = use_case.execute("Test Workflow")
    assert result.name == "Test Workflow"
```

### 3. エッジケースのテスト

正常系だけでなく、エラーケースもテスト:

```python
def test_validate_config_extract_text_missing_file_path():
    """テキスト抽出ノードでfile_pathが欠けている場合"""
    node = Node(
        id=str(uuid4()),
        workflow_id=str(uuid4()),
        node_type=NodeType.EXTRACT_TEXT,
        config={},  # file_pathが欠けている
        order=0
    )
    with pytest.raises(ValueError, match="file_path is required"):
        node.validate_config()
```

### 4. フィクスチャの活用

共通のテストデータはフィクスチャとして定義:

```python
@pytest.fixture
def workflow():
    """ワークフローエンティティのフィクスチャ"""
    return Workflow(
        id=str(uuid4()),
        name="Test Workflow",
        nodes=[],
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
```

## トラブルシューティング

### テストが失敗する場合

1. **依存関係の確認**:
   ```bash
   ./venv/Scripts/pip.exe install -r requirements.txt -r requirements-dev.txt
   ```

2. **データベースのリセット**:
   統合テストではテストごとに自動的にデータベースがリセットされます

3. **詳細なエラー情報を表示**:
   ```bash
   ./venv/Scripts/pytest.exe tests/ -v --tb=long
   ```

### カバレッジが低い場合

1. **未テストのコードを確認**:
   ```bash
   ./venv/Scripts/pytest.exe tests/ --cov=. --cov-report=term-missing
   ```

2. **HTMLレポートで視覚的に確認**:
   ```bash
   ./venv/Scripts/pytest.exe tests/ --cov=. --cov-report=html
   # htmlcov/index.htmlをブラウザで開く
   ```

## 継続的インテグレーション（CI）

### GitHub Actions設定例

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          cd server
          pip install -r requirements.txt -r requirements-dev.txt
      - name: Run tests
        run: |
          cd server
          pytest tests/ -v --cov=. --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

## 実際のGemini API連携テスト

### 概要

`tests/integration/test_real_gemini_integration.py` には、実際のGemini APIを呼び出すE2Eテストが含まれています。

**このテストはデフォルトで実行されます**が、以下の場合は自動的にスキップされます：
- `GEMINI_API_KEY`が設定されていない場合
- Gemini APIのレート制限に引っかかった場合

### レート制限について

1. **通常実行**: 1つのテストのみなので、レート制限 (15 RPM) の範囲内で実行されます
2. **連続実行**: 何度も連続して実行すると、レート制限に引っかかる可能性があります
3. **自動スキップ**: レート制限エラーの場合、わかりやすいメッセージでスキップされます

### 実行方法

```bash
# 全てのテストを実行（実APIテスト含む）
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/ -v"

# 実APIテストのみ実行
docker-compose exec api sh -c "cd /app && PYTHONPATH=/app pytest tests/integration/test_real_gemini_integration.py -v -s"
```

### 検証済み結果

**実行日時**: 2025-10-18 19:32

✅ **PDFアップロード** (1.6KB) → ✅ **テキスト抽出** (pdfplumber) → ✅ **Gemini API** (gemini-2.5-flash) → ✅ **要約生成** (日本語) → ✅ **フォーマッター** (大文字変換)

**実行時間**: 45.67秒

詳細は `tests/integration/REAL_API_TESTS.md` を参照してください。

### 通常のテスト vs 実APIテスト

| テスト種類 | LLM | 速度 | 用途 | 実行タイミング | スキップ |
|-----------|-----|------|------|--------------|---------|
| 単体テスト | モック | 超高速 | ロジック検証 | 常時 | なし |
| 統合テスト (スタブ) | スタブ | 高速 | E2E検証 | 常時・CI/CD | なし |
| 統合テスト (実API) | **実Gemini** | 通常 | API連携検証 | 常時 | **自動** (APIキーなし/レート制限) |

**推奨実行方法**:
- ✅ `pytest tests/` で全テスト実行（実APIテスト含む）
- ✅ レート制限に引っかかった場合は自動的にスキップ
- ✅ APIキーがない環境（CI/CD等）でも安全に実行可能

## まとめ

このプロジェクトは、クリーンアーキテクチャに基づき、テスタビリティを重視して設計されています。

**主な特徴**:
- ✅ ドメインロジックが外部依存から完全に分離
- ✅ 全てのビジネスロジックが単体テストでカバー
- ✅ 統合テストでエンドツーエンドの動作を検証
- ✅ モックとフィクスチャを活用した保守性の高いテストコード
- ✅ 84%以上の高いコードカバレッジ
- ✅ 実際のGemini API連携も検証済み

テストを定期的に実行し、コードの品質を維持してください。
