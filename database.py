"""Database management for Self-Evolving Agent."""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from contextlib import contextmanager

from config import Config


class Database:
    """SQLite database manager for storing evolution history and MCP information."""
    
    def __init__(self, db_path: Optional[Path] = None):
        """Initialize database connection.
        
        Args:
            db_path: Path to database file. Defaults to Config.DATABASE_PATH.
        """
        self.db_path = db_path or Config.DATABASE_PATH
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Enable column access by name
        self.create_tables()
    
    @contextmanager
    def get_cursor(self):
        """Context manager for database cursor."""
        cursor = self.conn.cursor()
        try:
            yield cursor
            self.conn.commit()
        except Exception as e:
            self.conn.rollback()
            raise e
        finally:
            cursor.close()
    
    def create_tables(self):
        """Create all database tables."""
        with self.get_cursor() as cursor:
            # Prompts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS prompts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    generation INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    temperature REAL NOT NULL,
                    max_tokens INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Runs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    generation INTEGER NOT NULL,
                    prompt_id INTEGER NOT NULL,
                    input_text TEXT NOT NULL,
                    output_text TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (prompt_id) REFERENCES prompts(id)
                )
            """)
            
            # Evaluations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    score REAL NOT NULL,
                    method TEXT NOT NULL,
                    details TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (run_id) REFERENCES runs(id)
                )
            """)
            
            # Best prompts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS best_prompts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    generation INTEGER NOT NULL,
                    prompt_id INTEGER NOT NULL,
                    score REAL NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (prompt_id) REFERENCES prompts(id)
                )
            """)
            
            # MCP servers table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mcp_servers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_used TIMESTAMP
                )
            """)
            
            # MCP calls table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS mcp_calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mcp_server_id INTEGER NOT NULL,
                    tool_name TEXT NOT NULL,
                    request TEXT NOT NULL,
                    response TEXT NOT NULL,
                    latency REAL NOT NULL,
                    success INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (mcp_server_id) REFERENCES mcp_servers(id)
                )
            """)
            
            # Create indexes for performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_prompts_generation ON prompts(generation)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_runs_generation ON runs(generation)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_runs_prompt_id ON runs(prompt_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_evaluations_run_id ON evaluations(run_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_mcp_servers_name ON mcp_servers(name)")
    
    # Prompt methods
    def save_prompt(self, generation: int, content: str, temperature: float, max_tokens: int) -> int:
        """Save a prompt to the database.
        
        Returns:
            prompt_id: The ID of the saved prompt.
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO prompts (generation, content, temperature, max_tokens)
                VALUES (?, ?, ?, ?)
            """, (generation, content, temperature, max_tokens))
            return cursor.lastrowid
    
    def get_prompts_by_generation(self, generation: int) -> List[Dict[str, Any]]:
        """Get all prompts for a specific generation."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM prompts WHERE generation = ?
            """, (generation,))
            return [dict(row) for row in cursor.fetchall()]
    
    # Run methods
    def save_run(self, generation: int, prompt_id: int, input_text: str, output_text: str) -> int:
        """Save a run result.
        
        Returns:
            run_id: The ID of the saved run.
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO runs (generation, prompt_id, input_text, output_text)
                VALUES (?, ?, ?, ?)
            """, (generation, prompt_id, input_text, output_text))
            return cursor.lastrowid
    
    def get_runs_by_generation(self, generation: int) -> List[Dict[str, Any]]:
        """Get all runs for a specific generation."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM runs WHERE generation = ?
            """, (generation,))
            return [dict(row) for row in cursor.fetchall()]
    
    # Evaluation methods
    def save_evaluation(self, run_id: int, score: float, method: str, details: Optional[Dict] = None) -> int:
        """Save an evaluation result.
        
        Returns:
            evaluation_id: The ID of the saved evaluation.
        """
        details_json = json.dumps(details) if details else None
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO evaluations (run_id, score, method, details)
                VALUES (?, ?, ?, ?)
            """, (run_id, score, method, details_json))
            return cursor.lastrowid
    
    def get_evaluation_by_run(self, run_id: int) -> Optional[Dict[str, Any]]:
        """Get evaluation for a specific run."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM evaluations WHERE run_id = ?
            """, (run_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_evaluations_by_generation(self, generation: int) -> List[Dict[str, Any]]:
        """Get all evaluations for a specific generation."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT e.* FROM evaluations e
                JOIN runs r ON e.run_id = r.id
                WHERE r.generation = ?
            """, (generation,))
            return [dict(row) for row in cursor.fetchall()]
    
    # Best prompt methods
    def save_best_prompt(self, generation: int, prompt_id: int, score: float) -> int:
        """Save the best prompt for a generation.
        
        Returns:
            best_prompt_id: The ID of the saved best prompt.
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO best_prompts (generation, prompt_id, score)
                VALUES (?, ?, ?)
            """, (generation, prompt_id, score))
            return cursor.lastrowid
    
    def get_best_prompt_by_generation(self, generation: int) -> Optional[Dict[str, Any]]:
        """Get the best prompt for a specific generation."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT bp.*, p.content, p.temperature, p.max_tokens
                FROM best_prompts bp
                JOIN prompts p ON bp.prompt_id = p.id
                WHERE bp.generation = ?
            """, (generation,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_best_prompts(self) -> List[Dict[str, Any]]:
        """Get all best prompts across all generations."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT bp.*, p.content, p.temperature, p.max_tokens
                FROM best_prompts bp
                JOIN prompts p ON bp.prompt_id = p.id
                ORDER BY bp.generation ASC
            """)
            return [dict(row) for row in cursor.fetchall()]
    
    # MCP server methods
    def save_mcp_server(self, name: str, description: str, file_path: str, status: str = "active") -> int:
        """Save MCP server information.
        
        Returns:
            mcp_server_id: The ID of the saved MCP server.
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO mcp_servers (name, description, file_path, status)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    description = excluded.description,
                    file_path = excluded.file_path,
                    status = excluded.status
            """, (name, description, file_path, status))
            return cursor.lastrowid
    
    def get_mcp_server_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get MCP server by name."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM mcp_servers WHERE name = ?
            """, (name,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_all_mcp_servers(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all MCP servers, optionally filtered by status."""
        with self.get_cursor() as cursor:
            if status:
                cursor.execute("""
                    SELECT * FROM mcp_servers WHERE status = ?
                    ORDER BY created_at DESC
                """, (status,))
            else:
                cursor.execute("""
                    SELECT * FROM mcp_servers
                    ORDER BY created_at DESC
                """)
            return [dict(row) for row in cursor.fetchall()]
    
    def update_mcp_server_status(self, name: str, status: str):
        """Update MCP server status."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                UPDATE mcp_servers
                SET status = ?, last_used = CURRENT_TIMESTAMP
                WHERE name = ?
            """, (status, name))
    
    # MCP call methods
    def save_mcp_call(self, mcp_server_id: int, tool_name: str, request: Dict, 
                      response: Dict, latency: float, success: bool) -> int:
        """Save MCP tool call information.
        
        Returns:
            mcp_call_id: The ID of the saved MCP call.
        """
        request_json = json.dumps(request)
        response_json = json.dumps(response)
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO mcp_calls (mcp_server_id, tool_name, request, response, latency, success)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (mcp_server_id, tool_name, request_json, response_json, latency, int(success)))
            return cursor.lastrowid
    
    def get_mcp_calls_by_server(self, mcp_server_id: int) -> List[Dict[str, Any]]:
        """Get all calls for a specific MCP server."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM mcp_calls
                WHERE mcp_server_id = ?
                ORDER BY created_at DESC
            """, (mcp_server_id,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_mcp_call_stats(self, mcp_server_id: int) -> Dict[str, Any]:
        """Get statistics for MCP server calls."""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_calls,
                    SUM(success) as successful_calls,
                    AVG(latency) as avg_latency,
                    MAX(latency) as max_latency,
                    MIN(latency) as min_latency
                FROM mcp_calls
                WHERE mcp_server_id = ?
            """, (mcp_server_id,))
            row = cursor.fetchone()
            return dict(row) if row else {}
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
    
    def __del__(self):
        """Cleanup on deletion."""
        self.close()

