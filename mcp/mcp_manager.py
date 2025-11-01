"""MCP Server process manager."""

import asyncio
import sys
import time
from pathlib import Path
from typing import Optional, Dict, List, Any

from mcp.mcp_client import MCPClient
from utils.logger import setup_logger
from database import Database

logger = setup_logger(__name__)


class MCPManager:
    """Manager for MCP server processes."""
    
    def __init__(self, generated_dir: Path, database: Database):
        """Initialize MCP manager.
        
        Args:
            generated_dir: Directory containing generated MCP servers
            database: Database instance for logging
        """
        self.generated_dir = generated_dir
        self.db = database
        self.active_servers: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Initialized MCP Manager")
    
    async def start_server(self, name: str, file_path: Path) -> bool:
        """Start an MCP server.
        
        Args:
            name: Server name
            file_path: Path to server Python file
        
        Returns:
            True if successfully started, False otherwise
        """
        if name in self.active_servers:
            logger.warning(f"MCP server '{name}' is already running")
            return True
        
        try:
            logger.info(f"Starting MCP server: {name} ({file_path})")
            
            # Start subprocess with stdio pipes
            process = await asyncio.create_subprocess_exec(
                sys.executable,
                str(file_path),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Create MCP client
            client = MCPClient(process)
            
            # Wait for server to be ready
            await asyncio.sleep(1.0)
            
            # Check if server is alive
            if process.returncode is not None:
                stderr_output = await process.stderr.read()
                logger.error(f"MCP server died immediately: {stderr_output.decode()}")
                return False
            
            # List available tools
            try:
                tools = await client.list_tools()
                logger.info(f"MCP server '{name}' started with {len(tools)} tools")
            except Exception as e:
                logger.error(f"Failed to list tools from MCP server '{name}': {e}")
                tools = []
            
            # Store server information
            self.active_servers[name] = {
                'process': process,
                'client': client,
                'tools': tools,
                'file_path': file_path,
                'start_time': time.time()
            }
            
            # Update database
            server_info = self.db.get_mcp_server_by_name(name)
            if server_info:
                self.db.update_mcp_server_status(name, 'active')
            
            logger.info(f"Successfully started MCP server: {name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start MCP server '{name}': {e}")
            return False
    
    async def stop_server(self, name: str):
        """Stop an MCP server.
        
        Args:
            name: Server name
        """
        server = self.active_servers.get(name)
        if not server:
            logger.warning(f"MCP server '{name}' is not running")
            return
        
        try:
            process = server['process']
            process.terminate()
            await asyncio.wait_for(process.wait(), timeout=5.0)
            
            del self.active_servers[name]
            
            # Update database
            self.db.update_mcp_server_status(name, 'stopped')
            
            logger.info(f"Stopped MCP server: {name}")
            
        except asyncio.TimeoutError:
            logger.warning(f"MCP server '{name}' did not stop gracefully, killing")
            process.kill()
            await process.wait()
            del self.active_servers[name]
        except Exception as e:
            logger.error(f"Error stopping MCP server '{name}': {e}")
    
    async def stop_all(self):
        """Stop all active MCP servers."""
        server_names = list(self.active_servers.keys())
        for name in server_names:
            await self.stop_server(name)
        
        logger.info("Stopped all MCP servers")
    
    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call a tool on an MCP server.
        
        Args:
            server_name: Server name
            tool_name: Tool name
            arguments: Tool arguments
        
        Returns:
            Tool response
        
        Raises:
            ValueError: If server not found
            Exception: If tool call fails
        """
        server = self.active_servers.get(server_name)
        if not server:
            raise ValueError(f"MCP server '{server_name}' is not running")
        
        start_time = time.time()
        success = False
        response = {}
        
        try:
            client = server['client']
            response = await client.call_tool(tool_name, arguments)
            success = True
            
            latency = time.time() - start_time
            logger.info(f"MCP tool call: {server_name}.{tool_name} ({latency:.3f}s)")
            
            # Log to database
            server_info = self.db.get_mcp_server_by_name(server_name)
            if server_info:
                self.db.save_mcp_call(
                    mcp_server_id=server_info['id'],
                    tool_name=tool_name,
                    request=arguments,
                    response=response,
                    latency=latency,
                    success=success
                )
            
            return response
            
        except Exception as e:
            latency = time.time() - start_time
            logger.error(f"MCP tool call failed: {server_name}.{tool_name}: {e}")
            
            # Log failed call to database
            server_info = self.db.get_mcp_server_by_name(server_name)
            if server_info:
                self.db.save_mcp_call(
                    mcp_server_id=server_info['id'],
                    tool_name=tool_name,
                    request=arguments,
                    response={'error': str(e)},
                    latency=latency,
                    success=False
                )
            
            raise
    
    def list_available_tools(self) -> List[Dict[str, Any]]:
        """List all available tools from all active servers.
        
        Returns:
            List of tool information dicts
        """
        all_tools = []
        
        for server_name, server in self.active_servers.items():
            for tool in server['tools']:
                all_tools.append({
                    'server': server_name,
                    'name': tool.get('name', ''),
                    'description': tool.get('description', ''),
                    'parameters': tool.get('inputSchema', {})
                })
        
        return all_tools
    
    def get_server_status(self, name: str) -> Optional[Dict[str, Any]]:
        """Get status of an MCP server.
        
        Args:
            name: Server name
        
        Returns:
            Server status dict or None if not found
        """
        server = self.active_servers.get(name)
        if not server:
            return None
        
        process = server['process']
        uptime = time.time() - server['start_time']
        
        return {
            'name': name,
            'status': 'running' if process.returncode is None else 'stopped',
            'uptime': uptime,
            'tools_count': len(server['tools']),
            'tools': [t.get('name', '') for t in server['tools']]
        }
    
    def get_all_server_status(self) -> List[Dict[str, Any]]:
        """Get status of all active servers.
        
        Returns:
            List of server status dicts
        """
        return [
            self.get_server_status(name)
            for name in self.active_servers.keys()
        ]
    
    async def health_check(self) -> Dict[str, bool]:
        """Perform health check on all active servers.
        
        Returns:
            Dict mapping server name to health status
        """
        health = {}
        
        for name, server in self.active_servers.items():
            try:
                client = server['client']
                is_alive = await client.ping()
                health[name] = is_alive
                
                if not is_alive:
                    logger.warning(f"MCP server '{name}' is not responding")
            except Exception as e:
                logger.error(f"Health check failed for '{name}': {e}")
                health[name] = False
        
        return health

