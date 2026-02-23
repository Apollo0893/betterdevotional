"""Logging configuration for the Daily Devotional Website."""

import logging
import logging.handlers
from pathlib import Path
from typing import Optional


def setup_logging(
    log_dir: Optional[Path] = None,
    log_level: str = "INFO",
    log_to_console: bool = True
) -> None:
    """
    Configure logging for the application.
    
    Args:
        log_dir: Directory for log files. If None, uses /data/logs or ./logs
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_to_console: Whether to also log to console
    """
    # Determine log directory
    if log_dir is None:
        log_dir = Path("/data/logs") if Path("/data").exists() else Path("./logs")
    
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "devotional.log"
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=100 * 1024 * 1024,  # 100MB
        backupCount=30,  # 30 days retention
        encoding="utf-8"
    )
    file_handler.setLevel(getattr(logging, log_level.upper()))
    
    # Console handler
    if log_to_console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, log_level.upper()))
        root_logger.addHandler(console_handler)
    
    # Formatter
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(formatter)
    if log_to_console:
        console_handler.setFormatter(formatter)
    
    root_logger.addHandler(file_handler)
    
    logging.info("Logging configured: level=%s, file=%s", log_level, log_file)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)
