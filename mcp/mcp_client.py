"""MCP Client for stdio communication with MCP servers."""

import asyncio
import json
from typing import Any, Dict, List, Optional

from utils.logger import setup_logger

logger = setup_logger(__name__)


class MCPClient:
    """Client for communicating with MCP servers via stdio (JSON-RPC)."""
    
    def __init__(self, process: asyncio.subprocess.Process):
        """Initialize MCP client.
        
        Args:
            process: The subprocess running the MCP server
        """
        self.process = process
        self.request_id = 0
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the MCP server.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Arguments to pass to the tool
        
        Returns:
            Tool response
        
        Raises:
            Exception: If the tool call fails
        """
        self.request_id += 1
        
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }
        
        try:
            # Send request to stdio
            request_json = json.dumps(request) + '\n'
            self.process.stdin.write(request_json.encode())
            await self.process.stdin.drain()
            
            logger.debug(f"Sent MCP request: {tool_name}")
            
            # Read response from stdio
            response_line = await asyncio.wait_for(
                self.process.stdout.readline(),
                timeout=30.0
            )
            
            if not response_line:
                raise Exception("MCP server closed connection")
            
            response = json.loads(response_line.decode())
            
            if "error" in response:
                error_msg = response["error"].get("message", "Unknown error")
                logger.error(f"MCP tool call error: {error_msg}")
                raise Exception(f"MCP Error: {error_msg}")
            
            logger.debug(f"Received MCP response for: {tool_name}")
            return response.get("result", {})
            
        except asyncio.TimeoutError:
            logger.error(f"Timeout calling MCP tool: {tool_name}")
            raise Exception(f"Timeout calling tool {tool_name}")
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON response from MCP server: {e}")
            raise Exception(f"Invalid JSON from MCP server: {e}")
        except Exception as e:
            logger.error(f"Error calling MCP tool {tool_name}: {e}")
            raise
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """List all available tools from the MCP server.
        
        Returns:
            List of tool definitions
        """
        self.request_id += 1
        
        request = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": "tools/list",
            "params": {}
        }
        
        try:
            # Send request
            request_json = json.dumps(request) + '\n'
            self.process.stdin.write(request_json.encode())
            await self.process.stdin.drain()
            
            # Read response
            response_line = await asyncio.wait_for(
                self.process.stdout.readline(),
                timeout=10.0
            )
            
            if not response_line:
                return []
            
            response = json.loads(response_line.decode())
            
            if "error" in response:
                logger.error(f"Error listing MCP tools: {response['error']}")
                return []
            
            tools = response.get("result", {}).get("tools", [])
            logger.info(f"Listed {len(tools)} MCP tools")
            return tools
            
        except Exception as e:
            logger.error(f"Error listing MCP tools: {e}")
            return []
    
    async def ping(self) -> bool:
        """Ping the MCP server to check if it's alive.
        
        Returns:
            True if server is alive, False otherwise
        """
        try:
            # Check if process is still running
            if self.process.returncode is not None:
                return False
            
            # Try to list tools as a health check
            tools = await self.list_tools()
            return True
            
        except Exception:
            return False

