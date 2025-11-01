"""MCP Server code generator using Gemini API."""

from typing import Optional, Dict, List
from pathlib import Path

from agents.gemini_provider import GeminiProvider
from mcp.mcp_validator import MCPValidator
from utils.logger import setup_logger
from config import Config

logger = setup_logger(__name__)


class MCPGenerator:
    """Generate MCP server code using Gemini API."""
    
    def __init__(self, gemini_provider: GeminiProvider, validator: MCPValidator):
        """Initialize MCP generator.
        
        Args:
            gemini_provider: Gemini API provider
            validator: MCP code validator
        """
        self.gemini = gemini_provider
        self.validator = validator
        self.templates = self._load_templates()
    
    def _load_templates(self) -> Dict[str, str]:
        """Load MCP server templates."""
        templates = {}
        
        template_dir = Config.MCP_TEMPLATES_DIR
        
        # Load base template
        base_template_path = template_dir / "base_server.py.template"
        if base_template_path.exists():
            templates['base_server'] = base_template_path.read_text()
        else:
            # Fallback template
            templates['base_server'] = '''import sys
import logging
from mcp.server.fastmcp import FastMCP

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger(__name__)

mcp = FastMCP("{server_name}")

@mcp.tool()
async def example_tool(param: str) -> str:
    """Tool description.
    
    Args:
        param: Parameter description
    
    Returns:
        Result description
    """
    return f"Result: {param}"

def main():
    mcp.run(transport='stdio')

if __name__ == "__main__":
    main()
'''
        
        logger.info(f"Loaded {len(templates)} MCP templates")
        return templates
    
    async def generate_server(
        self,
        capability_description: str,
        tool_specs: List[Dict[str, any]],
        server_name: Optional[str] = None
    ) -> Optional[str]:
        """Generate MCP server code.
        
        Args:
            capability_description: Description of what the server should do
            tool_specs: List of tool specifications with name, description, parameters
            server_name: Name for the server (auto-generated if not provided)
        
        Returns:
            Generated Python code or None if generation/validation fails
        """
        server_name = server_name or self._generate_server_name(capability_description)
        
        # Format tool specs for prompt
        tools_desc = self._format_tool_specs(tool_specs)
        
        # Get base template
        base_template = self.templates.get('base_server', '')
        
        prompt = f"""あなたはMCPサーバーコード生成のエキスパートです。
以下の要件に従って、FastMCPを使用したPythonコードを生成してください。

【要件】
サーバー名: {server_name}
機能: {capability_description}

【ツール仕様】
{tools_desc}

【必須の制約】
1. FastMCP（mcp.server.fastmcp）を使用
2. stdio通信（mcp.run(transport='stdio')）
3. @mcp.tool()デコレータでツールを定義
4. ログは必ずlogging（stream=sys.stderr）を使用（print()は禁止）
5. 外部API呼び出しにはhttpxを使用（requests不可）
6. ファイル操作は一切禁止
7. 型ヒント（typing）とdocstringを必ず記述
8. エラーハンドリングを実装
9. async/awaitを使用

【参考テンプレート】
```python
{base_template}
```

上記制約に厳密に従い、完全なPythonコードのみを生成してください。
コードブロックは```pythonで囲み、説明文は不要です。"""

        try:
            # Generate code with Gemini
            logger.info(f"Generating MCP server code for: {server_name}")
            generated_code = await self.gemini.generate(
                prompt,
                temperature=0.3,  # Lower temperature for more deterministic code
                max_output_tokens=2000
            )
            
            # Extract code from markdown blocks
            code = self.gemini.extract_code(generated_code)
            
            if not code:
                logger.error("Failed to extract code from Gemini response")
                return None
            
            # Validate generated code
            is_valid, error_msg = self.validator.validate(code)
            
            if not is_valid:
                logger.error(f"Generated code validation failed: {error_msg}")
                # Try to fix common issues and regenerate (optional)
                return None
            
            logger.info(f"Successfully generated and validated MCP server: {server_name}")
            return code
            
        except Exception as e:
            logger.error(f"Error generating MCP server code: {e}")
            return None
    
    def _generate_server_name(self, description: str) -> str:
        """Generate a server name from description."""
        # Simple name generation (could be improved)
        name = description.lower()
        name = ''.join(c if c.isalnum() else '_' for c in name)
        name = '_'.join(name.split()[:3])  # Take first 3 words
        return name or 'custom_server'
    
    def _format_tool_specs(self, tool_specs: List[Dict]) -> str:
        """Format tool specifications for the prompt."""
        if not tool_specs:
            return "ツール仕様なし（基本的な機能のみ）"
        
        formatted = []
        for i, spec in enumerate(tool_specs, 1):
            tool_name = spec.get('name', f'tool_{i}')
            description = spec.get('description', 'No description')
            parameters = spec.get('parameters', {})
            returns = spec.get('returns', 'str')
            
            param_str = ', '.join([f"{k}: {v}" for k, v in parameters.items()])
            
            formatted.append(f"""
ツール{i}: {tool_name}
  説明: {description}
  パラメータ: {param_str}
  戻り値: {returns}
""")
        
        return '\n'.join(formatted)
    
    def save_generated_code(self, code: str, server_name: str) -> Path:
        """Save generated code to file.
        
        Args:
            code: Generated Python code
            server_name: Server name
        
        Returns:
            Path to saved file
        """
        file_path = Config.MCP_GENERATED_DIR / f"{server_name}_server.py"
        file_path.write_text(code, encoding='utf-8')
        logger.info(f"Saved MCP server code to: {file_path}")
        return file_path

