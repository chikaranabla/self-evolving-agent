"""Main entry point for Self-Evolving Agent CLI."""

import asyncio
import sys
from pathlib import Path

from config import Config
from orchestrator import Orchestrator
from utils.display import display
from utils.logger import setup_logger

logger = setup_logger(__name__)


async def main():
    """Main CLI function."""
    try:
        # Display header
        display.show_header()
        
        # Validate configuration
        try:
            Config.validate()
        except ValueError as e:
            display.show_error(str(e))
            display.show_info("Please create a .env file with your GEMINI_API_KEY")
            display.show_info("Example: cp .env.example .env")
            return 1
        
        # Get user input
        display.show_info("このシステムは日本語→英語翻訳のプロンプトを自動最適化します。")
        display.show_info("必要に応じてMCP（Model Context Protocol）サーバーも自動生成されます。")
        display.console.print()
        
        input_text = display.input("翻訳する日本語テキスト: ")
        
        if not input_text or not input_text.strip():
            display.show_error("テキストが入力されていません")
            return 1
        
        # Get generations (with default)
        generations_input = display.input("世代数 (デフォルト: 10): ")
        
        try:
            max_generations = int(generations_input) if generations_input.strip() else Config.MAX_GENERATIONS
            if max_generations < 1 or max_generations > 100:
                display.show_warning("世代数は1-100の範囲で指定してください。デフォルト値を使用します。")
                max_generations = Config.MAX_GENERATIONS
        except ValueError:
            display.show_warning("無効な入力です。デフォルト値を使用します。")
            max_generations = Config.MAX_GENERATIONS
        
        display.console.print()
        display.show_success(f"最適化を開始します（{max_generations}世代）")
        display.console.print()
        
        # Create orchestrator
        orchestrator = Orchestrator()
        
        # Run evolution
        results = await orchestrator.run_evolution(
            input_text=input_text,
            max_generations=max_generations
        )
        
        # Success
        display.console.print()
        display.show_success("プロンプト最適化が完了しました！")
        
        # Ask if user wants to see details
        if display.confirm("詳細な統計情報を表示しますか？", default=False):
            display.console.print()
            display.console.print("[bold cyan]統計情報[/bold cyan]")
            display.console.print(f"  総世代数: {results['generations']}")
            display.console.print(f"  最終スコア: {results['best_score']:.4f}")
            display.console.print(f"  生成されたMCPサーバー数: {len(results['mcp_servers'])}")
            
            if 'evaluator_stats' in results:
                stats = results['evaluator_stats']
                display.console.print()
                display.console.print("[bold cyan]評価統計[/bold cyan]")
                display.console.print(f"  評価回数: {stats.get('count', 0)}")
                display.console.print(f"  平均スコア: {stats.get('avg_score', 0):.4f}")
                display.console.print(f"  最高スコア: {stats.get('best_score', 0):.4f}")
            
            if 'prompt_manager_stats' in results:
                stats = results['prompt_manager_stats']
                display.console.print()
                display.console.print("[bold cyan]プロンプト統計[/bold cyan]")
                display.console.print(f"  最終世代: {stats.get('generation', 0)}")
                display.console.print(f"  多様性: {stats.get('diversity', 0):.2f}")
                display.console.print(f"  平均Temperature: {stats.get('avg_temperature', 0):.2f}")
        
        display.console.print()
        return 0
        
    except KeyboardInterrupt:
        display.console.print()
        display.show_warning("ユーザーによって中断されました")
        return 130
        
    except Exception as e:
        logger.exception("Unexpected error in main")
        display.show_error(f"予期しないエラーが発生しました: {str(e)}")
        return 1


def cli():
    """CLI entry point for package."""
    sys.exit(asyncio.run(main()))


if __name__ == "__main__":
    cli()

