"""Logging utility for Self-Evolving Agent.

Note: All logging goes to stderr to avoid interfering with MCP stdio communication.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from config import Config


def setup_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """Set up a logger that writes to stderr.
    
    Args:
        name: Logger name
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        # Set level
        log_level = level or Config.LOG_LEVEL
        logger.setLevel(getattr(logging, log_level.upper()))
        
        # Create console handler that writes to stderr
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        
        # Add handler to logger
        logger.addHandler(console_handler)
    
    return logger


# Create default logger
logger = setup_logger('self_evolving_agent')

