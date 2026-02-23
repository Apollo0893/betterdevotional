"""
Data models for the Daily Devotional Website.

This module contains the core domain models used throughout the application,
including devotional content, audio files, images, and configuration data.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from pathlib import Path
from typing import List, Optional, Dict, Any


@dataclass
class BibleVerse:
    """Represents a single Bible verse."""
    reference: str  # e.g., "John 3:16"
    text: str
    translation: str = "NIV"
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "reference": self.reference,
            "text": self.text,
            "translation": self.translation
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BibleVerse":
        """Deserialize from dictionary."""
        return cls(
            reference=data["reference"],
            text=data["text"],
            translation=data.get("translation", "NIV")
        )


@dataclass
class Devotional:
    """Generated devotional content."""
    topic: str
    date: date
    text_content: str
    verses: List[BibleVerse]
    generated_at: datetime
    length_minutes: int
    
    def word_count(self) -> int:
        """Calculate word count of devotional text."""
        return len(self.text_content.split())
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "topic": self.topic,
            "date": self.date.isoformat(),
            "text_content": self.text_content,
            "verses": [v.to_dict() for v in self.verses],
            "generated_at": self.generated_at.isoformat(),
            "length_minutes": self.length_minutes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Devotional":
        """Deserialize from dictionary."""
        return cls(
            topic=data["topic"],
            date=date.fromisoformat(data["date"]),
            text_content=data["text_content"],
            verses=[BibleVerse.from_dict(v) for v in data["verses"]],
            generated_at=datetime.fromisoformat(data["generated_at"]),
            length_minutes=data["length_minutes"]
        )


@dataclass
class AudioFile:
    """Audio file metadata."""
    path: Path
    duration_seconds: float
    format: str  # e.g., "mp3", "wav"
    sample_rate: int = 44100
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "path": str(self.path),
            "duration_seconds": self.duration_seconds,
            "format": self.format,
            "sample_rate": self.sample_rate
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioFile":
        """Deserialize from dictionary."""
        return cls(
            path=Path(data["path"]),
            duration_seconds=data["duration_seconds"],
            format=data["format"],
            sample_rate=data.get("sample_rate", 44100)
        )


@dataclass
class ImageFile:
    """Image file metadata."""
    path: Path
    source: str  # e.g., "unsplash", "pixabay", "default"
    attribution: Optional[str] = None
    width: int = 0
    height: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "path": str(self.path),
            "source": self.source,
            "attribution": self.attribution,
            "width": self.width,
            "height": self.height
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ImageFile":
        """Deserialize from dictionary."""
        return cls(
            path=Path(data["path"]),
            source=data["source"],
            attribution=data.get("attribution"),
            width=data.get("width", 0),
            height=data.get("height", 0)
        )


@dataclass
class Voice:
    """TTS voice metadata."""
    id: str
    name: str
    language: str
    gender: str  # "male", "female", "neutral"
    sample_rate: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "language": self.language,
            "gender": self.gender,
            "sample_rate": self.sample_rate
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Voice":
        """Deserialize from dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            language=data["language"],
            gender=data["gender"],
            sample_rate=data["sample_rate"]
        )


@dataclass
class DevotionalRecord:
    """Complete devotional record with all assets."""
    devotional: Devotional
    audio_file: AudioFile
    image_file: ImageFile
    metadata_path: Path
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for API responses."""
        return {
            "date": self.devotional.date.isoformat(),
            "topic": self.devotional.topic,
            "text": self.devotional.text_content,
            "verses": [
                {"reference": v.reference, "text": v.text}
                for v in self.devotional.verses
            ],
            "audio_url": f"/media/{self.audio_file.path.name}",
            "image_url": f"/media/{self.image_file.path.name}",
            "duration": self.audio_file.duration_seconds,
            "generated_at": self.devotional.generated_at.isoformat(),
            "metadata_path": str(self.metadata_path)
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DevotionalRecord":
        """Deserialize from dictionary."""
        # Reconstruct devotional from embedded data
        devotional = Devotional(
            topic=data["topic"],
            date=date.fromisoformat(data["date"]),
            text_content=data["text"],
            verses=[
                BibleVerse(
                    reference=v["reference"],
                    text=v["text"],
                    translation=v.get("translation", "NIV")
                )
                for v in data["verses"]
            ],
            generated_at=datetime.fromisoformat(data["generated_at"]),
            length_minutes=data.get("length_minutes", 15)
        )
        
        # Extract audio file info from URL or path
        audio_path = data.get("audio_path", data.get("audio_url", ""))
        if audio_path.startswith("/media/"):
            audio_path = audio_path[7:]  # Remove /media/ prefix
        
        audio_file = AudioFile(
            path=Path(audio_path),
            duration_seconds=data["duration"],
            format=data.get("audio_format", "mp3"),
            sample_rate=data.get("sample_rate", 44100)
        )
        
        # Extract image file info from URL or path
        image_path = data.get("image_path", data.get("image_url", ""))
        if image_path.startswith("/media/"):
            image_path = image_path[7:]  # Remove /media/ prefix
        
        image_file = ImageFile(
            path=Path(image_path),
            source=data.get("image_source", "default"),
            attribution=data.get("image_attribution"),
            width=data.get("image_width", 0),
            height=data.get("image_height", 0)
        )
        
        metadata_path = Path(data.get("metadata_path", ""))
        
        return cls(
            devotional=devotional,
            audio_file=audio_file,
            image_file=image_file,
            metadata_path=metadata_path
        )


@dataclass
class GenerationStatus:
    """Status of devotional generation process."""
    job_id: str
    status: str  # "pending", "running", "completed", "failed"
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    progress_percent: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "job_id": self.job_id,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "error_message": self.error_message,
            "progress_percent": self.progress_percent
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GenerationStatus":
        """Deserialize from dictionary."""
        return cls(
            job_id=data["job_id"],
            status=data["status"],
            started_at=datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None,
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            error_message=data.get("error_message"),
            progress_percent=data.get("progress_percent", 0)
        )
