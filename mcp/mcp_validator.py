"""MCP code validator for security and safety checks."""

import ast
from typing import Tuple, Set

from utils.logger import setup_logger

logger = setup_logger(__name__)


class MCPValidator:
    """Validator for MCP server code to ensure safety and security."""
    
    # Forbidden functions that could be dangerous
    FORBIDDEN_FUNCTIONS = {
        'eval', 'exec', 'compile', '__import__',
        'open', 'file',  # File operations
        'system', 'popen', 'spawn',  # System commands
        'rmdir', 'remove', 'unlink',  # File deletion
        'chmod', 'chown',  # Permission changes
    }
    
    # Forbidden modules
    FORBIDDEN_MODULES = {
        'os.system', 'os.popen', 'os.spawn',
        'subprocess.call', 'subprocess.Popen', 'subprocess.run',
        'shutil.rmtree',
        'pickle', 'shelve',  # Unsafe serialization
        'socket', 'telnetlib', 'ftplib',  # Network operations beyond HTTP
    }
    
    # Allowed imports (whitelist)
    ALLOWED_MODULES = {
        'mcp', 'mcp.server', 'mcp.server.fastmcp',
        'httpx', 'requests',
        'json', 'datetime', 'time', 'typing',
        'logging', 'sys',
        'asyncio', 'aiohttp',
        're', 'string', 'math',
        'collections', 'itertools', 'functools',
    }
    
    def validate(self, code: str) -> Tuple[bool, str]:
        """Validate MCP server code for safety.
        
        Args:
            code: Python code to validate
        
        Returns:
            (is_valid, error_message): Validation result
        """
        try:
            # 1. Parse code into AST
            tree = ast.parse(code)
            
            # 2. Check for forbidden functions
            forbidden_calls = self._check_forbidden_calls(tree)
            if forbidden_calls:
                return False, f"Forbidden function calls detected: {', '.join(forbidden_calls)}"
            
            # 3. Check imports
            invalid_imports = self._check_imports(tree)
            if invalid_imports:
                return False, f"Unauthorized imports: {', '.join(invalid_imports)}"
            
            # 4. Check for file operations
            if self._has_file_operations(tree):
                return False, "File operations are not allowed"
            
            # 5. Check for dangerous attributes
            if self._has_dangerous_attributes(tree):
                return False, "Dangerous attribute access detected"
            
            # 6. Verify MCP structure
            if not self._has_mcp_structure(tree):
                return False, "Code must use FastMCP structure"
            
            logger.info("MCP code validation passed")
            return True, "Validation passed"
            
        except SyntaxError as e:
            return False, f"Syntax error: {e}"
        except Exception as e:
            return False, f"Validation error: {e}"
    
    def _check_forbidden_calls(self, tree: ast.AST) -> Set[str]:
        """Check for forbidden function calls."""
        forbidden = set()
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func_name = self._get_function_name(node.func)
                if func_name in self.FORBIDDEN_FUNCTIONS:
                    forbidden.add(func_name)
                
                # Check for module.function patterns
                if isinstance(node.func, ast.Attribute):
                    full_name = self._get_full_attr_name(node.func)
                    if full_name in self.FORBIDDEN_MODULES:
                        forbidden.add(full_name)
        
        return forbidden
    
    def _check_imports(self, tree: ast.AST) -> Set[str]:
        """Check for unauthorized imports."""
        invalid = set()
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module = alias.name
                    if not self._is_allowed_module(module):
                        invalid.add(module)
            
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                if not self._is_allowed_module(module):
                    invalid.add(module)
        
        return invalid
    
    def _is_allowed_module(self, module: str) -> bool:
        """Check if a module is in the whitelist."""
        # Check exact match
        if module in self.ALLOWED_MODULES:
            return True
        
        # Check prefix match (e.g., 'mcp.server.fastmcp' allows 'mcp.server')
        for allowed in self.ALLOWED_MODULES:
            if module.startswith(allowed + '.') or allowed.startswith(module + '.'):
                return True
        
        return False
    
    def _has_file_operations(self, tree: ast.AST) -> bool:
        """Check for file I/O operations."""
        for node in ast.walk(tree):
            # Check for open() calls
            if isinstance(node, ast.Call):
                func_name = self._get_function_name(node.func)
                if func_name in {'open', 'file'}:
                    return True
            
            # Check for Path operations
            if isinstance(node, ast.Attribute):
                attr_name = node.attr
                if attr_name in {'write_text', 'write_bytes', 'mkdir', 'rmdir', 'unlink'}:
                    return True
        
        return False
    
    def _has_dangerous_attributes(self, tree: ast.AST) -> bool:
        """Check for dangerous attribute access."""
        dangerous_attrs = {'__globals__', '__code__', '__builtins__', '__loader__'}
        
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                if node.attr in dangerous_attrs:
                    return True
        
        return False
    
    def _has_mcp_structure(self, tree: ast.AST) -> bool:
        """Verify that code follows FastMCP structure."""
        has_fastmcp_import = False
        has_mcp_instance = False
        has_tool_decorator = False
        
        for node in ast.walk(tree):
            # Check for FastMCP import
            if isinstance(node, ast.ImportFrom):
                if node.module and 'fastmcp' in node.module:
                    has_fastmcp_import = True
            
            # Check for FastMCP() instantiation
            if isinstance(node, ast.Call):
                func_name = self._get_function_name(node.func)
                if func_name == 'FastMCP':
                    has_mcp_instance = True
            
            # Check for @mcp.tool() decorator
            if isinstance(node, ast.FunctionDef):
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call):
                        dec_name = self._get_function_name(decorator.func)
                        if 'tool' in dec_name:
                            has_tool_decorator = True
        
        return has_fastmcp_import and has_mcp_instance
    
    def _get_function_name(self, node: ast.AST) -> str:
        """Get function name from AST node."""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return node.attr
        return ''
    
    def _get_full_attr_name(self, node: ast.Attribute) -> str:
        """Get full attribute name (e.g., 'os.system')."""
        parts = []
        current = node
        
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value
        
        if isinstance(current, ast.Name):
            parts.append(current.id)
        
        return '.'.join(reversed(parts))

