"""
Topic management for the Daily Devotional Website.

This module provides topic assignment and retrieval functionality for weekly
devotional topics, with YAML-based persistent storage.
"""

from datetime import date, timedelta
from pathlib import Path
from typing import Dict, Optional
import yaml


class TopicManager:
    """Manages weekly topic assignments for devotional generation."""
    
    def __init__(self, storage_path: Path):
        """
        Initialize TopicManager with topic storage file.
        
        Args:
            storage_path: Path to the YAML topic storage file
        """
        self.storage_path = Path(storage_path)
        self._ensure_storage_exists()
    
    def _ensure_storage_exists(self) -> None:
        """Ensure storage file and parent directory exist."""
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.storage_path.exists():
            # Create default storage file
            default_data = {
                'topics': {},
                'default_topic': 'Daily Reflection and Prayer'
            }
            with open(self.storage_path, 'w') as f:
                yaml.safe_dump(default_data, f, default_flow_style=False)
    
    def set_topic(self, week_start: date, topic: str) -> None:
        """
        Assign topic to a specific week.
        
        Args:
            week_start: Monday date for the week (should be a Monday)
            topic: Topic string for the week
            
        Raises:
            ValueError: If week_start is not a Monday
        """
        # Ensure week_start is a Monday
        if week_start.weekday() != 0:
            raise ValueError("week_start must be a Monday")
        
        # Load current topics
        data = self._load_storage()
        
        # Store topic with ISO format date as key
        data['topics'][week_start.isoformat()] = topic
        
        # Save updated topics
        self._save_storage(data)
    
    def get_topic(self, date_val: date) -> str:
        """
        Get topic for given date.
        
        Args:
            date_val: Date to get topic for
            
        Returns:
            Assigned topic or default if none assigned
        """
        week_start = self._get_week_start(date_val)
        data = self._load_storage()
        
        # Look up topic by week start date
        topic = data['topics'].get(week_start.isoformat())
        
        if topic:
            return topic
        
        # Return default topic if none assigned
        return self._get_default_topic()
    
    def get_topics(self, weeks_ahead: int = 4) -> Dict[date, str]:
        """
        Get topic assignments for next N weeks.
        
        Args:
            weeks_ahead: Number of weeks to retrieve (default 4)
            
        Returns:
            Dictionary mapping week start dates to topics
        """
        data = self._load_storage()
        result = {}
        
        # Get current week start
        current_week = self._get_week_start(date.today())
        
        # Iterate through next N weeks
        for i in range(weeks_ahead):
            week_date = current_week + timedelta(weeks=i)
            topic = data['topics'].get(week_date.isoformat())
            
            if topic:
                result[week_date] = topic
            else:
                result[week_date] = self._get_default_topic()
        
        return result
    
    def _get_week_start(self, date_val: date) -> date:
        """
        Calculate week start (Monday) for given date.
        
        Args:
            date_val: Date to calculate week start for
            
        Returns:
            Monday date for the week containing date_val
        """
        # weekday() returns 0 for Monday, 6 for Sunday
        days_since_monday = date_val.weekday()
        week_start = date_val - timedelta(days=days_since_monday)
        return week_start
    
    def _get_default_topic(self) -> str:
        """
        Return default topic when none assigned.
        
        Returns:
            Default topic string
        """
        data = self._load_storage()
        return data.get('default_topic', 'Daily Reflection and Prayer')
    
    def _load_storage(self) -> Dict:
        """Load topics from YAML storage file."""
        with open(self.storage_path, 'r') as f:
            data = yaml.safe_load(f)
        
        if data is None:
            return {'topics': {}, 'default_topic': 'Daily Reflection and Prayer'}
        
        # Ensure required keys exist
        if 'topics' not in data:
            data['topics'] = {}
        if 'default_topic' not in data:
            data['default_topic'] = 'Daily Reflection and Prayer'
        
        return data
    
    def _save_storage(self, data: Dict) -> None:
        """Save topics to YAML storage file."""
        with open(self.storage_path, 'w') as f:
            yaml.safe_dump(data, f, default_flow_style=False, sort_keys=False)
