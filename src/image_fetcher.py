"""
Image fetching for the Daily Devotional Website.

This module retrieves topic-appropriate images from web sources (Unsplash, Pixabay)
with caching and fallback to default images.
"""

import logging
import hashlib
from pathlib import Path
from typing import List, Optional
import aiohttp
from src.models import ImageFile
from src.config_manager import Config


logger = logging.getLogger(__name__)


class ImageFetchError(Exception):
    """Raised when image fetching fails."""
    pass


class ImageFetcher:
    """Fetches topic-appropriate images from web sources."""
    
    def __init__(self, cache_dir: Path, config: Config):
        """
        Initialize with image cache directory.
        
        Args:
            cache_dir: Directory for caching downloaded images
            config: Configuration object with API keys
        """
        self.cache_dir = Path(cache_dir)
        self.config = config
        
        # Ensure cache directory exists
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Default image path
        self.default_image_path = self.cache_dir.parent / "default.jpg"
    
    async def fetch_image(self, topic: str, keywords: List[str] = None) -> ImageFile:
        """
        Fetch topic-appropriate image from web sources.
        
        Args:
            topic: Weekly devotional topic
            keywords: Additional search keywords
            
        Returns:
            ImageFile object with path and metadata
            
        Raises:
            ImageFetchError: If all sources fail, returns default image
        """
        if keywords is None:
            keywords = []
        
        logger.info(f"Fetching image for topic: {topic}")
        
        # Build search query
        search_query = f"{topic} {' '.join(keywords)} christian devotional"
        
        # Check cache first
        cached_image = self._check_cache(search_query)
        if cached_image:
            logger.info("Using cached image")
            return cached_image
        
        # Try Unsplash first
        if self.config.unsplash_api_key:
            try:
                image_url = await self._search_unsplash(search_query)
                if image_url:
                    image_file = await self._download_image(image_url, search_query, "unsplash")
                    return image_file
            except Exception as e:
                logger.warning(f"Unsplash fetch failed: {e}")
        
        # Try Pixabay second
        if self.config.pixabay_api_key:
            try:
                image_url = await self._search_pixabay(search_query)
                if image_url:
                    image_file = await self._download_image(image_url, search_query, "pixabay")
                    return image_file
            except Exception as e:
                logger.warning(f"Pixabay fetch failed: {e}")
        
        # Fall back to default image
        logger.warning("All image sources failed, using default image")
        return self._get_default_image()
    
    async def _search_unsplash(self, query: str) -> Optional[str]:
        """
        Search Unsplash API for free images.
        
        Args:
            query: Search query string
            
        Returns:
            Image URL if found, None otherwise
        """
        if not self.config.unsplash_api_key:
            return None
        
        logger.debug(f"Searching Unsplash for: {query}")
        
        try:
            url = "https://api.unsplash.com/search/photos"
            params = {
                "query": query,
                "per_page": 1,
                "orientation": "landscape"
            }
            headers = {
                "Authorization": f"Client-ID {self.config.unsplash_api_key}"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, headers=headers) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("results"):
                            image_url = data["results"][0]["urls"]["regular"]
                            logger.debug(f"Found Unsplash image: {image_url}")
                            return image_url
            
            return None
        
        except Exception as e:
            logger.error(f"Unsplash search error: {e}")
            return None
    
    async def _search_pixabay(self, query: str) -> Optional[str]:
        """
        Search Pixabay API for free images.
        
        Args:
            query: Search query string
            
        Returns:
            Image URL if found, None otherwise
        """
        if not self.config.pixabay_api_key:
            return None
        
        logger.debug(f"Searching Pixabay for: {query}")
        
        try:
            url = "https://pixabay.com/api/"
            params = {
                "key": self.config.pixabay_api_key,
                "q": query,
                "per_page": 3,
                "image_type": "photo",
                "orientation": "horizontal"
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("hits"):
                            image_url = data["hits"][0]["largeImageURL"]
                            logger.debug(f"Found Pixabay image: {image_url}")
                            return image_url
            
            return None
        
        except Exception as e:
            logger.error(f"Pixabay search error: {e}")
            return None
    
    async def _download_image(self, url: str, query: str, source: str) -> ImageFile:
        """
        Download image from URL and cache it.
        
        Args:
            url: Image URL
            query: Search query (for cache key)
            source: Source name (unsplash, pixabay)
            
        Returns:
            ImageFile object
        """
        logger.debug(f"Downloading image from {source}: {url}")
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    if response.status == 200:
                        image_data = await response.read()
                        
                        # Generate cache filename from query hash
                        cache_key = hashlib.md5(query.encode()).hexdigest()
                        cache_path = self.cache_dir / f"{cache_key}.jpg"
                        
                        # Save to cache
                        with open(cache_path, 'wb') as f:
                            f.write(image_data)
                        
                        logger.info(f"Downloaded and cached image: {cache_path.name}")
                        
                        return ImageFile(
                            path=cache_path,
                            source=source,
                            attribution=f"Image from {source}",
                            width=0,  # Would need to parse image to get dimensions
                            height=0
                        )
            
            raise ImageFetchError(f"Failed to download image: HTTP {response.status}")
        
        except Exception as e:
            error_msg = f"Failed to download image: {str(e)}"
            logger.error(error_msg)
            raise ImageFetchError(error_msg)
    
    def _check_cache(self, query: str) -> Optional[ImageFile]:
        """
        Check if image for query is already cached.
        
        Args:
            query: Search query string
            
        Returns:
            ImageFile if cached, None otherwise
        """
        cache_key = hashlib.md5(query.encode()).hexdigest()
        cache_path = self.cache_dir / f"{cache_key}.jpg"
        
        if cache_path.exists():
            logger.debug(f"Found cached image: {cache_path.name}")
            return ImageFile(
                path=cache_path,
                source="cache",
                attribution="Cached image",
                width=0,
                height=0
            )
        
        return None
    
    def _get_default_image(self) -> ImageFile:
        """
        Return path to default devotional image.
        
        Returns:
            ImageFile with default image path
        """
        # Ensure default image exists (create placeholder if needed)
        if not self.default_image_path.exists():
            logger.warning("Default image not found, creating placeholder")
            self._create_default_image()
        
        return ImageFile(
            path=self.default_image_path,
            source="default",
            attribution="Default devotional image",
            width=800,
            height=600
        )
    
    def _create_default_image(self) -> None:
        """Create a simple default image placeholder."""
        try:
            from PIL import Image, ImageDraw, ImageFont
            
            # Create a simple image with text
            img = Image.new('RGB', (800, 600), color=(70, 130, 180))  # Steel blue
            draw = ImageDraw.Draw(img)
            
            # Add text
            text = "Daily Devotional"
            # Use default font
            try:
                font = ImageFont.truetype("arial.ttf", 60)
            except:
                font = ImageFont.load_default()
            
            # Center text
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            position = ((800 - text_width) // 2, (600 - text_height) // 2)
            
            draw.text(position, text, fill=(255, 255, 255), font=font)
            
            # Save image
            img.save(self.default_image_path, 'JPEG')
            logger.info(f"Created default image: {self.default_image_path}")
        
        except Exception as e:
            logger.error(f"Failed to create default image: {e}")
            # Create empty file as fallback
            self.default_image_path.touch()
