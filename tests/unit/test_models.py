"""
Unit tests for data models.

Tests serialization, deserialization, and core functionality of all data models.
"""

import pytest
from datetime import datetime, date
from pathlib import Path

from src.models import (
    BibleVerse,
    Devotional,
    AudioFile,
    ImageFile,
    Voice,
    DevotionalRecord,
    GenerationStatus
)


class TestBibleVerse:
    """Tests for BibleVerse model."""
    
    def test_to_dict(self):
        """Test BibleVerse serialization."""
        verse = BibleVerse(
            reference="John 3:16",
            text="For God so loved the world...",
            translation="NIV"
        )
        
        data = verse.to_dict()
        
        assert data["reference"] == "John 3:16"
        assert data["text"] == "For God so loved the world..."
        assert data["translation"] == "NIV"
    
    def test_from_dict(self):
        """Test BibleVerse deserialization."""
        data = {
            "reference": "Psalm 23:1",
            "text": "The Lord is my shepherd...",
            "translation": "ESV"
        }
        
        verse = BibleVerse.from_dict(data)
        
        assert verse.reference == "Psalm 23:1"
        assert verse.text == "The Lord is my shepherd..."
        assert verse.translation == "ESV"
    
    def test_from_dict_default_translation(self):
        """Test BibleVerse deserialization with default translation."""
        data = {
            "reference": "Romans 8:28",
            "text": "And we know that in all things..."
        }
        
        verse = BibleVerse.from_dict(data)
        
        assert verse.translation == "NIV"
    
    def test_roundtrip(self):
        """Test BibleVerse serialization roundtrip."""
        original = BibleVerse(
            reference="Hebrews 11:1",
            text="Now faith is confidence...",
            translation="NIV"
        )
        
        data = original.to_dict()
        restored = BibleVerse.from_dict(data)
        
        assert restored.reference == original.reference
        assert restored.text == original.text
        assert restored.translation == original.translation


class TestDevotional:
    """Tests for Devotional model."""
    
    def test_word_count(self):
        """Test word count calculation."""
        devotional = Devotional(
            topic="Faith",
            date=date(2024, 1, 15),
            text_content="This is a test devotional with ten words here.",
            verses=[],
            generated_at=datetime(2024, 1, 15, 6, 0, 0),
            length_minutes=15
        )
        
        assert devotional.word_count() == 9
    
    def test_word_count_empty(self):
        """Test word count with empty text."""
        devotional = Devotional(
            topic="Faith",
            date=date(2024, 1, 15),
            text_content="",
            verses=[],
            generated_at=datetime(2024, 1, 15, 6, 0, 0),
            length_minutes=15
        )
        
        # Empty string split returns [], so count is 0
        assert devotional.word_count() == 0
    
    def test_to_dict(self):
        """Test Devotional serialization."""
        verses = [
            BibleVerse("John 3:16", "For God so loved...", "NIV"),
            BibleVerse("Psalm 23:1", "The Lord is my shepherd...", "NIV")
        ]
        
        devotional = Devotional(
            topic="Love and Grace",
            date=date(2024, 1, 15),
            text_content="Today we reflect on love...",
            verses=verses,
            generated_at=datetime(2024, 1, 15, 6, 0, 0),
            length_minutes=15
        )
        
        data = devotional.to_dict()
        
        assert data["topic"] == "Love and Grace"
        assert data["date"] == "2024-01-15"
        assert data["text_content"] == "Today we reflect on love..."
        assert len(data["verses"]) == 2
        assert data["verses"][0]["reference"] == "John 3:16"
        assert data["generated_at"] == "2024-01-15T06:00:00"
        assert data["length_minutes"] == 15
    
    def test_from_dict(self):
        """Test Devotional deserialization."""
        data = {
            "topic": "Hope",
            "date": "2024-01-16",
            "text_content": "Hope is the anchor...",
            "verses": [
                {"reference": "Romans 8:28", "text": "And we know...", "translation": "NIV"}
            ],
            "generated_at": "2024-01-16T06:00:00",
            "length_minutes": 20
        }
        
        devotional = Devotional.from_dict(data)
        
        assert devotional.topic == "Hope"
        assert devotional.date == date(2024, 1, 16)
        assert devotional.text_content == "Hope is the anchor..."
        assert len(devotional.verses) == 1
        assert devotional.verses[0].reference == "Romans 8:28"
        assert devotional.generated_at == datetime(2024, 1, 16, 6, 0, 0)
        assert devotional.length_minutes == 20
    
    def test_roundtrip(self):
        """Test Devotional serialization roundtrip."""
        original = Devotional(
            topic="Faith and Trust",
            date=date(2024, 1, 15),
            text_content="Faith is the substance...",
            verses=[
                BibleVerse("Hebrews 11:1", "Now faith is...", "NIV"),
                BibleVerse("Proverbs 3:5", "Trust in the Lord...", "NIV")
            ],
            generated_at=datetime(2024, 1, 15, 6, 0, 0),
            length_minutes=15
        )
        
        data = original.to_dict()
        restored = Devotional.from_dict(data)
        
        assert restored.topic == original.topic
        assert restored.date == original.date
        assert restored.text_content == original.text_content
        assert len(restored.verses) == len(original.verses)
        assert restored.generated_at == original.generated_at
        assert restored.length_minutes == original.length_minutes


