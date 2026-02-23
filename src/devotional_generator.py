"""
Devotional content generator for the Daily Devotional Website.

This module generates devotional text content using the Ollama LLM,
including Bible verses and reflective content based on weekly topics.
"""

import logging
import re
from datetime import datetime, date
from typing import List
from src.ollama_client import OllamaClient, OllamaConnectionError
from src.topic_manager import TopicManager
from src.models import Devotional, BibleVerse
from src.config_manager import Config


logger = logging.getLogger(__name__)


class GenerationError(Exception):
    """Raised when devotional content generation fails."""
    pass


class DevotionalGenerator:
    """Generates devotional content using Ollama LLM."""
    
    def __init__(self, ollama_client: OllamaClient, topic_manager: TopicManager, config: Config):
        """
        Initialize DevotionalGenerator with dependencies.
        
        Args:
            ollama_client: OllamaClient instance for LLM communication
            topic_manager: TopicManager instance for topic retrieval
            config: Configuration object
        """
        self.ollama_client = ollama_client
        self.topic_manager = topic_manager
        self.config = config
    
    async def generate_devotional(self, topic: str, length_minutes: int) -> Devotional:
        """
        Generate devotional content for given topic and length.
        
        Args:
            topic: Weekly topic for devotional focus
            length_minutes: Target duration in minutes
            
        Returns:
            Devotional object with text, verses, and metadata
            
        Raises:
            OllamaConnectionError: If LLM connection fails after retries
            GenerationError: If content generation fails
        """
        logger.info(f"Starting devotional generation for topic: {topic}, length: {length_minutes} minutes")
        
        try:
            # Build prompt for LLM
            prompt = self._build_prompt(topic, length_minutes)
            
            # Call Ollama LLM
            content = await self.ollama_client.generate(prompt)
            
            # Extract Bible verses from content
            verses = self._extract_verses(content)
            
            # Validate minimum verse count
            if len(verses) < 10:
                logger.warning(f"Generated content has only {len(verses)} verses, minimum is 10")
                # Could retry or add more verses here
            
            # Create Devotional object
            devotional = Devotional(
                topic=topic,
                date=date.today(),
                text_content=content,
                verses=verses,
                generated_at=datetime.now(),
                length_minutes=length_minutes
            )
            
            logger.info(f"Successfully generated devotional with {len(verses)} verses, {devotional.word_count()} words")
            return devotional
        
        except OllamaConnectionError as e:
            logger.error(f"Ollama connection failed: {e}")
            raise
        
        except Exception as e:
            error_msg = f"Failed to generate devotional: {str(e)}"
            logger.error(error_msg)
            raise GenerationError(error_msg)
    
    def _build_prompt(self, topic: str, length_minutes: int) -> str:
        """
        Construct LLM prompt with topic and length requirements.
        
        Args:
            topic: Devotional topic
            length_minutes: Target duration in minutes
            
        Returns:
            Formatted prompt string
        """
        # Estimate word count: average speaking rate is ~150 words per minute
        target_words = length_minutes * 150
        
        prompt = f"""Generate a Christian devotional reflection on the topic: "{topic}"

Requirements:
- Target length: approximately {target_words} words ({length_minutes} minutes when read aloud)
- Include at least 10 Bible verses with their references (e.g., "John 3:16 - For God so loved...")
- Format Bible verses as: [Book Chapter:Verse - Text]
- Provide thoughtful, reflective content that encourages spiritual growth
- Include practical applications and prayer points
- Use a warm, encouraging tone

Please generate the devotional content now:"""
        
        return prompt
    
    def _extract_verses(self, content: str) -> List[BibleVerse]:
        """
        Parse Bible verses from generated content.
        
        Looks for patterns like:
        - [John 3:16 - For God so loved...]
        - John 3:16 - For God so loved...
        - John 3:16: For God so loved...
        
        Args:
            content: Generated devotional text
            
        Returns:
            List of BibleVerse objects
        """
        verses = []
        
        # Pattern to match Bible verses with various formats
        # Matches: Book Chapter:Verse - Text or Book Chapter:Verse: Text
        pattern = r'\[?([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s+(\d+):(\d+)\s*[-:]\s*([^\[\]]+?)(?:\]|(?=\[)|(?=\n\n)|$)'
        
        matches = re.finditer(pattern, content, re.MULTILINE)
        
        for match in matches:
            book = match.group(1).strip()
            chapter = match.group(2)
            verse_num = match.group(3)
            text = match.group(4).strip()
            
            # Clean up text (remove trailing punctuation artifacts)
            text = text.rstrip(']').strip()
            
            reference = f"{book} {chapter}:{verse_num}"
            
            verses.append(BibleVerse(
                reference=reference,
                text=text,
                translation="NIV"  # Default translation
            ))
        
        logger.debug(f"Extracted {len(verses)} Bible verses from content")
        return verses
