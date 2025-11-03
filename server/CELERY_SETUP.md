# Celeryワーカーセットアップガイド

## 概要

ワークフローの非同期実行にはCeleryワーカーの起動が必要です。
このドキュメントでは、Celeryワーカーの起動方法とトラブルシューティングを説明します。

## なぜCeleryが必要か

ワークフローの実行には時間がかかる可能性があります（PDF処理、LLM API呼び出し等）。
そのため、以下のような仕組みになっています：

1. **ユーザーがワークフローを実行** (`POST /workflows/{id}/run`)
2. **APIは即座に実行IDを返却** (status: `pending`)
3. **バックグラウンドでCeleryワーカーが実際の処理を実行**
4. **ユーザーは実行IDでステータスを確認** (`GET /workflows/{id}/executions/{exec_id}`)

**Celeryワーカーが起動していない場合、ワークフローは`pending`のまま処理されません。**

## 前提条件

### 1. Redisのインストールと起動

CeleryはタスクキューとしてRedisを使用します。

#### Dockerを使用する場合（推奨）

```bash
# docker-compose.ymlに定義されている場合
docker-compose up -d redis

# または単独でRedisコンテナを起動
docker run -d -p 6379:6379 redis:7-alpine
```

#### Windows（WSL不使用）の場合

Windowsネイティブでは、以下のいずれかの方法でRedisを起動:

1. **Memurai**（Redisの互換実装）:
   - https://www.memurai.com/ からダウンロード・インストール

2. **WSL2でRedisを起動**:
   ```bash
   # WSL2内で
   sudo apt update
   sudo apt install redis-server
   sudo service redis-server start
   ```

#### Redisの動作確認

```bash
# Redisが起動しているか確認
redis-cli ping
# 結果: PONG
```

### 2. 環境変数の設定

`.env`ファイルでRedisのURLを設定:

```bash
REDIS_URL=redis://localhost:6379/0
```

Docker環境の場合:
```bash
REDIS_URL=redis://redis:6379/0
```

## Celeryワーカーの起動方法

### 開発環境（Windowsローカル）

#### ターミナル1: FastAPI起動

```bash
cd server
./venv/Scripts/uvicorn.exe main:app --reload --host 0.0.0.0 --port 8000
```

#### ターミナル2: Celeryワーカー起動

```bash
cd server
./venv/Scripts/celery.exe -A tasks worker --loglevel=info --pool=solo
```

**注意**: Windowsでは`--pool=solo`が必要です。Linux/Macでは不要。

#### ターミナル3（オプション）: Celery Flower（監視UI）

```bash
cd server
./venv/Scripts/celery.exe -A tasks flower --port=5555
```

ブラウザで http://localhost:5555 にアクセスすると、タスクの実行状況を確認できます。

### 本番環境（Docker）

`docker-compose.yml`に以下が定義されている場合:

```bash
# すべてのサービスを起動
docker-compose up -d

# または個別に起動
docker-compose up -d redis
docker-compose up -d api
docker-compose up -d celery_worker
docker-compose up -d celery_flower  # オプション
```

## 動作確認

### 1. Celeryワーカーが起動しているか確認

ターミナルに以下のようなログが表示されていればOK:

```
[2025-10-18 19:00:00,000: INFO/MainProcess] Connected to redis://localhost:6379/0
[2025-10-18 19:00:00,001: INFO/MainProcess] mingle: searching for neighbors
[2025-10-18 19:00:01,020: INFO/MainProcess] mingle: all alone
[2025-10-18 19:00:01,033: INFO/MainProcess] celery@hostname ready.
```

### 2. ワークフローを実行してテスト

```bash
# 1. ワークフローを作成
curl -X POST http://localhost:8000/workflows \
  -H "Content-Type: application/json" \
  -d '{"name":"Test Workflow"}'

# レスポンス例: {"id":"abc-123","name":"Test Workflow"}

# 2. PDFをアップロード
curl -X POST http://localhost:8000/workflows/abc-123/files \
  -F "file=@test.pdf"

# レスポンス例: {"file_id":"def-456","file_path":"/uploads/...","..."}

# 3. ノードを追加
curl -X POST http://localhost:8000/workflows/abc-123/nodes \
  -H "Content-Type: application/json" \
  -d '{
    "node_type":"extract_text",
    "config":{"file_path":"/uploads/..."}
  }'

# 4. ワークフローを実行
curl -X POST http://localhost:8000/workflows/abc-123/run

# レスポンス例: {"execution_id":"ghi-789","status":"pending","..."}

# 5. ステータスを確認（数秒待ってから）
curl http://localhost:8000/workflows/abc-123/executions/ghi-789

# レスポンス例: {"id":"ghi-789","status":"completed","output_data":{...},"..."}
```