class TestAudioFile:
    """Tests for AudioFile model."""
    
    def test_to_dict(self):
        """Test AudioFile serialization."""
        audio = AudioFile(
            path=Path("/data/devotionals/2024/01/2024-01-15/devotional.mp3"),
            duration_seconds=900.5,
            format="mp3",
            sample_rate=44100
        )
        
        data = audio.to_dict()
        
        # Path is converted to string, which may use OS-specific separators
        assert Path(data["path"]) == Path("/data/devotionals/2024/01/2024-01-15/devotional.mp3")
        assert data["duration_seconds"] == 900.5
        assert data["format"] == "mp3"
        assert data["sample_rate"] == 44100
    
    def test_from_dict(self):
        """Test AudioFile deserialization."""
        data = {
            "path": "/data/audio/test.wav",
            "duration_seconds": 120.0,
            "format": "wav",
            "sample_rate": 48000
        }
        
        audio = AudioFile.from_dict(data)
        
        assert audio.path == Path("/data/audio/test.wav")
        assert audio.duration_seconds == 120.0
        assert audio.format == "wav"
        assert audio.sample_rate == 48000
    
    def test_from_dict_default_sample_rate(self):
        """Test AudioFile deserialization with default sample rate."""
        data = {
            "path": "/data/audio/test.mp3",
            "duration_seconds": 180.0,
            "format": "mp3"
        }
        
        audio = AudioFile.from_dict(data)
        
        assert audio.sample_rate == 44100
    
    def test_roundtrip(self):
        """Test AudioFile serialization roundtrip."""
        original = AudioFile(
            path=Path("/data/test.mp3"),
            duration_seconds=300.0,
            format="mp3",
            sample_rate=44100
        )
        
        data = original.to_dict()
        restored = AudioFile.from_dict(data)
        
        assert restored.path == original.path
        assert restored.duration_seconds == original.duration_seconds
        assert restored.format == original.format
        assert restored.sample_rate == original.sample_rate


