# Dialogic Reading (Backend API) (English)

The backend is a FastAPI project which handles acquisition of children stories, speech-to-text (STT) transcription of the user's response, PEER/CROWD prompt generation, 
voice cloning and text-to-speech (TTS) generation, data analysis of statistics of user's response and expression generation. It also uses PostgreSQL to store session data which is used to aggregate response statistics to track improvements over time.

## Tech Stack
- **Framework:** FastAPI
- **Database:** PostgreSQL, SQLAlchemy
- **Voice Cloning & TTS:** Qwen3-TTS
- **Response Analysis:** spaCy, Silero VAD

## Prerequisites
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)**: Package and environment manager
- **[ffmpeg-shared 9.1+](./docs/installing-ffmpeg-shared.md)**: command-line tool and multimedia framework for audio and video files
- **[rubberband-cli](./docs/installing-rubberband-cli.md)**: command-line tool built on Rubber Band Library for audio speed/tempo adjustment
- **PostgreSQL 18+:** Database Management System
- **Python 3.11:** Handled by **uv** if not already installed
- **git:** Version Control System

## Getting Started

### 1. Install and Sync Dependencies

#### Main Project Environment (`.venv`)
Install the main application dependencies:
```bash
uv venv
uv sync
```

#### Worker Environment (`qwen-tts-worker`)
Create an isolated virtual environment inside `environments/` containing strictly the `qwen-tts-worker` dependency group:

- **Windows (Command Prompt / `cmd.exe`):**
  ```cmd
  uv venv environments/qwen-tts-worker
  set "UV_PROJECT_ENVIRONMENT=environments/qwen-tts-worker" && uv sync --only-group qwen-tts-worker
  ```
  *(Optional: Run `set UV_PROJECT_ENVIRONMENT=` afterward to clear the variable from your current terminal session.)*

- **Windows (PowerShell):**
  ```powershell
  uv venv environments/qwen-tts-worker
  \$env:UV_PROJECT_ENVIRONMENT="environments/qwen-tts-worker"; uv sync --only-group qwen-tts-worker
  ```

- **macOS / Linux:**
  ```bash
  uv venv environments/qwen-tts-worker
  UV_PROJECT_ENVIRONMENT=environments/qwen-tts-worker uv sync --only-group qwen-tts-worker
  ```

### 2. Configure Environment Variables
Copy the example environment file and update the values accordingly (loaded via `python-dotenv`):
```bash
cp .env.example .env
```

| Variable | Required | Description | Example Value |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | Yes | Connection string for PostgreSQL | `postgresql+psycopg2://[username]:[password]@[host]:[port]/[database_name]` |
| `QWEN_TTS_WORKER_PYTHON` | Yes | Path to the `qwen-tts-worker` Python executable | `environments/qwen-tts-worker/Scripts/python.exe` *(Windows)*<br>`environments/qwen-tts-worker/bin/python` *(macOS / Linux)* |

> **Tip:** Use forward slashes (`/`) and omit quotes around paths unless they contain spaces or `#`.

### 3. Run Database Migrations
```bash
uv run alembic upgrade head
```

### 4. Run Development Server
```bash
uv run fastapi dev
```

*(Optional)* To test or run the `qwen-tts-worker` manually using its dedicated environment:
- **Windows:** `environments\qwen-tts-worker\Scripts\python.exe path\to\worker.py`
- **macOS / Linux:** `environments/qwen-tts-worker/bin/python path/to/worker.py`

## Maintaining Worker Dependencies
`uv` resolves all dependencies across `pyproject.toml` into a single `uv.lock` file.

- **Worker-to-worker conflicts:** If two worker groups require incompatible versions of the same package, declare them under `[tool.uv] conflicts` in `pyproject.toml`:
  ```toml
  [tool.uv]
  conflicts = [
      [
          { group = "qwen-tts-worker" },
          { group = "other-worker" },
      ],
  ]
  ```
- **Main-vs-worker conflicts:** `[tool.uv] conflicts` cannot target base `[project] dependencies`. If a worker clashes with the main application, move the conflicting base packages into their own group (e.g., `main` under `[dependency-groups]`), declare a conflict between `main` and the worker group, and sync `.venv` with `uv sync --only-group main`.
- **Locking changes:** After updating `pyproject.toml`, run `uv lock` and commit both files.

## Architecture & Folder Structure

This project follows a **layered architecture**.

