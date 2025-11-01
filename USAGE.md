# 使用ガイド

## クイックスタート

### 1. セットアップ確認

```bash
python test_setup.py
```

すべてのチェックが通ることを確認してください。

### 2. 基本的な使用

```bash
python main.py
```

### 3. 入力例

**翻訳する日本語テキスト**: 
```
人工知能は急速に進化しています。
```

**世代数**: 
```
10
```

## 動作の流れ

### Phase 1: 初期世代（Generation 1-3）

システムは6つの異なるプロンプトバリエーションで翻訳を実行します：

```
Generation 1/10 │ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 10%

Translation Results
┌────┬──────────┬──────────────────────────────────────┬──────────────────────────────────────┐
│ ID │ Score    │ Prompt Preview                       │ Translation Preview                   │
├────┼──────────┼──────────────────────────────────────┼──────────────────────────────────────┤
│ ★ 0│ 0.8234   │ Translate the following Japanese ... │ Artificial intelligence is rapidly ...│
│   1│ 0.7891   │ 日本語を英語に翻訳してください：...      │ AI is evolving quickly.              │
│   2│ 0.7654   │ Please provide a natural English ... │ The artificial intelligence evolves...│
└────┴──────────┴──────────────────────────────────────┴──────────────────────────────────────┘
```

### Phase 2: 進化（Generation 4-7）

上位3つのプロンプトが保持され、変異により新しいバリエーションが生成されます：

**変異の種類**:
- **スタイル変異**: 丁寧語 ⇄ 簡潔語
- **フォーマット変異**: プロンプトの構造変更
- **命令語変異**: 「翻訳」→「変換」等
- **パラメータ変異**: temperature, max_tokens調整
- **例示追加**: 具体例の挿入

### Phase 3: MCP生成（条件が満たされた場合）

システムが翻訳品質の問題パターンを検出すると、MCPサーバーを自動生成します：

```
🔧 MCP Server Generation
  Name: dictionary_lookup
  Description: 固有名詞・専門用語の辞書検索機能
  Generating code...
  ✓ Validation passed: dictionary_lookup
  ✓ MCP Server Started: dictionary_lookup

Active MCP Servers
┌─────────────────────────────────────┐
│ 🟢 dictionary_lookup (2 tools)      │
└─────────────────────────────────────┘
```

### Phase 4: MCP活用（Generation 8-10）

MCPサーバーが利用可能になると、翻訳時にツールを参照できます：

```python
# Workerが利用可能なツールをGeminiに伝える
"""
日本語を英語に翻訳してください：人工知能は急速に進化しています。

【利用可能なツール】
  - dictionary_lookup.lookup_word: 英単語の意味を検索
  - dictionary_lookup.get_synonyms: 類義語を取得

※ ツールを使用する場合は、以下の形式で指示してください:
TOOL_CALL: server_name.tool_name(argument="value")
"""
```

## 評価基準

### ルールベース評価（デフォルト）

以下の基準で自動評価されます：

1. **英語文字比率** (30%): 出力が英語で書かれているか
2. **長さの適切性** (20%): 原文と翻訳の長さ比（1.5-2.5倍が理想）
3. **句読点** (10%): 適切な句読点が使用されているか
4. **日本語の混入** (20%): 翻訳に日本語が残っていないか
5. **エラーマーカー** (20%): エラーメッセージが含まれていないか

### Gemini評価（オプション）

`.env`で`EVAL_METHOD=gemini`に設定すると、Geminiが以下の観点で評価します：

1. **文法の正確性** (Grammar)
2. **自然さ・流暢さ** (Fluency)
3. **意味の正確性** (Accuracy)

## MCP生成のトリガー条件

以下の条件でMCPサーバーが自動生成されます：

### 1. 固有名詞の問題（dictionary_lookup）

**検出条件**:
- カタカナを含む原文の翻訳スコアが低い（2回以上）
- 固有名詞が適切に翻訳されていない

**生成されるツール**:
- `lookup_word`: 英単語の辞書検索
- `get_synonyms`: 類義語取得

### 2. 一貫性の問題（translation_memory）

**検出条件**:
- 同じ用語の翻訳が一貫していない
- 日本語が翻訳されずに残る（2回以上）