class TestImageFile:
    """Tests for ImageFile model."""
    
    def test_to_dict(self):
        """Test ImageFile serialization."""
        image = ImageFile(
            path=Path("/data/images/cover.jpg"),
            source="unsplash",
            attribution="Photo by John Doe",
            width=1920,
            height=1080
        )
        
        data = image.to_dict()
        
        # Path is converted to string, which may use OS-specific separators
        assert Path(data["path"]) == Path("/data/images/cover.jpg")
        assert data["source"] == "unsplash"
        assert data["attribution"] == "Photo by John Doe"
        assert data["width"] == 1920
        assert data["height"] == 1080
    
    def test_from_dict(self):
        """Test ImageFile deserialization."""
        data = {
            "path": "/data/images/test.png",
            "source": "pixabay",
            "attribution": "Photo by Jane Smith",
            "width": 1280,
            "height": 720
        }
        
        image = ImageFile.from_dict(data)
        
        assert image.path == Path("/data/images/test.png")
        assert image.source == "pixabay"
        assert image.attribution == "Photo by Jane Smith"
        assert image.width == 1280
        assert image.height == 720
    
    def test_from_dict_defaults(self):
        """Test ImageFile deserialization with default values."""
        data = {
            "path": "/data/images/default.jpg",
            "source": "default"
        }
        
        image = ImageFile.from_dict(data)
        
        assert image.attribution is None
        assert image.width == 0
        assert image.height == 0
    
    def test_roundtrip(self):
        """Test ImageFile serialization roundtrip."""
        original = ImageFile(
            path=Path("/data/test.jpg"),
            source="unsplash",
            attribution="Test Photo",
            width=800,
            height=600
        )
        
        data = original.to_dict()
        restored = ImageFile.from_dict(data)
        
        assert restored.path == original.path
        assert restored.source == original.source
        assert restored.attribution == original.attribution
        assert restored.width == original.width
        assert restored.height == original.height


class TestVoice:
    """Tests for Voice model."""
    
    def test_to_dict(self):
        """Test Voice serialization."""
        voice = Voice(
            id="en_US-female-medium",
            name="English Female (Medium)",
            language="en_US",
            gender="female",
            sample_rate=22050
        )
        
        data = voice.to_dict()
        
        assert data["id"] == "en_US-female-medium"
        assert data["name"] == "English Female (Medium)"
        assert data["language"] == "en_US"
        assert data["gender"] == "female"
        assert data["sample_rate"] == 22050
    
    def test_from_dict(self):
        """Test Voice deserialization."""
        data = {
            "id": "en_US-male-low",
            "name": "English Male (Low)",
            "language": "en_US",
            "gender": "male",
            "sample_rate": 24000
        }
        
        voice = Voice.from_dict(data)
        
        assert voice.id == "en_US-male-low"
        assert voice.name == "English Male (Low)"
        assert voice.language == "en_US"
        assert voice.gender == "male"
        assert voice.sample_rate == 24000
    
    def test_roundtrip(self):
        """Test Voice serialization roundtrip."""
        original = Voice(
            id="en_US-neutral",
            name="English Neutral",
            language="en_US",
            gender="neutral",
            sample_rate=22050
        )
        
        data = original.to_dict()
        restored = Voice.from_dict(data)
        
        assert restored.id == original.id
        assert restored.name == original.name
        assert restored.language == original.language
        assert restored.gender == original.gender
        assert restored.sample_rate == original.sample_rate


