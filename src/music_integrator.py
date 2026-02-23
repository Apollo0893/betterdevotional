"""
Music integration for the Daily Devotional Website.

This module handles music selection and audio concatenation for devotional
content, combining pre-devotional music, devotional audio, and post-devotional music.
"""

import logging
import random
from pathlib import Path
from typing import List, Tuple
from pydub import AudioSegment
from src.models import AudioFile
from src.config_manager import Config


logger = logging.getLogger(__name__)


class MusicLibraryError(Exception):
    """Raised when music library access fails."""
    pass


class AudioProcessingError(Exception):
    """Raised when audio concatenation fails."""
    pass


class MusicIntegrator:
    """Selects and combines music with devotional audio."""
    
    def __init__(self, music_folder: Path, config: Config):
        """
        Initialize with music library path.
        
        Args:
            music_folder: Path to folder containing music files
            config: Configuration object
        """
        self.music_folder = Path(music_folder)
        self.config = config
        
        # Supported audio formats
        self.supported_formats = {'.mp3', '.wav', '.ogg', '.flac', '.m4a'}
    
    def select_songs(self, pre_count: int, post_count: int) -> Tuple[List[Path], List[Path]]:
        """
        Select random songs for pre and post devotional.
        
        Args:
            pre_count: Number of songs before devotional (typically 1)
            post_count: Number of songs after devotional
            
        Returns:
            Tuple of (pre_songs, post_songs) file paths
        """
        logger.info(f"Selecting {pre_count} pre-devotional and {post_count} post-devotional songs")
        
        try:
            # Get available songs
            available_songs = self.get_available_songs()
            
            if not available_songs:
                logger.warning("No music files found in music folder")
                return ([], [])
            
            # Select random songs for pre-devotional
            pre_songs = []
            if pre_count > 0 and len(available_songs) > 0:
                pre_songs = random.sample(
                    available_songs,
                    min(pre_count, len(available_songs))
                )
            
            # Select random songs for post-devotional (different from pre)
            post_songs = []
            if post_count > 0:
                remaining_songs = [s for s in available_songs if s not in pre_songs]
                if remaining_songs:
                    post_songs = random.sample(
                        remaining_songs,
                        min(post_count, len(remaining_songs))
                    )
                elif available_songs:
                    # If not enough unique songs, allow repeats
                    post_songs = random.sample(
                        available_songs,
                        min(post_count, len(available_songs))
                    )
            
            logger.info(f"Selected {len(pre_songs)} pre and {len(post_songs)} post songs")
            return (pre_songs, post_songs)
        
        except Exception as e:
            error_msg = f"Failed to select songs: {str(e)}"
            logger.error(error_msg)
            raise MusicLibraryError(error_msg)
    
    def combine_audio(
        self,
        pre_songs: List[Path],
        devotional: Path,
        post_songs: List[Path],
        output: Path
    ) -> AudioFile:
        """
        Concatenate music and devotional into single audio file.
        
        Uses pydub for audio manipulation with crossfade transitions.
        
        Args:
            pre_songs: List of pre-devotional music file paths
            devotional: Path to devotional audio file
            post_songs: List of post-devotional music file paths
            output: Output file path
            
        Returns:
            AudioFile object with combined audio
            
        Raises:
            AudioProcessingError: If concatenation fails
        """
        logger.info(f"Combining audio: {len(pre_songs)} pre + devotional + {len(post_songs)} post")
        
        try:
            # Start with empty audio
            combined = AudioSegment.empty()
            
            # Add pre-devotional music
            for song_path in pre_songs:
                logger.debug(f"Adding pre-devotional song: {song_path.name}")
                song = self._load_audio(song_path)
                if combined:
                    # Crossfade between songs (2 seconds)
                    combined = combined.append(song, crossfade=2000)
                else:
                    combined = song
            
            # Add devotional audio
            logger.debug(f"Adding devotional audio: {devotional.name}")
            devotional_audio = self._load_audio(devotional)
            if combined:
                # Crossfade into devotional (2 seconds)
                combined = combined.append(devotional_audio, crossfade=2000)
            else:
                combined = devotional_audio
            
            # Add post-devotional music
            for song_path in post_songs:
                logger.debug(f"Adding post-devotional song: {song_path.name}")
                song = self._load_audio(song_path)
                # Crossfade between segments (2 seconds)
                combined = combined.append(song, crossfade=2000)
            
            # Ensure output directory exists
            output.parent.mkdir(parents=True, exist_ok=True)
            
            # Export combined audio
            logger.debug(f"Exporting combined audio to: {output}")
            combined.export(str(output), format="mp3", bitrate="192k")
            
            # Calculate duration
            duration_seconds = len(combined) / 1000.0  # pydub uses milliseconds
            
            # Create AudioFile object
            audio_file = AudioFile(
                path=output,
                duration_seconds=duration_seconds,
                format="mp3",
                sample_rate=44100
            )
            
            logger.info(f"Successfully combined audio: {duration_seconds:.1f} seconds")
            return audio_file
        
        except Exception as e:
            error_msg = f"Failed to combine audio: {str(e)}"
            logger.error(error_msg)
            raise AudioProcessingError(error_msg)
    
    def get_available_songs(self) -> List[Path]:
        """
        List all valid audio files in music folder.
        
        Returns:
            List of Path objects for music files
        """
        if not self.music_folder.exists():
            logger.warning(f"Music folder does not exist: {self.music_folder}")
            return []
        
        if not self.music_folder.is_dir():
            logger.warning(f"Music folder is not a directory: {self.music_folder}")
            return []
        
        songs = []
        for file_path in self.music_folder.iterdir():
            if file_path.is_file() and file_path.suffix.lower() in self.supported_formats:
                songs.append(file_path)
        
        logger.debug(f"Found {len(songs)} music files in {self.music_folder}")
        return songs
    
    def _load_audio(self, file_path: Path) -> AudioSegment:
        """
        Load audio file using pydub.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            AudioSegment object
            
        Raises:
            AudioProcessingError: If file cannot be loaded
        """
        try:
            # Determine format from extension
            format_map = {
                '.mp3': 'mp3',
                '.wav': 'wav',
                '.ogg': 'ogg',
                '.flac': 'flac',
                '.m4a': 'm4a'
            }
            
            file_format = format_map.get(file_path.suffix.lower(), 'mp3')
            audio = AudioSegment.from_file(str(file_path), format=file_format)
            
            return audio
        
        except Exception as e:
            error_msg = f"Failed to load audio file {file_path}: {str(e)}"
            logger.error(error_msg)
            raise AudioProcessingError(error_msg)