### Directory Layout
```text
├── src/
│   ├── core/           # App configuration and security
│   ├── db/             # Database session and metadata
│   ├── internal/       # Contains internal, non-public endpoints
│   ├── models/         # SQLAlchemy / ORM database models
│   ├── repositories/   # Contains database queries and CRUD operations 
│   ├── routers/        # Handles API endpoints
│   ├── schemas/        # Pydantic models for request/response validation
│   ├── services/       # Contains business logic separate from API routes
│   ├── dependencies.py # Contains shared dependencies like database sessions
│   └── main.py         # FastAPI application entry point
├── tests/              # Pytest unit and integration tests
├── alembic/            # Database migration scripts
├── .env.example        # Template for required environment variables
├── pyproject.toml      # Project dependencies and tool configurations
└── uv.lock             # Exact locked dependency versions
```
[[project structure reference](https://dev.to/mohammad222pr/structuring-a-fastapi-project-best-practices-53l6)]

### External Services & Integrations
- **PostgreSQL:** Relational Database

## API Documentation

### Authentication
Not yet implemented.

### API Endpoints

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/vc_tts/generate-speech` | No | Generates speech using TTS and provides a file response |
| `POST` | `/vc_tts/generate-speech-stream` | No | Generate speech using TTS and provides a wav byte stream|
| `GET`  | `/data-analysis/sessions/{session_id}/aggregate` | No | Retrieves and aggregates the statistics from responses within a session | 
| `GET`  | `/data-analysis/sessions/aggregates/individual` | No | Retrieves and aggregates the statistics separately for multiple individual sessions from a filter |
| `GET`  | `/data-analysis/sessions/aggregates/grouped` | No | Retrieves and aggregates the statistics together for multiple sessions from a filter |
| `GET`  | `/sessions/{session_id}` | No | Retrieves session core data | 
| `POST`  | `/sessions/start-session` | No | Creates a new session in the database with no end time |
| `POST`  | `/sessions/{session_id}/end` | No | Ends a session by setting end time for session in database |
| `DELETE`  | `/sessions/{session_id}` | No | Deletes session | 
| `GET`  | `/sessions/{session_id}/responses/{response_id}` | No | Retrieves response data | 
| `POST`  | `/sessions/{session_id}/responses` | No | Creates a new response row using an audio file, columns are calculated from the audio file |  
| `DELETE`  | `/sessions/{session_id}/responses/{response_id}` | No | Deletes response from session | 

## Testing

This project uses **pytest** for unit testing.

# ダイアロジック・リーディング（バックエンドAPI）(日本語)

バックエンドはFastAPIプロジェクトであり、児童向けストーリーの取得、ユーザーの応答の音声文字変換（STT）、PEER/CROWDプロンプトの生成、
ボイスクローニングおよびテキスト読み上げ（TTS）の生成、ユーザーの応答統計データの分析、および表現の生成を処理します。また、PostgreSQL を使用してセッションデータを保存しており、このデータをもとに応答統計を集計し、経時的な改善状況を追跡しています。

## 技術スタック
- **フレームワーク:** FastAPI
- **データベース:** PostgreSQL、SQLAlchemy
- **音声クローン・TTS:** Qwen3-TTS
- **応答分析:** spaCy、Silero VAD

## 前提条件
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)**: パッケージおよび環境マネージャー
- **[ffmpeg-shared 9.1+](./docs/installing-ffmpeg-shared.md)**: 音声・動画ファイル用のコマンドラインツールおよびマルチメディアフレームワーク
- **[rubberband-cli](./docs/installing-rubberband-cli.md)**: 音声の速度・テンポ調整のための Rubber Band Library を基盤としたコマンドラインツール
- **PostgreSQL 18+:** データベース管理システム
- **Python 3.11:** まだインストールされていない場合は、**uv** によって処理されます
- **git:** バージョン管理システム

## はじめに

### 1. 依存関係のインストールと同期

#### メインプロジェクト環境 (`.venv`)
メインアプリケーションの依存関係をインストールします：
```bash
uv venv
uv sync
```

#### ワーカー環境 (`qwen-tts-worker`)
`environments/` ディレクトリ内に、`qwen-tts-worker` 依存関係グループのみを含む独立した仮想環境を作成します:

- **Windows (コマンドプロンプト / `cmd.exe`):**
  ```cmd
  uv venv environments/qwen-tts-worker
  set "UV_PROJECT_ENVIRONMENT=environments/qwen-tts-worker" && uv sync --only-group qwen-tts-worker
  ```
  *(オプション: その後、`set UV_PROJECT_ENVIRONMENT=` を実行して、現在のターミナルセッションから変数をクリアしてください。)*

- **Windows (PowerShell):**
  ```powershell
  uv venv environments/qwen-tts-worker
  \$env:UV_PROJECT_ENVIRONMENT="environments/qwen-tts-worker"; uv sync --only-group qwen-tts-worker
  ```

- **macOS / Linux:**
  ```bash
  uv venv environments/qwen-tts-worker
  UV_PROJECT_ENVIRONMENT=environments/qwen-tts-worker uv sync --only-group qwen-tts-worker
  ```

### 2. 環境変数の設定
サンプル環境ファイルをコピーし、必要に応じて値を更新してください（`python-dotenv` 経由で読み込まれます）：
```bash
cp .env.example .env
```

| 変数 | 必須 | 説明 | 値の例 |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | はい | PostgreSQL の接続文字列 | `postgresql+psycopg2://[username]:[password]@[host]:[port]/[database_name]` |
| `QWEN_TTS_WORKER_PYTHON` | 必須 | `qwen-tts-worker` Python 実行ファイルへのパス | `environments/qwen-tts-worker/Scripts/python.exe` *(Windows)*<br>`environments/qwen-tts-worker/bin/python` *(macOS / Linux)* |

> **ヒント:** パスにはスラッシュ (`/`) を使用し、スペースや `#` が含まれていない限り、引用符は省略してください。

### 3. データベースのマイグレーションを実行する
```bash
uv run alembic upgrade head
```

### 4. 開発サーバーを起動する
```bash
uv run fastapi dev
```

*(オプション)* 専用の環境を使用して `qwen-tts-worker` を手動でテストまたは実行するには：
- **Windows:** `environments\qwen-tts-worker\Scripts\python.exe path\to\worker.py`
- **macOS / Linux:** `environments/qwen-tts-worker/bin/python path/to/worker.py`

## ワーカーの依存関係の管理
`uv` は、`pyproject.toml` 内のすべての依存関係を単一の `uv.lock` ファイルに解決します。

- **ワーカー間の競合:** 2つのワーカグループが、同じパッケージの互換性のないバージョンを必要とする場合は、`pyproject.toml` の `[tool.uv] conflicts` セクションでそれらを宣言してください:
  ```toml
  [tool.uv]
  conflicts = [
      [
          { group = "qwen-tts-worker" },
          { group = "other-worker" },
      ],
  ]
  ```
- **メインアプリケーションとワーカー間の競合:** `[tool.uv] conflicts` では、ベースとなる `[project] dependencies` を対象にすることはできません。ワーカーがメインアプリケーションと競合する場合は、競合するベースパッケージを独自のグループ（例：`[dependency-groups]` 内の `main`）に移動し、`main` とワーカーグループ間の競合を宣言した上で、`uv sync --only-group main` を実行して `.venv` を同期させてください。
- **変更のロック:** `pyproject.toml` を更新した後、`uv lock` を実行し、両方のファイルをコミットしてください。

## アーキテクチャとフォルダ構成

このプロジェクトは**階層型アーキテクチャ**を採用しています。

### ディレクトリ構成
```text
├── src/
│   ├── core/           # アプリの設定とセキュリティ
│   ├── db/             # データベースのセッションとメタデータ
│   ├── internal/       # 内部用（非公開）エンドポイントを含む
│   ├── models/         # SQLAlchemy / ORM データベースモデル
│   ├── repositories/   # データベースクエリおよびCRUD操作
│   ├── routers/        # API エンドポイントを処理
│   ├── schemas/        # リクエスト／レスポンスの検証用 Pydantic モデル
│   ├── services/       # API ルートとは独立したビジネスロジックを含む
│   ├── dependencies.py # データベースセッションなどの共有依存関係を含む
│   └── main.py         # FastAPI アプリケーションのエントリポイント
├── tests/              # Pytest によるユニットテストおよび統合テスト
├── alembic/            # データベースのマイグレーションスクリプト
├── .env.example        # 必要な環境変数のテンプレート
├── pyproject.toml      # プロジェクトの依存関係とツールの設定
└── uv.lock             # ロックされた依存関係の正確なバージョン
```
[[プロジェクト構造のリファレンス](https://dev.to/mohammad222pr/structuring-a-fastapi-project-best-practices-53l6)]

### 外部サービスと連携
- **PostgreSQL:** リレーショナルデータベース

## API ドキュメント

### 認証
まだ実装されていません。

### API エンドポイント

| メソッド | エンドポイント | 認証 | 説明 |
| :--- | :--- | :--- | :--- |
| `POST` | `/vc_tts/generate-speech` | なし | TTS を使用して音声を生成し、ファイル形式のレスポンスを返す |
| `POST` | `/vc_tts/generate-speech-stream` | なし | TTS を使用して音声を生成し、wav バイトストリームを返す |
| `GET`  | `/data-analysis/sessions/{session_id}/aggregate` | なし | セッション内のレスポンスから統計情報を取得し、集計する |
| `GET`  | `/data-analysis/sessions/aggregates/individual` | なし | フィルタで指定された複数の個別のセッションについて、統計情報を個別に取得・集計します |
| `GET`  | `/data-analysis/sessions/aggregates/grouped` | なし | フィルタで指定された複数のセッションについて、統計情報をまとめて取得・集計します |
| `GET`  | `/sessions/{session_id}` | なし | セッションのコアデータを取得します |
| `POST`  | `/sessions/start-session` | なし | 終了時刻を指定せずに、データベースに新しいセッションを作成します |
| `POST`  | `/sessions/{session_id}/end` | なし | データベース内のセッションに終了時刻を設定してセッションを終了します |
| `DELETE`  | `/sessions/{session_id}` | なし | セッションを削除します |
| `GET`  | `/sessions/{session_id}/responses/{response_id}` | なし | レスポンスデータを取得します |
| `POST`  | `/sessions/{session_id}/responses` | なし | 音声ファイルを使用して新しいレスポンス行を作成します。列は音声ファイルから計算されます |
| `DELETE`  | `/sessions/{session_id}/responses/{response_id}` | なし | セッションからレスポンスを削除します |

## テスト

このプロジェクトでは、単体テストに **pytest** を使用しています。

DeepL.com（無料版）で翻訳しました。