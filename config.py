"""Configuration management for Self-Evolving Agent."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration."""
    
    # Gemini API
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = "gemini-2.0-flash-lite"  # Using the latest model
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Evolution parameters
    MAX_GENERATIONS: int = int(os.getenv("MAX_GENERATIONS", "10"))
    POPULATION_SIZE: int = int(os.getenv("POPULATION_SIZE", "6"))
    ELITE_SIZE: int = 3  # Top prompts to keep
    
    # MCP Server configuration
    MCP_PORT_START: int = int(os.getenv("MCP_PORT_START", "8000"))
    MCP_PORT_END: int = int(os.getenv("MCP_PORT_END", "8100"))
    
    # Paths
    BASE_DIR: Path = Path(__file__).parent
    MCP_GENERATED_DIR: Path = BASE_DIR / "mcp" / "generated"
    MCP_TEMPLATES_DIR: Path = BASE_DIR / "mcp" / "templates"
    DATABASE_PATH: Path = BASE_DIR / "evolution.db"
    
    # Generation parameters
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 500
    
    # Evaluation
    EVAL_METHOD: str = "rule"  # "rule" or "gemini"
    CONVERGENCE_THRESHOLD: float = 0.01  # Minimum improvement to continue
    CONVERGENCE_GENERATIONS: int = 3  # Generations without improvement before stopping
    
    # MCP Generation
    MAX_MCP_SERVERS: int = 3  # Maximum number of MCP servers to generate per run
    MCP_GENERATION_COOLDOWN: int = 2  # Generations to wait between MCP generation
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration."""
        if not cls.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is required. Please set it in .env file.")
        
        # Create directories if they don't exist
        cls.MCP_GENERATED_DIR.mkdir(parents=True, exist_ok=True)
        cls.MCP_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
        
        return True


# Validate configuration on import
Config.validate()

