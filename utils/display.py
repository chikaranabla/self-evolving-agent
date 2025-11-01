"""Display utilities for CLI UI using rich library."""

from typing import List, Dict, Any, Optional
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.panel import Panel
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich import box

console = Console()


class Display:
    """Rich-based display manager for the CLI."""
    
    def __init__(self):
        """Initialize display manager."""
        self.console = console
    
    def show_header(self):
        """Display application header."""
        header = """
╔══════════════════════════════════════════════════════════╗
║     Self-Evolving Agent with MCP Auto-Generation        ║
║              日本語→英語翻訳 プロンプト最適化                 ║
╚══════════════════════════════════════════════════════════╝
        """
        self.console.print(header, style="bold cyan")
        self.console.print()
    
    def show_generation_header(self, generation: int, max_generations: int):
        """Display generation header.
        
        Args:
            generation: Current generation number
            max_generations: Maximum number of generations
        """
        progress_percent = (generation / max_generations) * 100
        bar_length = 40
        filled = int(bar_length * generation / max_generations)
        bar = "━" * filled + "─" * (bar_length - filled)
        
        self.console.print()
        self.console.print(
            f"[bold blue]Generation {generation}/{max_generations}[/bold blue] "
            f"[dim]│[/dim] {bar} [dim]{progress_percent:.0f}%[/dim]"
        )
        self.console.print()
    
    def show_results_table(self, results: List[Dict[str, Any]]):
        """Display results table for a generation.
        
        Args:
            results: List of result dictionaries with keys: idx, prompt, score, translation
        """
        table = Table(
            title="Translation Results",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta"
        )
        
        table.add_column("ID", style="cyan", width=4)
        table.add_column("Score", style="green", width=8)
        table.add_column("Prompt Preview", style="yellow", width=40)
        table.add_column("Translation Preview", style="white", width=40)
        
        # Sort by score descending
        sorted_results = sorted(results, key=lambda x: x['score'], reverse=True)
        
        for result in sorted_results:
            idx = result['idx']
            score = result['score']
            prompt = result.get('prompt', '')[:40] + "..." if len(result.get('prompt', '')) > 40 else result.get('prompt', '')
            translation = result.get('translation', '')[:40] + "..." if len(result.get('translation', '')) > 40 else result.get('translation', '')
            
            # Highlight best score
            score_style = "bold green" if result == sorted_results[0] else "green"
            marker = "★" if result == sorted_results[0] else " "
            
            table.add_row(
                f"{marker} {idx}",
                f"[{score_style}]{score:.4f}[/{score_style}]",
                prompt,
                translation
            )
        
        self.console.print(table)
    
    def show_best_prompt(self, generation: int, prompt: str, score: float):
        """Display the best prompt for the generation.
        
        Args:
            generation: Generation number
            prompt: Best prompt text
            score: Best score
        """
        panel = Panel(
            f"[green]{prompt}[/green]\n\n[bold]Score:[/bold] [bold green]{score:.4f}[/bold green]",
            title=f"[bold yellow]★ Best Prompt - Generation {generation} ★[/bold yellow]",
            border_style="green",
            box=box.DOUBLE
        )
        self.console.print(panel)
    
    def show_mcp_generation(self, name: str, description: str):
        """Display MCP generation notification.
        
        Args:
            name: MCP server name
            description: MCP server description
        """
        self.console.print()
        self.console.print("[bold yellow]🔧 MCP Server Generation[/bold yellow]")
        self.console.print(f"  [cyan]Name:[/cyan] {name}")
        self.console.print(f"  [cyan]Description:[/cyan] {description}")
        self.console.print(f"  [dim]Generating code...[/dim]")
    
    def show_mcp_validation(self, name: str, success: bool, message: str = ""):
        """Display MCP validation result.
        
        Args:
            name: MCP server name
            success: Whether validation succeeded
            message: Optional message
        """
        if success:
            self.console.print(f"  [green]✓ Validation passed[/green]: {name}")
        else:
            self.console.print(f"  [red]✗ Validation failed[/red]: {name}")
            if message:
                self.console.print(f"    [dim]{message}[/dim]")
    
    def show_mcp_started(self, name: str):
        """Display MCP server started notification.
        
        Args:
            name: MCP server name
        """
        self.console.print(f"  [bold green]✓ MCP Server Started[/bold green]: {name}")
        self.console.print()
    
    def show_mcp_servers_panel(self, servers: List[Dict[str, Any]]):
        """Display active MCP servers panel.
        
        Args:
            servers: List of server info dictionaries
        """
        if not servers:
            return
        
        server_lines = []
        for server in servers:
            name = server.get('name', 'unknown')
            status = server.get('status', 'unknown')
            status_icon = "🟢" if status == "active" else "🔴"
            tools_count = len(server.get('tools', []))
            server_lines.append(f"{status_icon} {name} ({tools_count} tools)")
        
        panel = Panel(
            "\n".join(server_lines),
            title="[bold cyan]Active MCP Servers[/bold cyan]",
            border_style="cyan",
            box=box.ROUNDED
        )
        self.console.print(panel)
    
    def show_final_results(self, best_prompt: str, best_translation: str, best_score: float, 
                          generation: int, mcp_servers: List[str]):
        """Display final results.
        
        Args:
            best_prompt: Best prompt found
            best_translation: Best translation produced
            best_score: Best score achieved
            generation: Final generation number
            mcp_servers: List of MCP server names created
        """
        self.console.print()
        self.console.print("=" * 60)
        self.console.print()
        self.console.print("[bold green]✓ Evolution Complete![/bold green]", justify="center")
        self.console.print()
        
        # Best prompt panel
        prompt_panel = Panel(
            best_prompt,
            title="[bold yellow]Best Prompt[/bold yellow]",
            border_style="yellow",
            box=box.DOUBLE
        )
        self.console.print(prompt_panel)
        self.console.print()
        
        # Best translation panel
        translation_panel = Panel(
            best_translation,
            title="[bold green]Best Translation[/bold green]",
            border_style="green",
            box=box.DOUBLE
        )
        self.console.print(translation_panel)
        self.console.print()
        
        # Stats panel
        stats = f"""
[bold]Final Generation:[/bold] {generation}
[bold]Best Score:[/bold] [green]{best_score:.4f}[/green]
[bold]MCP Servers Created:[/bold] {len(mcp_servers)}
        """
        
        if mcp_servers:
            stats += "\n[bold]Servers:[/bold]\n"
            for server in mcp_servers:
                stats += f"  • {server}\n"
        
        stats_panel = Panel(
            stats.strip(),
            title="[bold cyan]Statistics[/bold cyan]",
            border_style="cyan",
            box=box.ROUNDED
        )
        self.console.print(stats_panel)
        self.console.print()
    
    def show_error(self, error_message: str):
        """Display error message.
        
        Args:
            error_message: Error message to display
        """
        self.console.print(f"[bold red]✗ Error:[/bold red] {error_message}")
    
    def show_info(self, message: str):
        """Display info message.
        
        Args:
            message: Info message to display
        """
        self.console.print(f"[cyan]ℹ[/cyan] {message}")
    
    def show_success(self, message: str):
        """Display success message.
        
        Args:
            message: Success message to display
        """
        self.console.print(f"[green]✓[/green] {message}")
    
    def show_warning(self, message: str):
        """Display warning message.
        
        Args:
            message: Warning message to display
        """
        self.console.print(f"[yellow]⚠[/yellow] {message}")
    
    def input(self, prompt: str) -> str:
        """Get user input with styled prompt.
        
        Args:
            prompt: Prompt text to display
        
        Returns:
            User input string
        """
        return self.console.input(f"[green]{prompt}[/green]")
    
    def confirm(self, prompt: str, default: bool = True) -> bool:
        """Get user confirmation.
        
        Args:
            prompt: Prompt text to display
            default: Default value if user just presses Enter
        
        Returns:
            True if user confirms, False otherwise
        """
        default_text = "Y/n" if default else "y/N"
        response = self.console.input(f"[yellow]{prompt}[/yellow] [{default_text}]: ").strip().lower()
        
        if not response:
            return default
        
        return response in ('y', 'yes')


# Global display instance
display = Display()

