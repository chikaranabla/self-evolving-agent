# Self-Evolving Agent with MCP Auto-Generation

日本語→英語翻訳タスクのプロンプトを自動最適化するSelf-Evolving Agentシステム。
必要に応じてMCP（Model Context Protocol）サーバーを自動生成・起動します。

## 特徴

- 🧬 **プロンプト進化**: 遺伝的アルゴリズムによるプロンプト最適化
- 🤖 **Gemini 2.0 Pro**: Google Gemini APIによる高品質な翻訳
- 🔧 **MCP自動生成**: 必要なツール（辞書検索、翻訳メモリ等）を自動で生成・起動
- 📊 **リアルタイム表示**: Richライブラリによる美しいCLI UI
- 💾 **履歴管理**: SQLiteによる実験履歴とMCP履歴の保存

## アーキテクチャ

```
┌─────────────────────────────────────────────────────┐
│              Main CLI Application                    │
└──────────────────┬──────────────────────────────────┘
                   │
        ┌──────────▼──────────┐
        │   Orchestrator      │
        │  (進化ループ管理)    │
        └─┬─────────┬─────────┘
          │         │
    ┌─────▼──┐  ┌──▼────────┐
    │ Worker │  │ Evaluator │
    │ Agent  │  │  Agent    │
    └────┬───┘  └─────┬─────┘
         │            │
         │       ┌────▼────────┐
         │       │  MCP        │
         │       │ Generator   │
         │       └────┬────────┘
         │            │
    ┌────▼────────────▼────┐
    │   MCP Manager         │
    │  (サーバー管理)        │
    └───────┬───────────────┘
            │
    ┌───────▼────────────┐
    │ MCP Servers        │
    │ (動的生成・起動)     │
    └────────────────────┘
```

## セットアップ

### 前提条件

- Python 3.10以上
- Google Gemini API キー

### インストール

1. **uvのインストール（推奨）**:
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
irm https://astral.sh/uv/install.ps1 | iex
```

2. **プロジェクトのセットアップ**:
```bash
# 仮想環境の作成
uv venv

# 仮想環境の有効化
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

# 依存パッケージのインストール
uv pip install -r requirements.txt
```

3. **環境変数の設定**:
```bash
# .envファイルの作成
cp .env.example .env

# .envファイルを編集してGemini API キーを設定
# GEMINI_API_KEY=your_api_key_here
```

### Gemini API キーの取得

1. [Google AI Studio](https://makersuite.google.com/app/apikey)にアクセス
2. "Get API Key"をクリック
3. 生成されたAPIキーを`.env`ファイルに設定

**重要**: `.env`ファイルの`GEMINI_API_KEY=your_api_key_here`を実際のAPIキーに置き換えてください。

### セットアップ確認

```bash
uv run python test_setup.py
```

すべてのチェックが✓ PASSとなることを確認してください。

## 使い方

### 基本的な実行

```bash
# uv環境で実行（推奨）
uv run python main.py

# または、仮想環境を有効化してから実行
# Windows
.venv\Scripts\activate
python main.py

# macOS/Linux
source .venv/bin/activate
python main.py
```

実行すると、以下の入力を求められます：
1. 翻訳する日本語テキスト
2. 世代数（デフォルト: 10）

### 実行例

```
╔══════════════════════════════════════════════════════════╗
║     Self-Evolving Agent with MCP Auto-Generation        ║
║              日本語→英語翻訳 プロンプト最適化                 ║
╚══════════════════════════════════════════════════════════╝

翻訳する日本語テキスト: 人工知能は急速に進化しています。
世代数 (デフォルト: 10): 

Generation 1/10 │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 10%

...

🔧 MCP Server Generation
  Name: dictionary_lookup
  Description: 固有名詞・専門用語の辞書検索機能
  Generating code...
  ✓ Validation passed: dictionary_lookup
  ✓ MCP Server Started: dictionary_lookup

...

Best Prompt: "Translate the following Japanese text to English naturally:"
Best Translation: "Artificial intelligence is rapidly evolving."
Score: 0.89
```

## MCPサーバー

システムは必要に応じて以下のようなMCPサーバーを自動生成します：

1. **dictionary_lookup**: 英単語の辞書検索、類義語取得
2. **translation_memory**: 過去の翻訳例の検索
3. **grammar_checker**: 英語文法チェック

生成されたMCPサーバーは`mcp/generated/`ディレクトリに保存されます。

## プロジェクト構造

```
self-evolving-agent/
├── main.py                 # CLIエントリーポイント
├── orchestrator.py         # 進化ループ管理
├── config.py              # 設定管理
├── database.py            # SQLiteデータベース
├── agents/                # エージェント群
│   ├── gemini_provider.py # Gemini API連携
│   ├── worker_agent.py    # 翻訳実行
│   ├── evaluator_agent.py # 翻訳評価
│   └── prompt_manager_agent.py # プロンプト進化
├── mcp/                   # MCP関連
│   ├── mcp_client.py      # MCPクライアント
│   ├── mcp_manager.py     # サーバー管理
│   ├── mcp_generator.py   # コード生成
│   ├── mcp_validator.py   # 安全性検証
│   ├── templates/         # MCPテンプレート
│   └── generated/         # 生成されたMCPサーバー
└── utils/                 # ユーティリティ
    ├── logger.py          # ロギング
    └── display.py         # CLI表示
```

## 設定

`.env`ファイルで以下の設定をカスタマイズできます：

```env
# Gemini API
GEMINI_API_KEY=your_api_key_here

# ログレベル
LOG_LEVEL=INFO

# 進化パラメータ
MAX_GENERATIONS=10        # 最大世代数
POPULATION_SIZE=6         # プロンプト集団のサイズ

# MCPサーバー設定
MCP_PORT_START=8000      # ポート範囲開始
MCP_PORT_END=8100        # ポート範囲終了
```

## データベース

実験履歴は`evolution.db`（SQLite）に保存されます：

- `prompts`: プロンプトのバージョン管理
- `runs`: 実行履歴
- `evaluations`: 評価スコア
- `best_prompts`: 世代ごとのベストプロンプト
- `mcp_servers`: 生成されたMCPサーバー情報
- `mcp_calls`: MCPサーバー呼び出しログ

## トラブルシューティング

### Gemini APIエラー

```
Error: GEMINI_API_KEY is required
```

→ `.env`ファイルにAPIキーを設定してください。

### MCPサーバー起動失敗

```
Failed to start MCP server: dictionary_lookup
```

→ `mcp`パッケージがインストールされているか確認：
```bash
uv pip install mcp>=1.2.0
```

### ポート競合

```
MCP server port already in use
```

→ `.env`ファイルの`MCP_PORT_START`と`MCP_PORT_END`を変更してください。

## 開発

### テストの追加

```bash
# テストディレクトリを作成（任意）
mkdir tests
```

### ログの確認

ログは標準出力とファイル（設定による）に出力されます。
MCPサーバーのログは各サーバーのstderrに出力されます。

## ライセンス

このプロジェクトはMITライセンスの下で公開されています。

## 参考資料

- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
- [Google Gemini API](https://ai.google.dev/)
- [FastMCP Documentation](https://github.com/jlowin/fastmcp)

## 貢献

Issue や Pull Request を歓迎します！

## 謝辞

- Google Gemini API
- Model Context Protocol (MCP)
- FastMCP
- Rich CLI library
