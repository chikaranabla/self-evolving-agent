"""Worker Agent for translation execution with MCP integration."""

import re
from typing import Optional, Dict, Any

from agents.gemini_provider import GeminiProvider
from mcp.mcp_manager import MCPManager
from utils.logger import setup_logger

logger = setup_logger(__name__)


class WorkerAgent:
    """Worker agent that executes translation tasks using Gemini API."""
    
    def __init__(self, gemini_provider: GeminiProvider, mcp_manager: MCPManager):
        """Initialize worker agent.
        
        Args:
            gemini_provider: Gemini API provider
            mcp_manager: MCP server manager
        """
        self.gemini = gemini_provider
        self.mcp_manager = mcp_manager
        
        logger.info("Initialized Worker Agent")
    
    async def translate(
        self,
        text: str,
        prompt_template: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> str:
        """Execute translation with MCP tool integration.
        
        Args:
            text: Japanese text to translate
            prompt_template: Prompt template (with {text} placeholder)
            temperature: Sampling temperature
            max_tokens: Maximum output tokens
        
        Returns:
            Translated English text
        """
        # Get available MCP tools
        available_tools = self.mcp_manager.list_available_tools()
        
        # Enhance prompt with tool information
        enhanced_prompt = self._enhance_prompt_with_tools(
            prompt_template,
            text,
            available_tools
        )
        
        try:
            # Call Gemini
            response = await self.gemini.generate(
                enhanced_prompt,
                temperature=temperature,
                max_output_tokens=max_tokens
            )
            
            # Check if response contains tool calls
            if self._has_tool_calls(response):
                response = await self._handle_tool_calls(response, text)
            
            # Clean and return translation
            translation = self._extract_translation(response)
            
            logger.debug(f"Translated: '{text[:50]}...' -> '{translation[:50]}...'")
            return translation
            
        except Exception as e:
            logger.error(f"Translation error: {e}")
            return f"[Translation Error: {str(e)}]"
    
    def _enhance_prompt_with_tools(
        self,
        prompt_template: str,
        text: str,
        tools: list
    ) -> str:
        """Enhance prompt with MCP tool information.
        
        Args:
            prompt_template: Base prompt template
            text: Input text
            tools: Available MCP tools
        
        Returns:
            Enhanced prompt
        """
        # Format base prompt
        base_prompt = prompt_template.format(text=text)
        
        # If no tools available, return base prompt
        if not tools:
            return base_prompt
        
        # Add tool information
        tools_description = "\n".join([
            f"  - {tool['server']}.{tool['name']}: {tool['description']}"
            for tool in tools
        ])
        
        enhanced_prompt = f"""{base_prompt}

【利用可能なツール】
{tools_description}

※ ツールを使用する場合は、翻訳の前に以下の形式で指示してください:
TOOL_CALL: server_name.tool_name(argument="value")

例:
TOOL_CALL: dictionary_lookup.lookup_word(word="artificial")
翻訳: Artificial intelligence is rapidly evolving.
"""
        
        return enhanced_prompt
    
    def _has_tool_calls(self, response: str) -> bool:
        """Check if response contains tool calls.
        
        Args:
            response: Gemini response
        
        Returns:
            True if tool calls found
        """
        return "TOOL_CALL:" in response
    
    async def _handle_tool_calls(self, response: str, original_text: str) -> str:
        """Handle tool calls in response.
        
        Args:
            response: Response containing tool calls
            original_text: Original input text
        
        Returns:
            Response with tool results injected
        """
        # Extract tool calls using regex
        tool_call_pattern = r'TOOL_CALL:\s*(\w+)\.(\w+)\((.+?)\)'
        matches = re.findall(tool_call_pattern, response)
        
        if not matches:
            return response
        
        # Execute each tool call
        tool_results = []
        for server_name, tool_name, args_str in matches:
            try:
                # Parse arguments (simple key="value" format)
                arguments = self._parse_tool_arguments(args_str)
                
                # Call MCP tool
                logger.info(f"Calling tool: {server_name}.{tool_name}")
                result = await self.mcp_manager.call_tool(
                    server_name,
                    tool_name,
                    arguments
                )
                
                tool_results.append({
                    'server': server_name,
                    'tool': tool_name,
                    'result': result
                })
                
            except Exception as e:
                logger.error(f"Tool call failed: {server_name}.{tool_name}: {e}")
                tool_results.append({
                    'server': server_name,
                    'tool': tool_name,
                    'error': str(e)
                })
        
        # If we got tool results, ask Gemini to incorporate them
        if tool_results:
            results_text = "\n".join([
                f"- {r['server']}.{r['tool']}: {r.get('result', r.get('error', ''))}"
                for r in tool_results
            ])
            
            followup_prompt = f"""元の入力: {original_text}

ツール実行結果:
{results_text}

上記のツール結果を参考に、正確な英語翻訳を提供してください。
翻訳のみを出力してください（説明不要）。"""
            
            response = await self.gemini.generate(followup_prompt)
        
        return response
    
    def _parse_tool_arguments(self, args_str: str) -> Dict[str, Any]:
        """Parse tool arguments from string.
        
        Args:
            args_str: Argument string (e.g., 'word="hello", limit=5')
        
        Returns:
            Dictionary of arguments
        """
        arguments = {}
        
        # Simple parsing for key="value" or key=value
        arg_pattern = r'(\w+)=["\'"]?([^"\'",]+)["\'"]?'
        matches = re.findall(arg_pattern, args_str)
        
        for key, value in matches:
            # Try to convert to appropriate type
            if value.isdigit():
                arguments[key] = int(value)
            elif value.lower() in ('true', 'false'):
                arguments[key] = value.lower() == 'true'
            else:
                arguments[key] = value.strip('"\'')
        
        return arguments
    
    def _extract_translation(self, response: str) -> str:
        """Extract clean translation from response.
        
        Args:
            response: Gemini response
        
        Returns:
            Clean translation text
        """
        # Remove tool call instructions
        text = re.sub(r'TOOL_CALL:.*?\n', '', response)
        
        # Remove common prefixes
        prefixes = [
            '翻訳:', 'Translation:', '訳:', '英訳:',
            'Output:', '出力:', 'Result:'
        ]
        
        for prefix in prefixes:
            if text.strip().startswith(prefix):
                text = text.strip()[len(prefix):].strip()
        
        # Clean up
        text = text.strip()
        
        # Remove surrounding quotes if present
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        
        return text

