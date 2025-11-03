# ワークフローアプリケーション 開発調査結果

## プロジェクト概要

ワークフローアプリケーションバックエンドの実装。
シンプルな FastAPI + React アプリケーション。
非同期処理でのタスク実行によりLLMの処理を実装する。

## 開発方針・コーディング規約

### 基本方針

1. **コード品質の重視**
   - 可読性、保守性、拡張性を最優先
   - SOLID原則に基づいた設計
   - DRY（Don't Repeat Yourself）原則の徹底
   - Clean Architecture, Clean Codeの徹底

2. **ベストプラクティスの適用**
   - 言語・フレームワークの推奨パターンに従う
   - セキュリティリスクの最小化
   - パフォーマンス最適化の考慮

3. **潜在的問題の予見**
   - エッジケースの洗い出し
   - エラーハンドリングの網羅
   - 将来の拡張性を考慮した設計

### 作業プロセス

**コードレビュー時：**
- 厳密なレビューを実施
- 改善点を具体的に指摘（コード例を含む）
- アンチパターンの検出と代替案の提示

**リファクタリング時：**
- SOLID原則に基づいた設計改善
- 既存機能の動作を保証
- テストカバレッジの維持・向上

**デバッグ時：**
- ステップバイステップでプロセスを説明
- 根本原因の特定
- 再発防止策の提案

### TypeScript/React フロントエンド規約

- 型安全性の確保（`any`の使用を避ける）
- カスタムフックによるロジック分離
- Props の明示的な型定義
- useEffect の依存配列の正確な管理

### Python バックエンド規約

- 型ヒント（Type Hints）の徹底
- Pydantic による入力検証
- 例外処理の適切な実装
- ロギングの充実

## 要件サマリー

### 必須要件

1. **データストアを用いてデータを永続化する**

   - MySQL 8.0 (Docker) + SQLAlchemy 2.0

2. **Workflow の実行を非同期処理にする**

   - Celery + Redis によるタスクキュー実装

3. **NodeType.GENERATIVE_AI の実装**

   - OpenAI API 連携
   - プロンプト・モデルはユーザー設定可能
   - パラメータ: provider, model, prompt, temperature, max_tokens

4. **NodeType.FORMATTER の実装**

   - テキスト整形機能
   - ルール: to_uppercase, to_lowercase, half_to_full_width, trim_whitespace
   - ユーザーが複数ルールを設定可能

5. **PDF ファイルアップロード + NodeType.EXTRACT_TEXT 実装**
   - multipart/form-data で PDF アップロード
   - PyPDF2 / pdfplumber でテキスト抽出

## 技術スタック

### 開発環境

- **OS**: Windows
- **Python 実行**: `py` コマンド (Python Launcher)
- **仮想環境**: venv (`py -m venv`)

### バックエンド

