"""
Ollama LLM client for the Daily Devotional Website.

This module provides async communication with the Ollama LLM API with
exponential backoff retry logic and comprehensive error handling.
"""

import asyncio
import logging
from typing import Optional
import aiohttp


logger = logging.getLogger(__name__)


class OllamaConnectionError(Exception):
    """Raised when connection to Ollama LLM fails after retries."""
    pass


class OllamaClient:
    """Client for communicating with Ollama LLM API."""
    
    def __init__(self, ollama_url: str, model: str = "llama2", timeout: int = 120):
        """
        Initialize OllamaClient with connection parameters.
        
        Args:
            ollama_url: Base URL for Ollama API (e.g., "http://192.168.0.57:11434")
            model: Model name to use (default: "llama2")
            timeout: Request timeout in seconds (default: 120)
        """
        self.ollama_url = ollama_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.api_endpoint = f"{self.ollama_url}/api/generate"
    
    async def _call_ollama(self, prompt: str, retries: int = 3) -> str:
        """
        Call Ollama LLM with exponential backoff retry logic.
        
        Args:
            prompt: Text prompt to send to the LLM
            retries: Maximum number of retry attempts (default: 3)
            
        Returns:
            Generated text response from the LLM
            
        Raises:
            OllamaConnectionError: If all retry attempts fail
        """
        delays = [1, 2, 4]  # Exponential backoff delays in seconds
        last_error = None
        
        for attempt in range(retries):
            try:
                logger.info(f"Ollama API call attempt {attempt + 1}/{retries}")
                logger.debug(f"Endpoint: {self.api_endpoint}, Model: {self.model}")
                
                # Prepare request payload
                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False
                }
                
                # Make async HTTP request
                timeout_obj = aiohttp.ClientTimeout(total=self.timeout)
                async with aiohttp.ClientSession(timeout=timeout_obj) as session:
                    async with session.post(self.api_endpoint, json=payload) as response:
                        if response.status == 200:
                            data = await response.json()
                            generated_text = data.get('response', '')
                            
                            if not generated_text:
                                raise OllamaConnectionError("Empty response from Ollama")
                            
                            logger.info(f"Ollama API call successful (attempt {attempt + 1})")
                            return generated_text
                        else:
                            error_text = await response.text()
                            raise OllamaConnectionError(
                                f"HTTP {response.status}: {error_text}"
                            )
            
            except asyncio.TimeoutError as e:
                last_error = f"Request timeout after {self.timeout} seconds"
                logger.error(f"Attempt {attempt + 1} failed: {last_error}")
            
            except aiohttp.ClientError as e:
                last_error = f"Connection error: {str(e)}"
                logger.error(f"Attempt {attempt + 1} failed: {last_error}")
            
            except OllamaConnectionError as e:
                last_error = str(e)
                logger.error(f"Attempt {attempt + 1} failed: {last_error}")
            
            except Exception as e:
                last_error = f"Unexpected error: {str(e)}"
                logger.error(f"Attempt {attempt + 1} failed: {last_error}")
            
            # Wait before retry (except on last attempt)
            if attempt < retries - 1:
                delay = delays[attempt]
                logger.info(f"Waiting {delay} seconds before retry...")
                await asyncio.sleep(delay)
        
        # All retries failed
        error_msg = f"Failed to connect to Ollama LLM after {retries} attempts. Last error: {last_error}"
        logger.critical(error_msg)
        raise OllamaConnectionError(error_msg)
    
    async def generate(self, prompt: str) -> str:
        """
        Generate text from prompt using Ollama LLM.
        
        Args:
            prompt: Text prompt for generation
            
        Returns:
            Generated text response
            
        Raises:
            OllamaConnectionError: If generation fails after retries
        """
        return await self._call_ollama(prompt)
