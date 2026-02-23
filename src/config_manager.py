"""
Configuration management for the Daily Devotional Website.

This module provides configuration loading, saving, validation, and update
functionality using YAML files for persistent storage.
"""

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Any, List, Optional
import yaml
import re


@dataclass
class Config:
    """Configuration settings for the Daily Devotional Website."""
    
    # LLM settings
    ollama_url: str = "http://192.168.0.57:11434"
    ollama_model: str = "ollama3"
    
    # Devotional settings
    devotional_length_minutes: int = 15
    default_topic: str = "Daily Reflection and Prayer"
    
    # TTS settings
    tts_engine: str = "coqui"
    tts_voice: str = "en_US-female-medium"
    
    # Music settings
    music_folder: str = "/data/music"
    music_pre_count: int = 1
    music_post_count: int = 2
    
    # Scheduling
    generation_time: str = "06:00"
    
    # Storage paths
    media_library_path: str = "/data/devotionals"
    image_cache_path: str = "/data/images"
    
    # Image fetching
    unsplash_api_key: Optional[str] = None
    pixabay_api_key: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """Create config from dictionary."""
        # Filter out keys that aren't in the dataclass
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
        filtered_data = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered_data)


class ConfigManager:
    """Manages configuration loading, saving, validation, and updates."""
    
    def __init__(self, config_path: Path):
        """
        Initialize ConfigManager with configuration file path.
        
        Args:
            config_path: Path to the YAML configuration file
        """
        self.config_path = Path(config_path)
    
    def load(self) -> Config:
        """
        Load configuration from file with validation.
        
        Returns:
            Config object with loaded settings
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is invalid YAML
            ConfigValidationError: If config values are invalid
        """
        if not self.config_path.exists():
            # Return defaults if file doesn't exist
            return self.get_defaults()
        
        with open(self.config_path, 'r') as f:
            data = yaml.safe_load(f)
        
        if data is None:
            return self.get_defaults()
        
        config = Config.from_dict(data)
        
        # Validate loaded config
        errors = self.validate(config)
        if errors:
            raise ConfigValidationError(f"Invalid configuration: {', '.join(errors)}")
        
        return config
    
    def save(self, config: Config) -> None:
        """
        Save configuration to file.
        
        Args:
            config: Config object to save
            
        Raises:
            ConfigValidationError: If config values are invalid
        """
        # Validate before saving
        errors = self.validate(config)
        if errors:
            raise ConfigValidationError(f"Invalid configuration: {', '.join(errors)}")
        
        # Ensure parent directory exists
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to dict and save as YAML
        with open(self.config_path, 'w') as f:
            yaml.safe_dump(config.to_dict(), f, default_flow_style=False, sort_keys=False)
    
    def update(self, updates: Dict[str, Any]) -> Config:
        """
        Update specific configuration values with validation.
        
        Args:
            updates: Dictionary of configuration keys and new values
            
        Returns:
            Updated Config object
            
        Raises:
            ConfigValidationError: If updated values are invalid
        """
        # Load current config
        config = self.load()
        
        # Apply updates
        config_dict = config.to_dict()
        config_dict.update(updates)
        
        # Create new config with updates
        new_config = Config.from_dict(config_dict)
        
        # Validate updated config
        errors = self.validate(new_config)
        if errors:
            raise ConfigValidationError(f"Invalid configuration: {', '.join(errors)}")
        
        # Save updated config
        self.save(new_config)
        
        return new_config
    
    def validate(self, config: Config) -> List[str]:
        """
        Validate configuration values.
        
        Args:
            config: Config object to validate
            
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Validate devotional_length_minutes
        if config.devotional_length_minutes < 1:
            errors.append("devotional_length_minutes must be positive")
        if config.devotional_length_minutes > 120:
            errors.append("devotional_length_minutes must be 120 or less")
        
        # Validate generation_time format (HH:MM)
        time_pattern = re.compile(r'^([0-1][0-9]|2[0-3]):[0-5][0-9]$')
        if not time_pattern.match(config.generation_time):
            errors.append("generation_time must be in HH:MM format (00:00 to 23:59)")
        
        # Validate music counts
        if config.music_pre_count < 0:
            errors.append("music_pre_count must be non-negative")
        if config.music_post_count < 0:
            errors.append("music_post_count must be non-negative")
        
        # Validate ollama_url format
        if not config.ollama_url.startswith(('http://', 'https://')):
            errors.append("ollama_url must start with http:// or https://")
        
        # Validate tts_engine
        valid_engines = ['coqui', 'piper']
        if config.tts_engine not in valid_engines:
            errors.append(f"tts_engine must be one of: {', '.join(valid_engines)}")
        
        # Validate paths are not empty
        if not config.music_folder:
            errors.append("music_folder cannot be empty")
        if not config.media_library_path:
            errors.append("media_library_path cannot be empty")
        if not config.image_cache_path:
            errors.append("image_cache_path cannot be empty")
        
        # Validate default_topic is not empty
        if not config.default_topic or not config.default_topic.strip():
            errors.append("default_topic cannot be empty")
        
        return errors
    
    def get_defaults(self) -> Config:
        """
        Return default configuration values.
        
        Returns:
            Config object with default settings
        """
        return Config()


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""
    pass