- **言語**: Python 3.11+
- **Web フレームワーク**: FastAPI 0.110+
- **データベース**: MySQL 8.0 (Docker)
- **ORM**: SQLAlchemy 2.0 + PyMySQL
- **マイグレーション**: Alembic
- **非同期処理**: Celery 5.3 + Redis 7
- **PDF 処理**: PyPDF2, pdfplumber
- **LLM**:
  - Google Gemini 2.5 Flash (google-genai 1.0+) - デフォルト・無料枠あり
    - 不明点が出た場合は必ず最新の公式ドキュメントを Web で確認すること（[Google Gen AI SDK Docs](https://googleapis.github.io/python-genai/) / [Gemini API Docs](https://ai.google.dev/gemini-api/docs)）
    - 旧 `google-generativeai` SDK はレガシーのため利用しない
  - OpenAI API (openai 1.14+) - オプション

### フロントエンド

- **言語**: TypeScript 4.5+
- **フレームワーク**: React 18
- **ビルドツール**: Vite 4.0
- **状態管理**: TanStack Query (React Query), Zustand
- **UI**: shadcn/ui + Radix UI + Tailwind CSS
- **ワークフローエディタ**: React Flow
- **ファイルアップロード**: React Dropzone
- **フォーム**: React Hook Form + Zod

### インフラ

- **コンテナ**: Docker + Docker Compose
- **サービス**: MySQL, Redis, FastAPI, Celery Worker, Celery Flower

## アーキテクチャ設計

### システム構成図

```
┌──────────────┐
│   Client     │
│ (React+Vite) │
│  Port: 3000  │
└──────┬───────┘
       │ HTTP
       ▼
┌──────────────────────────────────────┐
│         FastAPI Application          │
│            Port: 8000                │
│  ┌────────────────────────────────┐ │
│  │  Endpoints:                    │ │
│  │  - POST /workflows             │ │
│  │  - GET  /workflows/{id}        │ │
│  │  - POST /workflows/{id}/nodes  │ │
│  │  - POST /workflows/{id}/files  │ │
│  │  - POST /workflows/{id}/run    │ │
│  │  - GET  /workflows/{id}/executions/{exec_id} │
│  └────────────────────────────────┘ │
└───────┬──────────────┬───────────────┘
        │              │
        ▼              ▼
┌──────────────┐  ┌──────────────┐
│    MySQL     │  │    Redis     │
│   Port:3306  │  │  Port: 6379  │
│              │  │              │
│ - workflows  │  │ - Broker     │
│ - nodes      │  │ - Backend    │
│ - executions │  └──────┬───────┘
│ - files      │         │
└──────────────┘         │
                         ▼
                ┌─────────────────┐
                │  Celery Worker  │
                │                 │
                │ - execute_task  │
                │ - node executors│
                └─────────────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Celery Flower   │
                │  Port: 5555     │
                │  (Monitoring)   │
                └─────────────────┘
```

### ディレクトリ構成

```
source/
├── claude.md                    # 本ドキュメント
├── docker-compose.yml           # Docker設定
├── .env                         # 環境変数 (gitignore)
├── .env.example                 # 環境変数サンプル
├── .gitignore
├── README.md                    # セットアップ・使用方法
│
├── server/                      # バックエンド
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                  # FastAPIエントリポイント
│   ├── models.py                # Pydanticモデル (既存仕様維持)
│   ├── schemas.py               # Request/Responseスキーマ
│   ├── database.py              # SQLAlchemyモデル、DB接続
│   ├── tasks.py                 # Celeryタスク定義
│   ├── node_executors.py        # ノード実行ロジック
│   ├── alembic.ini              # Alembic設定
│   └── alembic/                 # マイグレーションスクリプト
│       ├── env.py
│       └── versions/
│
└── client/                      # フロントエンド
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    ├── tailwind.config.js
    ├── postcss.config.js
    └── src/
        ├── main.tsx
        ├── App.tsx
        ├── types.ts             # TypeScript型定義
        ├── api.ts               # API通信層
        ├── routes/              # ページコンポーネント
        │   ├── index.tsx
        │   ├── WorkflowListPage.tsx
        │   ├── WorkflowEditorPage.tsx
        │   └── ExecutionHistoryPage.tsx
        ├── components/          # 再利用コンポーネント
        │   ├── ui/              # shadcn/ui基本コンポーネント
        │   ├── workflow/
        │   │   ├── WorkflowCanvas.tsx    # React Flow
        │   │   ├── NodeCard.tsx
        │   │   └── NodeConfigPanel.tsx
        │   ├── nodes/           # ノード設定UI
        │   │   ├── ExtractTextConfig.tsx
        │   │   ├── GenerativeAIConfig.tsx
        │   │   └── FormatterConfig.tsx
        │   ├── FileUploader.tsx
        │   └── ExecutionStatus.tsx
        ├── hooks/               # カスタムフック
        │   ├── useWorkflows.ts
        │   ├── useNodes.ts
        │   ├── useExecutions.ts
        │   └── useFileUpload.ts
        └── styles/
            └── globals.css
```

## データベース設計

### ER 図

```
┌─────────────────┐
│   workflows     │
├─────────────────┤
│ id (PK)         │◄──────┐
│ name            │       │
│ created_at      │       │
│ updated_at      │       │
└─────────────────┘       │
                          │
                          │ 1:N
                          │
        ┌─────────────────┼─────────────────────┐
        │                 │                     │
        │                 │                     │
┌───────▼─────────┐  ┌────▼────────────────┐  ┌▼──────────────────┐
│     nodes       │  │ workflow_executions │  │  uploaded_files   │
├─────────────────┤  ├─────────────────────┤  ├───────────────────┤
│ id (PK)         │  │ id (PK)             │  │ id (PK)           │
│ workflow_id (FK)│  │ workflow_id (FK)    │  │ workflow_id (FK)  │
│ node_type       │  │ status              │  │ filename          │
│ config (JSON)   │  │ celery_task_id      │  │ file_path         │
│ order           │  │ input_data (JSON)   │  │ content_type      │
└─────────────────┘  │ output_data (JSON)  │  │ file_size         │
                     │ error_message       │  │ uploaded_at       │
                     │ started_at          │  └───────────────────┘
                     │ completed_at        │
                     │ created_at          │
                     └─────────────────────┘
```

### テーブル定義

#### workflows

| カラム名   | 型           | 制約     | 説明           |
| ---------- | ------------ | -------- | -------------- |
| id         | VARCHAR(36)  | PK       | UUID           |
| name       | VARCHAR(255) | NOT NULL | ワークフロー名 |
| created_at | DATETIME     | NOT NULL | 作成日時       |
| updated_at | DATETIME     | NOT NULL | 更新日時       |

#### nodes

| カラム名    | 型          | 制約         | 説明                                 |
| ----------- | ----------- | ------------ | ------------------------------------ |
| id          | VARCHAR(36) | PK           | UUID                                 |
| workflow_id | VARCHAR(36) | FK, NOT NULL | ワークフロー ID                      |
| node_type   | ENUM        | NOT NULL     | extract_text/generative_ai/formatter |
| config      | JSON        | NOT NULL     | ノード固有設定                       |
| order       | INT         | NOT NULL     | 実行順序                             |

#### workflow_executions

| カラム名       | 型           | 制約         | 説明                             |
| -------------- | ------------ | ------------ | -------------------------------- |
| id             | VARCHAR(36)  | PK           | UUID                             |
| workflow_id    | VARCHAR(36)  | FK, NOT NULL | ワークフロー ID                  |
| status         | ENUM         | NOT NULL     | pending/running/completed/failed |
| celery_task_id | VARCHAR(255) | NULL         | Celery タスク ID                 |
| input_data     | JSON         | NULL         | 入力データ                       |
| output_data    | JSON         | NULL         | 出力データ                       |
| error_message  | TEXT         | NULL         | エラーメッセージ                 |
| started_at     | DATETIME     | NULL         | 開始日時                         |
| completed_at   | DATETIME     | NULL         | 完了日時                         |
| created_at     | DATETIME     | NOT NULL     | 作成日時                         |

#### uploaded_files

| カラム名     | 型           | 制約     | 説明                  |
| ------------ | ------------ | -------- | --------------------- |
| id           | VARCHAR(36)  | PK       | UUID                  |
| workflow_id  | VARCHAR(36)  | FK, NULL | ワークフロー ID       |
| filename     | VARCHAR(255) | NOT NULL | ファイル名            |
| file_path    | VARCHAR(512) | NOT NULL | 保存パス              |
| content_type | VARCHAR(100) | NOT NULL | MIME タイプ           |
| file_size    | INT          | NOT NULL | ファイルサイズ(bytes) |
| uploaded_at  | DATETIME     | NOT NULL | アップロード日時      |

## API 設計

### エンドポイント一覧

#### ワークフロー管理

**POST /workflows**

- リクエスト: `{"name": "My Workflow"}`
- レスポンス: `{"id": "uuid", "name": "My Workflow"}`

**GET /workflows/{wf_id}**

- レスポンス: `{"id": "uuid", "name": "...", "nodes": [...]}`

**POST /workflows/{wf_id}/nodes**

- リクエスト: `{"node_type": "generative_ai", "config": {...}}`
- レスポンス: `{"message": "Node added", "node_id": "uuid"}`

#### ファイル管理

**POST /workflows/{wf_id}/files**

- リクエスト: multipart/form-data (file)
- レスポンス: `{"file_id": "uuid", "filename": "...", "file_size": 12345}`

#### 実行管理

**POST /workflows/{wf_id}/run**

- レスポンス: `{"execution_id": "uuid", "workflow_id": "uuid", "status": "pending", "created_at": "..."}`

**GET /workflows/{wf_id}/executions/{exec_id}**

- レスポンス: `{"id": "uuid", "status": "completed", "output_data": {...}, ...}`

## ノード実装仕様

### NodeType.EXTRACT_TEXT

**config 例:**

```json
{
  "file_path": "/app/uploads/xxx.pdf"
}
```

**処理:**

1. pdfplumber で PDF テキスト抽出
2. 失敗時は PyPDF2 でフォールバック
3. 出力: `{"text": "抽出されたテキスト"}`

### NodeType.GENERATIVE_AI

**対応プロバイダー:**
- `gemini` (デフォルト) - Google Gemini models
- `openai` - OpenAI GPT models

**利用可能なGeminiモデル:**
- `gemini-2.5-flash` (デフォルト) - 高速・無料枠充実 (250 RPD)
- `gemini-2.5-pro` - 高度な推論 (25-100 RPD、制限あり)

**config 例 (Gemini 2.5 Flash):**

```json
{
  "provider": "gemini",
  "model": "gemini-2.5-flash",
  "prompt": "以下のテキストを要約してください",
  "temperature": 0.7,
  "max_tokens": 1000
}
```

**config 例 (Gemini 2.5 Pro):**

```json
{
  "provider": "gemini",
  "model": "gemini-2.5-pro",
  "prompt": "複雑な分析タスク",
  "temperature": 0.7,
  "max_tokens": 2000
}
```

**config 例 (OpenAI):**

```json
{
  "provider": "openai",
  "model": "gpt-5",
  "prompt": "以下のテキストを要約してください",
  "temperature": 0.7,
  "max_tokens": 1000
}
```

**処理:**

1. 入力データの`text`を取得
2. プロンプトと結合
3. LLM API 呼び出し (Gemini または OpenAI)
4. 出力: `{"text": "生成されたテキスト"}`

### NodeType.FORMATTER

**config 例:**

```json
{
  "rules": [
    { "type": "to_uppercase" },
    { "type": "trim_whitespace" },
    { "type": "half_to_full_width" }
  ]
}
```

**処理:**

1. rules を順に適用
2. サポートルール:
   - `to_uppercase`: 大文字変換
   - `to_lowercase`: 小文字変換
   - `trim_whitespace`: 前後空白削除
   - `half_to_full_width`: 半角 → 全角
3. 出力: `{"text": "整形されたテキスト"}`

## 非同期処理フロー

```
1. クライアント: POST /workflows/{id}/run
   ↓
2. FastAPI: WorkflowExecutionレコード作成 (status=pending)
   ↓
3. FastAPI: Celeryタスクをキューに投入
   ↓
4. FastAPI: execution_idをレスポンス (即座に返却)
   ↓
5. Celery Worker: タスクをキューから取得
   ↓
6. Celery Worker: status=runningに更新
   ↓
7. Celery Worker: ノードを順次実行
   ↓
8. Celery Worker: status=completed/failed, output_data更新
   ↓
9. クライアント: GET /executions/{id} で結果ポーリング
```

## 環境変数

```env
# Database
DATABASE_URL=mysql+pymysql://workflow_user:workflow_password@mysql:3306/workflow_db

# Redis
REDIS_URL=redis://redis:6379/0

# LLM API Keys
# Google Gemini (推奨: 無料枠あり)
GEMINI_API_KEY=your-gemini-api-key-here

# OpenAI (オプション: 従量課金)
OPENAI_API_KEY=your-openai-api-key-here

# Application
UPLOAD_DIR=/app/uploads
MAX_UPLOAD_SIZE=10485760  # 10MB
```

### Gemini API キーの取得方法

1. [Google AI Studio](https://aistudio.google.com/app/apikey) にアクセス
2. Googleアカウントでログイン
3. "Get API Key" をクリック
4. 生成されたAPIキーをコピーして`.env`に設定

**Gemini無料枠の比較:**

| モデル | RPM | RPD | 特徴 | 推奨用途 |
|--------|-----|-----|------|---------|
| **2.5 Flash** | 15 | 250-1,500 | 高速・充実 | 日常的な処理 |
| **2.5 Pro** | 5 | 25-100 | 高度な推論 | 複雑な分析 |

**注意:** Pro は 10-15 プロンプトで急速にレート制限されるため、基本的には Flash の使用を推奨

## Docker 構成

### サービス一覧

1. **mysql** (Port: 3306)

   - MySQL 8.0
   - 文字コード: utf8mb4
   - 永続化: mysql_data volume

2. **redis** (Port: 6379)

   - Redis 7-alpine
   - 永続化: redis_data volume

3. **api** (Port: 8000)

   - FastAPI アプリケーション
   - ホットリロード有効

4. **celery_worker**

   - Celery ワーカープロセス
   - ログレベル: info

5. **celery_flower** (Port: 5555)
   - Celery モニタリング UI (Optional)

## 実装優先順位

### Phase 1: 基盤構築

1. ✅ 要件分析・設計完了
2. Docker 環境構築 (docker-compose.yml)
3. データベース設計・マイグレーション
4. 基本 API 実装 (既存エンドポイントの DB 対応)

### Phase 2: ノード実装

5. ファイルアップロード機能
6. NodeType.EXTRACT_TEXT 実装
7. NodeType.FORMATTER 実装
8. NodeType.GENERATIVE_AI 実装 (OpenAI 連携)

### Phase 3: 非同期処理

9. Celery 統合
10. ワークフロー非同期実行
11. 実行履歴管理 API

### Phase 4: フロントエンド

12. 基本セットアップ (Vite + React + TypeScript)
13. API 通信層 (TanStack Query)
14. ワークフロー一覧・作成画面
15. ノード追加 UI
16. 実行・ステータス表示

### Phase 5: テスト・ドキュメント

20. Unit テスト (pytest)
21. Integration テスト
22. README 作成
23. API 仕様ドキュメント

## 開発時のコマンド

### Python 仮想環境 (Windows)

```bash
# 仮想環境作成
py -m venv venv

# 仮想環境有効化
venv\Scripts\activate

# 依存関係インストール
pip install -r server/requirements.txt

# 仮想環境無効化
deactivate
```

### Docker 操作

```bash
# 起動
docker-compose up -d

# ログ確認
docker-compose logs -f api
docker-compose logs -f celery_worker

# 再起動
docker-compose restart api celery_worker

# 停止・削除
docker-compose down
docker-compose down -v  # ボリュームも削除
```

### マイグレーション

```bash
# マイグレーション作成
docker-compose exec api alembic revision --autogenerate -m "description"

# マイグレーション適用
docker-compose exec api alembic upgrade head

# ロールバック
docker-compose exec api alembic downgrade -1
```

### データベース操作

```bash
# MySQLコンソール
docker-compose exec mysql mysql -u workflow_user -pworkflow_password workflow_db

# Redisコンソール
docker-compose exec redis redis-cli
```

## テスト戦略

### Unit Tests

- pytest + pytest-asyncio
- モックを使用したノード実行ロジックテスト
- データベースは SQLite でインメモリ

### Integration Tests

- FastAPI TestClient
- Celery eager mode (同期実行)
- 実際の DB コンテナを使用

### E2E Tests

- 完全なワークフロー実行テスト
- ファイルアップロード → 実行 → 結果取得

## 参考資料

- FastAPI: https://fastapi.tiangolo.com/
- SQLAlchemy 2.0: https://docs.sqlalchemy.org/
- Celery: https://docs.celeryq.dev/
- OpenAI API: https://platform.openai.com/docs/
- React Flow: https://reactflow.dev/
- TanStack Query: https://tanstack.com/query/

## ドキュメント作成ポリシー

### 個人情報・企業情報の取り扱い

このプロジェクトのドキュメント（README、API仕様、コード、コメント等）には、以下の情報を含めないこと：

- **企業名**: 特定の企業名やその略称
- **個人名**: 開発者、担当者、その他個人を特定できる名前
- **部署名**: 特定の組織内の部署や事業部の名称
- **固有のプロジェクト名**: 社内プロジェクトコードや固有名称

### 記述方針

- 汎用的で中立的な表現を使用する
- 技術的な内容に焦点を当てる
- 公開可能な情報のみを記載する

### **外部API・SDKの最新情報は必ずWebで確認すること**

**Claude Codeを含むAIアシスタントで開発する際の必須ルール**：

1. **外部API・SDKのバージョン情報やモデル名は絶対に推測しない**
   - Gemini, OpenAI, Anthropic等のLLM API
   - Google GenAI SDK等の外部ライブラリ
   - 利用可能なモデル一覧（例: gemini-1.5は廃止、gemini-2.0/2.5が現行）

2. **必ずWebSearchツールで最新情報を確認してから実装する**
   - 公式ドキュメントを検索
   - リリースノートを確認
   - 廃止予定・廃止済みAPIを確認

3. **確認すべき情報**：
   - 正しいSDKパッケージ名（例: `google-genai` vs `google-generativeai`）
   - 正しいインポート文（例: `from google import genai`）
   - 利用可能なモデル一覧
   - APIの正しい使用法
   - レート制限・無料枠の情報

4. **このポリシーが追加された理由**：
   - Gemini 1.5が段階的に廃止されているが、AIが古い情報で実装してしまった
   - 旧SDK（`google-generativeai`）が2025年11月サポート終了だが、AIが旧SDKを使用
   - 推測による実装は必ず失敗する

**❌ 絶対にやってはいけないこと**：
- 「おそらくgemini-1.5が使えるだろう」という推測
- 「google-generativeaiで良いだろう」という古い情報での実装
- Webで確認せずにコードを書く

**✅ 正しい手順**：
1. WebSearchで公式ドキュメントを検索
2. 最新のAPI仕様・利用可能なモデルを確認
3. 確認した情報に基づいて実装
4. claude.mdの「LLMモデル最新情報」セクションを更新

### コード内コメントの記述方針

**コード内のコメントには日付やバージョン情報を含めない**

❌ **NG**:
```python
# デフォルトモデル (GPT-5 - 2025年8月リリース)
# デフォルトモデルはClaude Sonnet 4 (2025年5月リリース)
```

✅ **OK**:
```python
# デフォルトモデル
```

**理由**:
- コード内の日付情報はメンテナンス負荷が高い
- バージョン情報や日付は CLAUDE.md の「LLMモデル最新情報」セクションで一元管理
- コメントはシンプルに保ち、技術的な説明に集中する

### 例

❌ **NG**: "[企業名] [部署名]向けのワークフローアプリケーション"
✅ **OK**: "ワークフローアプリケーション"

❌ **NG**: "This is a private project for [Company Name] [Division Name]."
✅ **OK**: "This is a private project."

---

## LLMモデル最新情報 (2025年10月時点)

### OpenAI GPT-5 (2025年8月リリース)

**公式情報**: https://openai.com/index/introducing-gpt-5/

**主要モデル**:
- `gpt-5`: フラッグシップモデル、最高性能
- `gpt-5-mini`: 高速・コスト効率重視
- `gpt-5-nano`: 超高速・低コスト

**特徴**:
- GPT-4oより45%少ない誤り
- AIME 2025で94.6%のスコア
- SWE-bench Verifiedで74.9%
- コーディング性能が大幅向上

**価格**: 従量課金制

---

### Anthropic Claude 4.5 (2025年9月・10月リリース)

**公式情報**:
- Sonnet 4.5: https://www.anthropic.com/news/claude-sonnet-4-5
- Haiku 4.5: https://www.anthropic.com/news/claude-haiku-4-5

**本アプリケーション対応モデル（Sonnet + Haiku）**:

#### Claude Sonnet 4.5 - `claude-sonnet-4-5-20250929` ⭐デフォルト
**リリース日**: 2025年9月29日

**主要な特徴**:
- **世界最高のコーディングモデル**
- **複雑なエージェント構築に最適**
- **Computer Use（コンピューター操作）に最強**
- 複数ステップタスクを30時間以上集中維持可能

**性能ベンチマーク**:
- SWE-bench Verified: 業界トップ
- OSWorld: 42.2% → 61.4% に向上
- 推論・数学能力が大幅向上

**価格**: $3/百万入力トークン、$15/百万出力トークン

---

#### Claude Haiku 4.5 - `claude-haiku-4-5`
**リリース日**: 2025年10月15日

**主要な特徴**:
- **超高速・低コスト**: Sonnet 4の2倍以上の速度、1/3のコスト
- **準フロンティア級のコーディング品質**
- Sonnet 4.5の90%の性能を4-5倍の速度で実現
- リアルタイム・低レイテンシアプリケーションに最適

**性能ベンチマーク**:
- SWE-bench Verified: 73.3%（世界トップクラス）
- Computer Useでは一部でSonnet 4を上回る性能

**価格**: $1/百万入力トークン、$5/百万出力トークン

**ユースケース**: Sonnet 4.5が並列サブタスクとしてHaiku 4.5を制御する複雑なマルチエージェントワークフロー

---

**その他の利用可能モデル（本アプリでは未対応）**:
- `claude-opus-4-20250514`: 最高性能モデル（2025年8月に4.1アップデート）
- `claude-3-5-haiku-20241022`: 前世代ハイクー

**共通の特徴**:
- AI Safety Level 2 (ASL-2) 分類
- Computer Use機能搭載
- Claude Code、API、Amazon Bedrock、Google Cloud Vertex AIで利用可能

---

### Google Gemini 2.0 / 2.5 (2024年12月〜2025年)

**🔴 重要**: Gemini 1.5モデルは段階的に廃止されています。
- **2025年5月27日**: Gemini 1.5 Pro 001, Flash 001 廃止完了
- **2025年9月24日**: Gemini 1.5 Pro 002, Flash 002 廃止予定
- **移行先**: Gemini 2.0 Flash または Gemini 2.5 Flash を使用してください

**公式情報**:
- API Documentation: https://ai.google.dev/gemini-api/docs
- Models List: https://ai.google.dev/gemini-api/docs/models
- Python SDK: https://googleapis.github.io/python-genai/
- GitHub: https://github.com/googleapis/python-genai

**利用可能なモデル (2025年10月時点)**:
- **`gemini-2.0-flash`**: 2025年1月30日リリース、デフォルトモデル（推奨）
- **`gemini-2.5-flash`**: 最新の安定版Flash、高速・大規模処理向け
- **`gemini-2.5-pro`**: 最も高度、思考機能搭載、複雑な推論タスク向け
- **`gemini-2.5-flash-lite`**: 速度・コスト効率重視

**特徴**:
- **無料枠が充実**: Flash 1,500回/日、Pro 100回/日
- Gemini 2.5は思考機能を持ち、応答前に推論を行う
- 1M トークンのコンテキストウィンドウ
- ネイティブツール使用対応

**Python SDK (google-genai)**:
- **最新SDK**: `google-genai` (2025年5月にGA) **← 必ずこれを使用**
- **旧SDK**: `google-generativeai` は2025年11月30日でサポート終了 **← 使用禁止**
- **インストール**: `pip install google-genai`
- **基本的な使い方**:
```python
from google import genai
from google.genai import types

client = genai.Client(api_key="YOUR_API_KEY")
response = client.models.generate_content(
    model="gemini-2.0-flash",
    contents="Explain how AI works",
    config=types.GenerateContentConfig(
        temperature=0.7,
        max_output_tokens=1000,
    )
)
print(response.text)
```

**レート制限**:
- Gemini 2.0 Flash: 15 RPM, 1500 RPD
- Gemini 2.5 Flash: 15 RPM, 1500 RPD
- Gemini 2.5 Pro: 5 RPM, 100 RPD

---

### デフォルトモデル設定 (.env)

```bash
# デフォルトプロバイダー（無料枠充実のGemini推奨）
DEFAULT_LLM_PROVIDER=gemini

# 各プロバイダーのデフォルトモデル
# Gemini: gemini-2.0-flash (安定版・推奨) または gemini-2.5-flash (最新)
DEFAULT_GEMINI_MODEL=gemini-2.0-flash

DEFAULT_OPENAI_MODEL=gpt-5

# Anthropic（Sonnet + Haiku のみ対応）
DEFAULT_ANTHROPIC_MODEL=claude-sonnet-4-5-20250929
# 利用可能: claude-sonnet-4-5-20250929, claude-haiku-4-5
```

**注意**: モデル名は必ず公式ドキュメントで確認すること。
- Gemini: https://ai.google.dev/gemini-api/docs/models
- OpenAI: https://platform.openai.com/docs/models
- Anthropic: https://docs.anthropic.com/en/docs/models-overview

---

**作成日**: 2025-10-14
**最終更新**: 2025-11-03
