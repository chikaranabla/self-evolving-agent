"""Gemini API Provider for Self-Evolving Agent."""

import time
from typing import Optional, Dict, Any
import google.generativeai as genai

from config import Config
from utils.logger import setup_logger

logger = setup_logger(__name__)


class GeminiProvider:
    """Provider for Google Gemini API interactions."""
    
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        """Initialize Gemini provider.
        
        Args:
            api_key: Gemini API key. Defaults to Config.GEMINI_API_KEY.
            model_name: Model name. Defaults to Config.GEMINI_MODEL.
        """
        self.api_key = api_key or Config.GEMINI_API_KEY
        self.model_name = model_name or Config.GEMINI_MODEL
        
        if not self.api_key:
            raise ValueError("Gemini API key is required")
        
        # Configure Gemini
        genai.configure(api_key=self.api_key)
        
        # Initialize model
        self.model = genai.GenerativeModel(self.model_name)
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 0.1  # Minimum seconds between requests
        
        logger.info(f"Initialized Gemini provider with model: {self.model_name}")
    
    async def generate(
        self, 
        prompt: str, 
        temperature: Optional[float] = None,
        max_output_tokens: Optional[int] = None,
        retry_count: int = 3
    ) -> str:
        """Generate text using Gemini API.
        
        Args:
            prompt: The prompt to send to Gemini
            temperature: Sampling temperature (0-2)
            max_output_tokens: Maximum tokens in response
            retry_count: Number of retries on failure
        
        Returns:
            Generated text
        
        Raises:
            Exception: If generation fails after retries
        """
        temperature = temperature or Config.DEFAULT_TEMPERATURE
        max_output_tokens = max_output_tokens or Config.DEFAULT_MAX_TOKENS
        
        # Rate limiting
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            time.sleep(self.min_request_interval - elapsed)
        
        generation_config = genai.types.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        
        for attempt in range(retry_count):
            try:
                self.last_request_time = time.time()
                
                response = self.model.generate_content(
                    prompt,
                    generation_config=generation_config
                )
                
                if response.text:
                    logger.debug(f"Generated {len(response.text)} characters")
                    return response.text
                else:
                    logger.warning("Empty response from Gemini")
                    if attempt < retry_count - 1:
                        time.sleep(1 * (attempt + 1))
                        continue
                    return ""
                    
            except Exception as e:
                logger.error(f"Gemini API error (attempt {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    time.sleep(2 * (attempt + 1))
                else:
                    raise Exception(f"Failed to generate after {retry_count} attempts: {e}")
        
        return ""
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text.
        
        Args:
            text: Text to count tokens for
        
        Returns:
            Number of tokens
        """
        try:
            result = self.model.count_tokens(text)
            return result.total_tokens
        except Exception as e:
            logger.error(f"Error counting tokens: {e}")
            # Rough estimate: ~4 characters per token
            return len(text) // 4
    
    def extract_code(self, text: str) -> str:
        """Extract code from markdown code blocks.
        
        Args:
            text: Text potentially containing code blocks
        
        Returns:
            Extracted code or original text
        """
        # Look for ```python ... ``` or ``` ... ```
        if "```" in text:
            parts = text.split("```")
            if len(parts) >= 3:
                code_block = parts[1]
                # Remove language identifier if present
                lines = code_block.strip().split('\n')
                if lines[0].strip() in ['python', 'py', 'Python']:
                    code_block = '\n'.join(lines[1:])
                return code_block.strip()
        
        return text.strip()

