"""
Text-to-speech audio synthesizer for the Daily Devotional Website.

This module provides text-to-speech conversion using Coqui TTS or piper-tts
with multiple voice options and duration estimation.
"""

import logging
from pathlib import Path
from typing import List
from src.models import AudioFile, Voice
from src.config_manager import Config


logger = logging.getLogger(__name__)


class TTSError(Exception):
    """Raised when text-to-speech synthesis fails."""
    pass


class AudioSynthesizer:
    """Converts text to speech audio files."""
    
    def __init__(self, tts_engine: str, config: Config):
        """
        Initialize TTS engine with configuration.
        
        Args:
            tts_engine: TTS engine to use ("coqui" or "piper")
            config: Configuration object
        """
        self.tts_engine = tts_engine
        self.config = config
        self.tts = None
        
        # Initialize TTS engine
        self._initialize_engine()
    
    def _initialize_engine(self) -> None:
        """Initialize the selected TTS engine."""
        try:
            if self.tts_engine == "coqui":
                self._initialize_coqui()
            elif self.tts_engine == "piper":
                self._initialize_piper()
            else:
                raise TTSError(f"Unsupported TTS engine: {self.tts_engine}")
            
            logger.info(f"Initialized {self.tts_engine} TTS engine")
        
        except Exception as e:
            error_msg = f"Failed to initialize TTS engine: {str(e)}"
            logger.error(error_msg)
            raise TTSError(error_msg)
    
    def _initialize_coqui(self) -> None:
        """Initialize Coqui TTS engine."""
        try:
            from TTS.api import TTS
            # Use a default model - can be configured later
            self.tts = TTS(model_name="tts_models/en/ljspeech/tacotron2-DDC")
            logger.debug("Coqui TTS initialized with tacotron2-DDC model")
        except ImportError:
            raise TTSError("Coqui TTS not installed. Install with: pip install TTS")
        except Exception as e:
            raise TTSError(f"Failed to initialize Coqui TTS: {str(e)}")
    
    def _initialize_piper(self) -> None:
        """Initialize piper-tts engine."""
        # Piper TTS initialization would go here
        # For now, we'll use a placeholder
        logger.warning("Piper TTS not yet implemented, using mock")
        self.tts = "piper_mock"
    
    def synthesize(self, text: str, voice: str, output_path: Path) -> AudioFile:
        """
        Convert text to speech audio file.
        
        Args:
            text: Devotional text content
            voice: Selected voice identifier
            output_path: Destination for audio file
            
        Returns:
            AudioFile object with path and duration
            
        Raises:
            TTSError: If synthesis fails
        """
        logger.info(f"Synthesizing audio with voice: {voice}")
        logger.debug(f"Text length: {len(text)} characters, Output: {output_path}")
        
        try:
            # Ensure output directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Synthesize based on engine
            if self.tts_engine == "coqui":
                self._synthesize_coqui(text, output_path)
            elif self.tts_engine == "piper":
                self._synthesize_piper(text, voice, output_path)
            else:
                raise TTSError(f"Unsupported TTS engine: {self.tts_engine}")
            
            # Estimate duration
            duration = self.estimate_duration(text, voice)
            
            # Create AudioFile object
            audio_file = AudioFile(
                path=output_path,
                duration_seconds=duration,
                format="wav",
                sample_rate=22050
            )
            
            logger.info(f"Successfully synthesized audio: {duration:.1f} seconds")
            return audio_file
        
        except Exception as e:
            error_msg = f"Failed to synthesize audio: {str(e)}"
            logger.error(error_msg)
            raise TTSError(error_msg)
    
    def _synthesize_coqui(self, text: str, output_path: Path) -> None:
        """Synthesize using Coqui TTS."""
        self.tts.tts_to_file(text=text, file_path=str(output_path))
    
    def _synthesize_piper(self, text: str, voice: str, output_path: Path) -> None:
        """Synthesize using piper-tts."""
        # Piper synthesis would go here
        # For now, create a placeholder file
        output_path.touch()
        logger.warning("Piper TTS synthesis not yet implemented")
    
    def list_voices(self) -> List[Voice]:
        """
        Return available TTS voices with metadata.
        
        Returns:
            List of Voice objects
        """
        # Predefined voice list - in production, this would query the TTS engine
        voices = [
            Voice(
                id="en_US-female-medium",
                name="English Female (Medium)",
                language="en_US",
                gender="female",
                sample_rate=22050
            ),
            Voice(
                id="en_US-male-medium",
                name="English Male (Medium)",
                language="en_US",
                gender="male",
                sample_rate=22050
            ),
            Voice(
                id="en_US-neutral-medium",
                name="English Neutral (Medium)",
                language="en_US",
                gender="neutral",
                sample_rate=22050
            )
        ]
        
        logger.debug(f"Available voices: {len(voices)}")
        return voices
    
    def estimate_duration(self, text: str, voice: str) -> float:
        """
        Estimate audio duration in seconds for given text.
        
        Uses average speaking rate of 150 words per minute.
        
        Args:
            text: Text to estimate duration for
            voice: Voice identifier (not used in basic estimation)
            
        Returns:
            Estimated duration in seconds
        """
        word_count = len(text.split())
        words_per_minute = 150
        duration_minutes = word_count / words_per_minute
        duration_seconds = duration_minutes * 60
        
        logger.debug(f"Estimated duration: {duration_seconds:.1f}s for {word_count} words")
        return duration_seconds
