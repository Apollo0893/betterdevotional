"""
Content scheduler for the Daily Devotional Website.

This module provides scheduled and manual devotional generation with
failure handling, retry logic, and status tracking using APScheduler.
"""

import logging
import asyncio
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Dict, Any
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.job import Job

from src.config_manager import Config, ConfigManager
from src.topic_manager import TopicManager
from src.devotional_generator import DevotionalGenerator
from src.audio_synthesizer import AudioSynthesizer
from src.music_integrator import MusicIntegrator
from src.image_fetcher import ImageFetcher
from src.media_library import MediaLibrary
from src.models import GenerationStatus


logger = logging.getLogger(__name__)


class ContentScheduler:
    """Orchestrates scheduled and manual devotional generation."""
    
    def __init__(
        self,
        config_manager: ConfigManager,
        topic_manager: TopicManager,
        devotional_generator: DevotionalGenerator,
        audio_synthesizer: AudioSynthesizer,
        music_integrator: MusicIntegrator,
        image_fetcher: ImageFetcher,
        media_library: MediaLibrary
    ):
        """
        Initialize ContentScheduler with all required components.
        
        Args:
            config_manager: Configuration manager instance
            topic_manager: Topic manager instance
            devotional_generator: Devotional generator instance
            audio_synthesizer: Audio synthesizer instance
            music_integrator: Music integrator instance
            image_fetcher: Image fetcher instance
            media_library: Media library instance
        """
        self.config_manager = config_manager
        self.topic_manager = topic_manager
        self.devotional_generator = devotional_generator
        self.audio_synthesizer = audio_synthesizer
        self.music_integrator = music_integrator
        self.image_fetcher = image_fetcher
        self.media_library = media_library
        
        # Initialize scheduler
        self.scheduler = AsyncIOScheduler()
        
        # Generation status tracking
        self.current_status: Optional[GenerationStatus] = None
        self.retry_count: int = 0
        self.max_retries: int = 3
        
        # Temporary directory for intermediate files
        self.temp_dir = Path("/tmp/devotional_generation")
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def start(self) -> None:
        """Start scheduled task execution."""
        logger.info("Starting ContentScheduler")
        
        # Load configuration
        config = self.config_manager.load()
        
        # Schedule daily generation
        self.schedule_generation(config.generation_time)
        
        # Start the scheduler
        self.scheduler.start()
        
        logger.info(f"ContentScheduler started with generation time: {config.generation_time}")
    
    def stop(self) -> None:
        """Stop scheduler gracefully."""
        logger.info("Stopping ContentScheduler")
        
        if self.scheduler.running:
            self.scheduler.shutdown(wait=True)
        
        logger.info("ContentScheduler stopped")
    
    async def run_generation(self) -> None:
        """
        Execute complete devotional generation workflow.
        
        Orchestrates:
        1. Get topic from TopicManager for current date
        2. Generate devotional content using DevotionalGenerator
        3. Convert text to speech using AudioSynthesizer
        4. Integrate music using MusicIntegrator
        5. Fetch image using ImageFetcher
        6. Store complete devotional using MediaLibrary
        """
        job_id = f"generation_{datetime.now().isoformat()}"
        
        # Initialize status
        self.current_status = GenerationStatus(
            job_id=job_id,
            status="running",
            started_at=datetime.now(),
            completed_at=None,
            error_message=None,
            progress_percent=0
        )
        
        logger.info(f"Starting devotional generation workflow: {job_id}")
        
        try:
            # Load current configuration
            config = self.config_manager.load()
            current_date = date.today()
            
            # Step 1: Get topic for current date (10% progress)
            logger.info("Step 1/6: Retrieving topic for current date")
            topic = self.topic_manager.get_topic(current_date)
            logger.info(f"Topic for {current_date}: {topic}")
            self.current_status.progress_percent = 10
            
            # Step 2: Generate devotional content (30% progress)
            logger.info("Step 2/6: Generating devotional content")
            devotional = await self.devotional_generator.generate_devotional(
                topic=topic,
                length_minutes=config.devotional_length_minutes
            )
            logger.info(f"Generated devotional: {devotional.word_count()} words, {len(devotional.verses)} verses")
            self.current_status.progress_percent = 30
            
            # Step 3: Convert text to speech (50% progress)
            logger.info("Step 3/6: Converting text to speech")
            devotional_audio_path = self.temp_dir / f"devotional_{current_date.isoformat()}.wav"
            devotional_audio = self.audio_synthesizer.synthesize(
                text=devotional.text_content,
                voice=config.tts_voice,
                output_path=devotional_audio_path
            )
            logger.info(f"Generated audio: {devotional_audio.duration_seconds:.1f} seconds")
            self.current_status.progress_percent = 50
            
            # Step 4: Integrate music (70% progress)
            logger.info("Step 4/6: Integrating music")
            pre_songs, post_songs = self.music_integrator.select_songs(
                pre_count=config.music_pre_count,
                post_count=config.music_post_count
            )
            logger.info(f"Selected {len(pre_songs)} pre-songs and {len(post_songs)} post-songs")
            
            combined_audio_path = self.temp_dir / f"combined_{current_date.isoformat()}.mp3"
            combined_audio = self.music_integrator.combine_audio(
                pre_songs=pre_songs,
                devotional=devotional_audio_path,
                post_songs=post_songs,
                output=combined_audio_path
            )
            logger.info(f"Combined audio: {combined_audio.duration_seconds:.1f} seconds")
            self.current_status.progress_percent = 70
            
            # Step 5: Fetch image (85% progress)
            logger.info("Step 5/6: Fetching topic-appropriate image")
            image = await self.image_fetcher.fetch_image(
                topic=topic,
                keywords=[]
            )
            logger.info(f"Fetched image from source: {image.source}")
            self.current_status.progress_percent = 85
            
            # Step 6: Store complete devotional (100% progress)
            logger.info("Step 6/6: Storing devotional in media library")
            record = self.media_library.store_devotional(
                devotional=devotional,
                audio_path=combined_audio_path,
                image_path=image.path,
                config=config.to_dict()
            )
            logger.info(f"Stored devotional at: {record.audio_file.path}")
            self.current_status.progress_percent = 100
            
            # Mark as completed
            self.current_status.status = "completed"
            self.current_status.completed_at = datetime.now()
            
            # Reset retry count on success
            self.retry_count = 0
            
            logger.info(f"Successfully completed devotional generation: {job_id}")
        
        except Exception as e:
            error_msg = f"Devotional generation failed: {str(e)}"
            logger.error(error_msg, exc_info=True)
            
            # Update status
            self.current_status.status = "failed"
            self.current_status.error_message = error_msg
            self.current_status.completed_at = datetime.now()
            
            # Handle retry logic
            await self._handle_generation_failure(error_msg)
    
    async def _handle_generation_failure(self, error_message: str) -> None:
        """
        Handle generation failure with retry logic.
        
        Args:
            error_message: Error message from failed generation
        """
        self.retry_count += 1
        
        if self.retry_count <= self.max_retries:
            logger.warning(
                f"Generation failed (attempt {self.retry_count}/{self.max_retries}). "
                f"Scheduling retry in 30 minutes"
            )
            
            # Schedule retry after 30 minutes
            retry_time = datetime.now()
            retry_time = retry_time.replace(
                minute=(retry_time.minute + 30) % 60,
                second=0,
                microsecond=0
            )
            
            self.scheduler.add_job(
                self.run_generation,
                trigger='date',
                run_date=retry_time,
                id=f"retry_{self.retry_count}_{datetime.now().isoformat()}",
                replace_existing=False
            )
            
            logger.info(f"Retry scheduled for {retry_time}")
        else:
            logger.error(
                f"Generation failed after {self.max_retries} attempts. "
                f"Manual intervention required."
            )
            # Reset retry count for next day
            self.retry_count = 0
    
    def schedule_generation(self, time_str: str) -> None:
        """
        Schedule daily generation at specified time (HH:MM format).
        
        Args:
            time_str: Time in HH:MM format (e.g., "06:00")
        """
        # Parse time string
        hour, minute = map(int, time_str.split(':'))
        
        # Create cron trigger for daily execution
        trigger = CronTrigger(hour=hour, minute=minute)
        
        # Remove existing scheduled job if any
        if self.scheduler.get_job('daily_generation'):
            self.scheduler.remove_job('daily_generation')
        
        # Add new scheduled job
        self.scheduler.add_job(
            self.run_generation,
            trigger=trigger,
            id='daily_generation',
            name='Daily Devotional Generation',
            replace_existing=True
        )
        
        logger.info(f"Scheduled daily generation at {time_str}")
    
    def trigger_manual_generation(self) -> str:
        """
        Trigger immediate generation, return job ID for status tracking.
        
        Returns:
            Job ID string for tracking generation status
        """
        job_id = f"manual_{datetime.now().isoformat()}"
        
        logger.info(f"Triggering manual generation: {job_id}")
        
        # Add immediate job
        job = self.scheduler.add_job(
            self.run_generation,
            trigger='date',
            run_date=datetime.now(),
            id=job_id,
            name='Manual Devotional Generation',
            replace_existing=False
        )
        
        return job_id
    
    def get_generation_status(self) -> Optional[GenerationStatus]:
        """
        Get current generation status.
        
        Returns:
            GenerationStatus object or None if no generation in progress
        """
        return self.current_status
    
    def get_scheduled_jobs(self) -> list:
        """
        Get list of scheduled jobs.
        
        Returns:
            List of job information dictionaries
        """
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'name': job.name,
                'next_run_time': job.next_run_time.isoformat() if job.next_run_time else None,
                'trigger': str(job.trigger)
            })
        return jobs