**生成されるツール**:
- `search_translation`: 過去の翻訳例検索

### 3. 停滞（grammar_checker）

**検出条件**:
- 6世代連続でスコア変動が0.05未満
- 平均スコアが0.7未満

**生成されるツール**:
- `check_grammar`: 英語文法チェック

## カスタマイズ

### 世代数の調整

短時間でテストする場合：
```bash
# 3世代で実行
python main.py
# → 世代数: 3
```

長時間かけて最適化する場合：
```bash
# 20世代で実行
python main.py
# → 世代数: 20
```

### 評価方法の変更

`.env`ファイルを編集：
```env
# ルールベース評価（高速）
EVAL_METHOD=rule

# Gemini評価（高精度、遅い、コスト高）
EVAL_METHOD=gemini
```

### Population サイズの変更

`.env`ファイルを編集：
```env
# デフォルト: 6
POPULATION_SIZE=6

# より多様性を求める場合: 10
POPULATION_SIZE=10

# 高速実行したい場合: 3
POPULATION_SIZE=3
```

## トラブルシューティング

### スコアが上がらない

**対策**:
1. より多くの世代を実行（20-30世代）
2. Population サイズを増やす（10-12）
3. 評価方法をGeminiに変更

### MCPが生成されない

**原因**:
- スコアが高すぎる（0.75以上）
- 世代数が少なすぎる（3世代未満）
- エラーパターンが検出されていない

**対策**:
- より難しい入力テキストを使用
- より多くの世代を実行

### API制限に達した

**対策**:
1. `config.py`で`min_request_interval`を増やす
2. Population サイズを減らす
3. 世代数を減らす

## 実験結果の確認

### データベースの参照

```python
from database import Database

db = Database()

# 全世代のベストプロンプトを取得
best_prompts = db.get_all_best_prompts()
for bp in best_prompts:
    print(f"Generation {bp['generation']}: {bp['score']:.4f}")
    print(f"  Prompt: {bp['content'][:100]}...")

# MCPサーバーの統計
servers = db.get_all_mcp_servers(status='active')
for server in servers:
    stats = db.get_mcp_call_stats(server['id'])
    print(f"{server['name']}: {stats['total_calls']} calls, "
          f"avg latency {stats['avg_latency']:.3f}s")
```

### ログの確認

ログファイル（設定による）または標準出力でシステムの動作を確認できます。

## ベストプラクティス

1. **最初は短い文で試す**: システムの動作を理解するため
2. **段階的に難易度を上げる**: 固有名詞、専門用語を含む文へ
3. **結果を観察する**: どのプロンプトが効果的かを確認
4. **MCPを活用する**: 生成されたMCPサーバーを再利用
5. **データベースを分析する**: 過去の実験から学ぶ

## 高度な使用例

### バッチ処理

複数のテキストを連続で処理：

```python
import asyncio
from orchestrator import Orchestrator

texts = [
    "人工知能は急速に進化しています。",
    "機械学習モデルの精度が向上しました。",
    "深層学習により新しい可能性が開かれています。"
]

async def batch_process():
    orchestrator = Orchestrator()
    for text in texts:
        results = await orchestrator.run_evolution(text, max_generations=5)
        print(f"Best for '{text}': {results['best_score']:.4f}")

asyncio.run(batch_process())
```

### カスタム評価関数

独自の評価基準を追加：

```python
# agents/evaluator_agent.py に追加
def _custom_evaluation(self, original: str, translation: str) -> float:
    score = 1.0
    
    # カスタム基準1: 専門用語の適切性
    technical_terms = {"人工知能": "artificial intelligence", ...}
    for ja, en in technical_terms.items():
        if ja in original and en.lower() not in translation.lower():
            score -= 0.2
    
    # カスタム基準2: 文体の一致
    # ...
    
    return max(0.0, min(1.0, score))
```

## 次のステップ

1. ✅ システムのセットアップと基本使用
2. 📊 実験結果の分析とプロンプトの理解
3. 🔧 カスタム評価基準の実装
4. 🤖 カスタムMCPサーバーの開発
5. 🚀 本番環境への適用

詳細は[README.md](README.md)を参照してください。