class TestDevotionalRecord:
    """Tests for DevotionalRecord model."""
    
    def test_to_dict(self):
        """Test DevotionalRecord serialization for API response."""
        devotional = Devotional(
            topic="Faith",
            date=date(2024, 1, 15),
            text_content="Today we reflect...",
            verses=[
                BibleVerse("John 3:16", "For God so loved...", "NIV")
            ],
            generated_at=datetime(2024, 1, 15, 6, 0, 0),
            length_minutes=15
        )
        
        audio = AudioFile(
            path=Path("devotional.mp3"),
            duration_seconds=900.0,
            format="mp3"
        )
        
        image = ImageFile(
            path=Path("cover.jpg"),
            source="unsplash"
        )
        
        record = DevotionalRecord(
            devotional=devotional,
            audio_file=audio,
            image_file=image,
            metadata_path=Path("/data/devotionals/2024/01/2024-01-15/devotional.json")
        )
        
        data = record.to_dict()
        
        assert data["date"] == "2024-01-15"
        assert data["topic"] == "Faith"
        assert data["text"] == "Today we reflect..."
        assert len(data["verses"]) == 1
        assert data["verses"][0]["reference"] == "John 3:16"
        assert data["audio_url"] == "/media/devotional.mp3"
        assert data["image_url"] == "/media/cover.jpg"
        assert data["duration"] == 900.0
        assert data["generated_at"] == "2024-01-15T06:00:00"
    
    def test_from_dict(self):
        """Test DevotionalRecord deserialization."""
        data = {
            "date": "2024-01-15",
            "topic": "Hope",
            "text": "Hope is the anchor...",
            "verses": [
                {"reference": "Romans 8:28", "text": "And we know..."}
            ],
            "audio_url": "/media/devotional.mp3",
            "image_url": "/media/cover.jpg",
            "duration": 900.0,
            "generated_at": "2024-01-15T06:00:00",
            "metadata_path": "/data/devotionals/2024/01/2024-01-15/devotional.json"
        }
        
        record = DevotionalRecord.from_dict(data)
        
        assert record.devotional.date == date(2024, 1, 15)
        assert record.devotional.topic == "Hope"
        assert record.devotional.text_content == "Hope is the anchor..."
        assert len(record.devotional.verses) == 1
        assert record.audio_file.path == Path("devotional.mp3")
        assert record.audio_file.duration_seconds == 900.0
        assert record.image_file.path == Path("cover.jpg")
        assert record.metadata_path == Path("/data/devotionals/2024/01/2024-01-15/devotional.json")


class TestGenerationStatus:
    """Tests for GenerationStatus model."""
    
    def test_to_dict(self):
        """Test GenerationStatus serialization."""
        status = GenerationStatus(
            job_id="job-123",
            status="running",
            started_at=datetime(2024, 1, 15, 6, 0, 0),
            completed_at=None,
            error_message=None,
            progress_percent=50
        )
        
        data = status.to_dict()
        
        assert data["job_id"] == "job-123"
        assert data["status"] == "running"
        assert data["started_at"] == "2024-01-15T06:00:00"
        assert data["completed_at"] is None
        assert data["error_message"] is None
        assert data["progress_percent"] == 50
    
    def test_from_dict(self):
        """Test GenerationStatus deserialization."""
        data = {
            "job_id": "job-456",
            "status": "completed",
            "started_at": "2024-01-15T06:00:00",
            "completed_at": "2024-01-15T06:15:00",
            "error_message": None,
            "progress_percent": 100
        }
        
        status = GenerationStatus.from_dict(data)
        
        assert status.job_id == "job-456"
        assert status.status == "completed"
        assert status.started_at == datetime(2024, 1, 15, 6, 0, 0)
        assert status.completed_at == datetime(2024, 1, 15, 6, 15, 0)
        assert status.error_message is None
        assert status.progress_percent == 100
    
    def test_from_dict_with_error(self):
        """Test GenerationStatus deserialization with error."""
        data = {
            "job_id": "job-789",
            "status": "failed",
            "started_at": "2024-01-15T06:00:00",
            "completed_at": "2024-01-15T06:05:00",
            "error_message": "Connection timeout",
            "progress_percent": 25
        }
        
        status = GenerationStatus.from_dict(data)
        
        assert status.status == "failed"
        assert status.error_message == "Connection timeout"
    
    def test_roundtrip(self):
        """Test GenerationStatus serialization roundtrip."""
        original = GenerationStatus(
            job_id="job-999",
            status="pending",
            started_at=None,
            completed_at=None,
            error_message=None,
            progress_percent=0
        )
        
        data = original.to_dict()
        restored = GenerationStatus.from_dict(data)
        
        assert restored.job_id == original.job_id
        assert restored.status == original.status
        assert restored.started_at == original.started_at
        assert restored.completed_at == original.completed_at
        assert restored.error_message == original.error_message
        assert restored.progress_percent == original.progress_percent
