# VSCode セットアップガイド

## Pylance「Import could not be resolved」エラーの解決方法

### 問題

VSCodeでPythonファイルを開くと、以下のようなエラーが表示される：
```
Import "pytest" could not be resolved
Import "domain" could not be resolved
```

### 原因

VSCodeが正しいPython環境（venv）を認識していないため、インストールされているパッケージを見つけられない。

### 解決方法

## 方法1: コマンドパレットからPython環境を選択（推奨）

1. **VSCodeでserverディレクトリを開く**
   - `File` → `Open Folder` → `LayerX/source/server`を選択

2. **コマンドパレットを開く**
   - Windows/Linux: `Ctrl + Shift + P`
   - Mac: `Cmd + Shift + P`

3. **「Python: Select Interpreter」を検索して選択**

4. **venv環境を選択**
   - `./venv/Scripts/python.exe` (Windows)
   - `./venv/bin/python` (Linux/Mac)

   リストに表示されない場合は、「Enter interpreter path...」を選択して手動でパスを入力：
   ```
   C:\Users\white\Documents\Workspace\LayerX\source\server\venv\Scripts\python.exe
   ```

5. **VSCodeを再起動**
   - `Ctrl + Shift + P` → 「Developer: Reload Window」

## 方法2: .vscode/settings.jsonを確認（自動設定済み）

既に`.vscode/settings.json`が作成されているので、以下の設定が含まれているか確認してください：

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/venv/Scripts/python.exe",
  "python.analysis.extraPaths": [
    "${workspaceFolder}",
    "${workspaceFolder}/venv/Lib/site-packages"
  ]
}
```

## 方法3: VSCodeのステータスバーで確認

1. **VSCodeの右下を確認**

   Pythonバージョンが表示されているエリアをクリック：
   ```
   🐍 Python 3.12.8 ('venv': venv)
   ```

2. **正しい環境が選択されているか確認**

   `('venv': venv)`と表示されていればOK。

   表示されていない場合は、クリックして環境を選択。

## 確認方法

### 1. インポートエラーが消えたか確認

以下のファイルを開いて、赤い波線が消えているか確認：
- `tests/test_llm_strategies.py`
- `tests/unit/test_entities.py`
- `domain/entities.py`

### 2. インテリセンスが動作するか確認

Pythonファイルで以下を入力してみる：
```python
import pytest

pytest.  # ← ここで候補が表示されればOK
```

### 3. テストを実行できるか確認

VSCodeのテストエクスプローラーでテストが表示されるか確認：
1. 左サイドバーの「Testing」アイコンをクリック
2. テスト一覧が表示されればOK
3. テストを右クリック → 「Run Test」で実行可能

## トラブルシューティング

### エラーが消えない場合

#### 解決策1: Python拡張機能を再読み込み

```
Ctrl + Shift + P → "Developer: Reload Window"
```

#### 解決策2: Pylanceを再起動

```
Ctrl + Shift + P → "Pylance: Restart Server"
```

#### 解決策3: VSCodeを完全に再起動

VSCodeを閉じて再度開く。

#### 解決策4: Python拡張機能を再インストール

1. 拡張機能タブを開く（`Ctrl + Shift + X`）
2. "Python"を検索
3. 「Microsoft Python」を無効化 → 再度有効化

### venv環境が見つからない場合

#### venv環境を再作成

```bash
cd server

# 既存のvenvを削除
rmdir /s venv  # Windows
rm -rf venv    # Linux/Mac

# venvを再作成
py -m venv venv  # Windows
python3 -m venv venv  # Linux/Mac

# 依存関係を再インストール
./venv/Scripts/pip.exe install -r requirements.txt -r requirements-dev.txt  # Windows
./venv/bin/pip install -r requirements.txt -r requirements-dev.txt  # Linux/Mac
```

### パスが正しくない場合

#### pyrightconfig.jsonを確認

`server/pyrightconfig.json`が以下の内容になっているか確認：

```json
{
  "venvPath": ".",
  "venv": "venv",
  "pythonVersion": "3.12",
  "extraPaths": [
    ".",
    "./venv/Lib/site-packages"
  ]
}
```

## VSCodeの推奨拡張機能

以下の拡張機能をインストールすることを推奨：

1. **Python** (ms-python.python) - 必須
2. **Pylance** (ms-python.vscode-pylance) - 必須
3. **Black Formatter** (ms-python.black-formatter) - コードフォーマット
4. **autoDocstring** (njpwerner.autodocstring) - ドキュメント生成
5. **Python Test Explorer** (littlefoxteam.vscode-python-test-adapter) - テストUI

インストール方法：
```
Ctrl + Shift + X → 拡張機能名を検索 → Install
```

## テストの実行方法（VSCode）

### 方法1: テストエクスプローラーを使用

1. 左サイドバーの「Testing」アイコンをクリック
2. テストツリーが表示される
3. テストを右クリック → 「Run Test」または「Debug Test」

### 方法2: コードレンズを使用

テスト関数の上に表示される「Run Test」リンクをクリック：
```python
def test_example():  # ← 上に「Run Test | Debug Test」が表示される
    assert True
```

### 方法3: ターミナルから実行

```bash
# すべてのテストを実行
./venv/Scripts/pytest.exe tests/ -v

# 特定のファイルのみ
./venv/Scripts/pytest.exe tests/unit/test_entities.py -v

# 特定のテストのみ
./venv/Scripts/pytest.exe tests/unit/test_entities.py::TestNode::test_validate_config_extract_text_valid -v
```

## デバッグ設定

`.vscode/launch.json`を作成してデバッグを設定：

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Current File",
      "type": "debugpy",
      "request": "launch",
      "program": "${file}",
      "console": "integratedTerminal",
      "justMyCode": false
    },
    {
      "name": "Python: FastAPI",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "main:app",
        "--reload",
        "--host", "0.0.0.0",
        "--port", "8000"
      ],
      "jinja": true,
      "justMyCode": false
    },
    {
      "name": "Python: Pytest Current File",
      "type": "debugpy",
      "request": "launch",
      "module": "pytest",
      "args": [
        "${file}",
        "-v"
      ],
      "console": "integratedTerminal",
      "justMyCode": false
    }
  ]
}
```

## まとめ

エラーを解決するには：

1. ✅ VSCodeで正しいPython環境（venv）を選択
2. ✅ `.vscode/settings.json`が正しく設定されているか確認
3. ✅ VSCodeを再起動
4. ✅ テストが実行できることを確認

これで「Import could not be resolved」エラーが解決され、快適にPython開発ができるようになります。
