"""
Media library management for the Daily Devotional Website.

This module provides storage and retrieval of devotional content with
Jellyfin-compatible folder structure and metadata generation.
"""

import json
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any
import logging

from mutagen.mp3 import MP3
from mutagen.id3 import ID3, TIT2, TDRC, COMM, APIC, TPE1, TALB
from PIL import Image

from .models import Devotional, AudioFile, ImageFile, DevotionalRecord, BibleVerse

logger = logging.getLogger(__name__)


class MediaLibrary:
    """Manages devotional media storage with Jellyfin-compatible organization."""
    
    def __init__(self, base_path: Path, jellyfin_url: Optional[str] = None, 
                 jellyfin_api_key: Optional[str] = None):
        """Initialize MediaLibrary with base storage path."""
        self.base_path = Path(base_path)
        self.jellyfin_url = jellyfin_url
        self.jellyfin_api_key = jellyfin_api_key
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"MediaLibrary initialized at {self.base_path}")
    
    def store_devotional(self, devotional: Devotional, audio_path: Path, 
                        image_path: Path, config: Optional[Dict[str, Any]] = None) -> "DevotionalRecord":
        """Store devotional with Jellyfin-compatible organization."""
        try:
            devotional_date = devotional.date
            year_folder = self.base_path / str(devotional_date.year)
            month_folder = year_folder / f"{devotional_date.month:02d}"
            date_folder = month_folder / devotional_date.isoformat()
            date_folder.mkdir(parents=True, exist_ok=True)
            
            target_audio = date_folder / "devotional.mp3"
            target_image = date_folder / "cover.jpg"
            target_text = date_folder / "text.txt"
            target_metadata = date_folder / "devotional.json"
            
            shutil.copy2(audio_path, target_audio)
            self._copy_and_optimize_image(image_path, target_image)
            
            with open(target_text, 'w', encoding='utf-8') as f:
                f.write(devotional.text_content)
            
            audio_duration = self._get_audio_duration(target_audio)
            
            audio_file = AudioFile(
                path=target_audio,
                duration_seconds=audio_duration,
                format="mp3",
                sample_rate=44100
            )
            
            image_file = ImageFile(
                path=target_image,
                source="stored",
                width=0,
                height=0
            )
            
            self._embed_audio_metadata(devotional, target_audio, target_image)
            self.generate_metadata(devotional, audio_file, image_file, target_metadata, config)
            
            record = DevotionalRecord(
                devotional=devotional,
                audio_file=audio_file,
                image_file=image_file,
                metadata_path=target_metadata
            )
            
            if self.jellyfin_url and self.jellyfin_api_key:
                self._refresh_jellyfin_library()
            
            logger.info(f"Successfully stored devotional for {devotional_date}")
            return record
            
        except Exception as e:
            logger.error(f"Failed to store devotional: {e}")
            raise StorageError(f"Failed to store devotional: {e}")
    
    def get_devotional(self, devotional_date: date) -> Optional["DevotionalRecord"]:
        """Retrieve devotional by date."""
        try:
            date_folder = self._get_date_folder(devotional_date)
            
            if not date_folder.exists():
                return None
            
            metadata_path = date_folder / "devotional.json"
            if not metadata_path.exists():
                return None
            
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            
            devotional = Devotional(
                topic=metadata["topic"],
                date=date.fromisoformat(metadata["date"]),
                text_content=metadata["text_content"],
                verses=[
                    BibleVerse(
                        reference=v["reference"],
                        text=v["text"],
                        translation=v.get("translation", "NIV")
                    )
                    for v in metadata["verses"]
                ],
                generated_at=datetime.fromisoformat(metadata["generated_at"]),
                length_minutes=metadata["devotional_length_minutes"]
            )
            
            audio_path = date_folder / "devotional.mp3"
            audio_file = AudioFile(
                path=audio_path,
                duration_seconds=metadata["duration_seconds"],
                format="mp3",
                sample_rate=44100
            )
            
            image_path = date_folder / "cover.jpg"
            image_file = ImageFile(
                path=image_path,
                source=metadata.get("image_source", "stored"),
                attribution=metadata.get("image_attribution"),
                width=0,
                height=0
            )
            
            return DevotionalRecord(
                devotional=devotional,
                audio_file=audio_file,
                image_file=image_file,
                metadata_path=metadata_path
            )
            
        except Exception as e:
            logger.error(f"Failed to retrieve devotional for {devotional_date}: {e}")
            return None
    
    def get_week_devotionals(self, week_start: date) -> List["DevotionalRecord"]:
        """Retrieve all devotionals for a week."""
        devotionals = []
        for day_offset in range(7):
            devotional_date = week_start + timedelta(days=day_offset)
            record = self.get_devotional(devotional_date)
            if record:
                devotionals.append(record)
        return devotionals
    
    def list_available_weeks(self) -> List[date]:
        """List all weeks with devotionals."""
        weeks = set()
        try:
            for year_folder in sorted(self.base_path.iterdir()):
                if not year_folder.is_dir() or not year_folder.name.isdigit():
                    continue
                for month_folder in sorted(year_folder.iterdir()):
                    if not month_folder.is_dir() or not month_folder.name.isdigit():
                        continue
                    for date_folder in sorted(month_folder.iterdir()):
                        if not date_folder.is_dir():
                            continue
                        try:
                            devotional_date = date.fromisoformat(date_folder.name)
                            week_start = devotional_date - timedelta(days=devotional_date.weekday())
                            weeks.add(week_start)
                        except ValueError:
                            continue
            return sorted(list(weeks))
        except Exception as e:
            logger.error(f"Failed to list available weeks: {e}")
            return []
    
    def generate_metadata(self, devotional: Devotional, audio_file: AudioFile,
                         image_file: ImageFile, output_path: Path,
                         config: Optional[Dict[str, Any]] = None) -> None:
        """Generate JSON sidecar metadata file."""
        metadata = {
            "date": devotional.date.isoformat(),
            "topic": devotional.topic,
            "generated_at": devotional.generated_at.isoformat(),
            "duration_seconds": audio_file.duration_seconds,
            "voice": config.get("tts_voice", "unknown") if config else "unknown",
            "devotional_length_minutes": devotional.length_minutes,
            "music_pre_count": config.get("music_pre_count", 1) if config else 1,
            "music_post_count": config.get("music_post_count", 2) if config else 2,
            "verses": [
                {
                    "reference": v.reference,
                    "text": v.text,
                    "translation": getattr(v, 'translation', 'NIV')
                }
                for v in devotional.verses
            ],
            "text_content": devotional.text_content,
            "image_source": image_file.source,
            "image_attribution": image_file.attribution,
            "config_snapshot": config if config else {}
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
    
    def _embed_audio_metadata(self, devotional: Devotional, audio_path: Path, 
                             image_path: Path) -> None:
        """Embed metadata in audio file using mutagen."""
        try:
            try:
                audio = MP3(audio_path, ID3=ID3)
                audio.add_tags()
            except:
                audio = MP3(audio_path)
                audio.add_tags()
            
            audio.tags.add(TIT2(encoding=3, text=f"Daily Devotional - {devotional.topic}"))
            audio.tags.add(TDRC(encoding=3, text=devotional.date.isoformat()))
            audio.tags.add(TPE1(encoding=3, text="Daily Devotional"))
            audio.tags.add(TALB(encoding=3, text=f"Devotionals {devotional.date.year}"))
            audio.tags.add(COMM(encoding=3, lang='eng', desc='Topic', text=devotional.topic))
            
            if image_path.exists():
                with open(image_path, 'rb') as img_file:
                    image_data = img_file.read()
                audio.tags.add(
                    APIC(
                        encoding=3,
                        mime='image/jpeg',
                        type=3,
                        desc='Cover',
                        data=image_data
                    )
                )
            
            audio.save()
        except Exception as e:
            logger.error(f"Failed to embed audio metadata: {e}")
    
    def _copy_and_optimize_image(self, source_path: Path, target_path: Path) -> None:
        """Copy and optimize image for storage."""
        try:
            with Image.open(source_path) as img:
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                max_size = (1920, 1080)
                if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)
                img.save(target_path, 'JPEG', quality=85, optimize=True)
        except Exception as e:
            logger.error(f"Failed to optimize image: {e}")
            shutil.copy2(source_path, target_path)
    
    def _get_audio_duration(self, audio_path: Path) -> float:
        """Get audio file duration in seconds."""
        try:
            audio = MP3(audio_path)
            return audio.info.length
        except Exception as e:
            logger.error(f"Failed to get audio duration: {e}")
            return 0.0
    
    def _get_date_folder(self, devotional_date: date) -> Path:
        """Get path to date folder for a devotional."""
        year_folder = self.base_path / str(devotional_date.year)
        month_folder = year_folder / f"{devotional_date.month:02d}"
        date_folder = month_folder / devotional_date.isoformat()
        return date_folder
    
    def _refresh_jellyfin_library(self) -> None:
        """Trigger Jellyfin library refresh via API."""
        if not self.jellyfin_url or not self.jellyfin_api_key:
            return
        try:
            import requests
            url = f"{self.jellyfin_url}/Library/Refresh"
            headers = {"X-Emby-Token": self.jellyfin_api_key}
            response = requests.post(url, headers=headers, timeout=5)
            if response.status_code == 204:
                logger.info("Triggered Jellyfin library refresh")
        except Exception as e:
            logger.warning(f"Failed to refresh Jellyfin library: {e}")


class StorageError(Exception):
    """Raised when storage operations fail."""
    pass