### 3. Celeryワーカーのログを確認

ワーカーのターミナルに以下のようなログが表示されればタスクが実行されています:

```
[2025-10-18 19:05:00,000: INFO/MainProcess] Task tasks.execute_workflow_task[abc-123] received
[2025-10-18 19:05:01,500: INFO/ForkPoolWorker-1] Task tasks.execute_workflow_task[abc-123] succeeded in 1.5s
```

## トラブルシューティング

### ワークフローが`pending`のまま変わらない

**原因**: Celeryワーカーが起動していない、またはRedisに接続できていない

**解決方法**:
1. Redisが起動しているか確認: `redis-cli ping`
2. Celeryワーカーを起動: `celery -A tasks worker --loglevel=info --pool=solo`
3. 環境変数`REDIS_URL`が正しく設定されているか確認

### `WinError [Errno 10061]` または `Connection refused`

**原因**: Redisが起動していない

**解決方法**:
```bash
# Dockerの場合
docker-compose up -d redis

# WSL2の場合
sudo service redis-server start
```

### `kombu.exceptions.OperationalError`

**原因**: Redisへの接続設定が間違っている

**解決方法**:
1. `.env`ファイルの`REDIS_URL`を確認
2. Docker環境の場合は`redis://redis:6379/0`
3. ローカル環境の場合は`redis://localhost:6379/0`

### Windowsで`AssertionError: daemonic processes are not allowed to have children`

**原因**: Windowsでマルチプロセスプールが使用できない

**解決方法**:
```bash
# --pool=solo を追加
celery -A tasks worker --loglevel=info --pool=solo
```

### タスクが実行されるが失敗する

**原因**: ビジネスロジックのエラー（ファイルが存在しない、APIキーが無効等）

**解決方法**:
1. Celeryワーカーのログを確認してエラーメッセージを確認
2. 実行履歴APIでエラーメッセージを確認:
   ```bash
   curl http://localhost:8000/workflows/{wf_id}/executions/{exec_id}
   ```
3. `error_message`フィールドを確認

### LLM APIキーが設定されていない

**エラー**: `GEMINI_API_KEY is not set` または `OPENAI_API_KEY is not set`

**解決方法**:
`.env`ファイルに必要なAPIキーを設定:

```bash
# Google Gemini（推奨: 無料枠あり）
GEMINI_API_KEY=your-gemini-api-key-here

# OpenAI（オプション）
OPENAI_API_KEY=your-openai-api-key-here
```

### PDFファイルが見つからない

**エラー**: `File not found: /uploads/...`

**原因**: アップロードディレクトリのパスが間違っている

**解決方法**:
1. `.env`ファイルの`UPLOAD_DIR`を確認
2. ディレクトリが存在し、書き込み権限があるか確認
3. Docker環境の場合はボリュームマウントが正しいか確認

## 本番環境でのベストプラクティス

### 1. 複数のワーカーを起動

```bash
# ワーカー数を指定（CPUコア数に応じて）
celery -A tasks worker --loglevel=info --concurrency=4
```

### 2. プロセス管理ツールを使用

**Supervisor**を使用してワーカーを自動起動・監視:

```ini
[program:celery_worker]
command=/path/to/venv/bin/celery -A tasks worker --loglevel=info
directory=/path/to/server
user=www-data
autostart=true
autorestart=true
stdout_logfile=/var/log/celery/worker.log
stderr_logfile=/var/log/celery/worker_err.log
```

### 3. Celery Beatでスケジュールタスクを実行（将来の拡張）

定期的なタスク（クリーンアップ等）を実行する場合:

```bash
celery -A tasks beat --loglevel=info
```

### 4. モニタリング

Flower UIで実行中のタスクを監視:

```bash
celery -A tasks flower --port=5555
```

http://localhost:5555 で確認

## まとめ

**Celeryワーカーが起動していない場合、ワークフローは実行されません。**

必ず以下を確認してください:
1. ✅ Redisが起動している
2. ✅ 環境変数`REDIS_URL`が正しく設定されている
3. ✅ Celeryワーカーが起動している
4. ✅ LLM APIキーが設定されている（Generative AIノードを使用する場合）

開発環境では以下の3つのターミナルを起動:
1. FastAPI (`uvicorn main:app --reload`)
2. Celeryワーカー (`celery -A tasks worker --loglevel=info --pool=solo`)
3. Celery Flower（オプション）(`celery -A tasks flower`)

本番環境ではDockerで全てのサービスを起動:
```bash
docker-compose up -d
```
