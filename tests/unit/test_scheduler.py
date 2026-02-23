"""
Unit tests for ContentScheduler.

Tests scheduler lifecycle, workflow orchestration, failure handling,
and status tracking.
"""

import pytest
import asyncio
from datetime import datetime, date, timedelta
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch, MagicMock

# Mock pydub before importing scheduler to avoid audioop dependency issue
import sys
sys.modules['pydub'] = MagicMock()
sys.modules['pydub.AudioSegment'] = MagicMock()

from src.scheduler import ContentScheduler
from src.config_manager import Config, ConfigManager
from src.topic_manager import TopicManager
from src.devotional_generator import DevotionalGenerator
from src.audio_synthesizer import AudioSynthesizer
from src.music_integrator import MusicIntegrator
from src.image_fetcher import ImageFetcher
from src.media_library import MediaLibrary
from src.models import Devotional, BibleVerse, AudioFile, ImageFile, DevotionalRecord


@pytest.fixture
def mock_config_manager():
    """Create mock ConfigManager."""
    manager = Mock(spec=ConfigManager)
    config = Config(
        generation_time="06:00",
        devotional_length_minutes=15,
        tts_voice="en_US-female-medium",
        music_pre_count=1,
        music_post_count=2
    )
    manager.load.return_value = config
    return manager


@pytest.fixture
def mock_topic_manager():
    """Create mock TopicManager."""
    manager = Mock(spec=TopicManager)
    manager.get_topic.return_value = "Faith and Trust"
    return manager


@pytest.fixture
def mock_devotional_generator():
    """Create mock DevotionalGenerator."""
    generator = Mock(spec=DevotionalGenerator)
    
    # Create sample devotional
    devotional = Devotional(
        topic="Faith and Trust",
        date=date.today(),
        text_content="Sample devotional content with reflections on faith.",
        verses=[
            BibleVerse(reference=f"John {i}:16", text=f"Sample verse {i}", translation="NIV")
            for i in range(1, 11)
        ],
        generated_at=datetime.now(),
        length_minutes=15
    )
    
    generator.generate_devotional = AsyncMock(return_value=devotional)
    return generator


@pytest.fixture
def mock_audio_synthesizer(tmp_path):
    """Create mock AudioSynthesizer."""
    synthesizer = Mock(spec=AudioSynthesizer)
    
    audio_file = AudioFile(
        path=tmp_path / "devotional.wav",
        duration_seconds=900.0,
        format="wav",
        sample_rate=22050
    )
    
    synthesizer.synthesize.return_value = audio_file
    return synthesizer


@pytest.fixture
def mock_music_integrator(tmp_path):
    """Create mock MusicIntegrator."""
    integrator = Mock(spec=MusicIntegrator)
    
    # Mock song selection
    integrator.select_songs.return_value = (
        [tmp_path / "song1.mp3"],
        [tmp_path / "song2.mp3", tmp_path / "song3.mp3"]
    )
    
    # Mock audio combination
    combined_audio = AudioFile(
        path=tmp_path / "combined.mp3",
        duration_seconds=1200.0,
        format="mp3",
        sample_rate=44100
    )
    integrator.combine_audio.return_value = combined_audio
    
    return integrator


@pytest.fixture
def mock_image_fetcher(tmp_path):
    """Create mock ImageFetcher."""
    fetcher = Mock(spec=ImageFetcher)
    
    image_file = ImageFile(
        path=tmp_path / "cover.jpg",
        source="unsplash",
        attribution="Test image",
        width=800,
        height=600
    )
    
    fetcher.fetch_image = AsyncMock(return_value=image_file)
    return fetcher


@pytest.fixture
def mock_media_library(tmp_path):
    """Create mock MediaLibrary."""
    library = Mock(spec=MediaLibrary)
    
    # Mock store_devotional
    record = Mock(spec=DevotionalRecord)
    audio_file_mock = Mock()
    audio_file_mock.path = tmp_path / "stored" / "devotional.mp3"
    record.audio_file = audio_file_mock
    library.store_devotional.return_value = record
    
    return library


@pytest.fixture
def scheduler(
    mock_config_manager,
    mock_topic_manager,
    mock_devotional_generator,
    mock_audio_synthesizer,
    mock_music_integrator,
    mock_image_fetcher,
    mock_media_library
):
    """Create ContentScheduler with mocked dependencies."""
    return ContentScheduler(
        config_manager=mock_config_manager,
        topic_manager=mock_topic_manager,
        devotional_generator=mock_devotional_generator,
        audio_synthesizer=mock_audio_synthesizer,
        music_integrator=mock_music_integrator,
        image_fetcher=mock_image_fetcher,
        media_library=mock_media_library
    )


class TestContentSchedulerLifecycle:
    """Test scheduler start and stop methods."""
    
    @pytest.mark.asyncio
    async def test_start_scheduler(self, scheduler):
        """Test starting the scheduler."""
        scheduler.start()
        
        assert scheduler.scheduler.running
        
        # Verify daily generation job is scheduled
        jobs = scheduler.scheduler.get_jobs()
        assert len(jobs) > 0
        assert any(job.id == 'daily_generation' for job in jobs)
        
        scheduler.stop()
    
    @pytest.mark.asyncio
    async def test_stop_scheduler(self, scheduler):
        """Test stopping the scheduler."""
        scheduler.start()
        assert scheduler.scheduler.running
        
        scheduler.stop()
        # Give it a moment to fully stop
        await asyncio.sleep(0.1)
        assert not scheduler.scheduler.running
    
    @pytest.mark.asyncio
    async def test_schedule_generation_time(self, scheduler):
        """Test scheduling generation at specific time."""
        scheduler.start()
        
        # Schedule for 8:30 AM
        scheduler.schedule_generation("08:30")
        
        # Verify job is scheduled
        job = scheduler.scheduler.get_job('daily_generation')
        assert job is not None
        assert job.name == 'Daily Devotional Generation'
        
        scheduler.stop()


class TestWorkflowOrchestration:
    """Test complete generation workflow."""
    
    @pytest.mark.asyncio
    async def test_run_generation_success(
        self,
        scheduler,
        mock_topic_manager,
        mock_devotional_generator,
        mock_audio_synthesizer,
        mock_music_integrator,
        mock_image_fetcher,
        mock_media_library
    ):
        """Test successful generation workflow."""
        await scheduler.run_generation()
        
        # Verify all steps were called
        mock_topic_manager.get_topic.assert_called_once()
        mock_devotional_generator.generate_devotional.assert_called_once()
        mock_audio_synthesizer.synthesize.assert_called_once()
        mock_music_integrator.select_songs.assert_called_once()
        mock_music_integrator.combine_audio.assert_called_once()
        mock_image_fetcher.fetch_image.assert_called_once()
        mock_media_library.store_devotional.assert_called_once()
        
        # Verify status
        status = scheduler.get_generation_status()
        assert status is not None
        assert status.status == "completed"
        assert status.progress_percent == 100
        assert status.error_message is None
    
    @pytest.mark.asyncio
    async def test_run_generation_uses_correct_config(
        self,
        scheduler,
        mock_config_manager,
        mock_devotional_generator,
        mock_audio_synthesizer,
        mock_music_integrator
    ):
        """Test that generation uses configuration values."""
        await scheduler.run_generation()
        
        config = mock_config_manager.load()
        
        # Verify devotional generator uses config length
        mock_devotional_generator.generate_devotional.assert_called_once()
        call_args = mock_devotional_generator.generate_devotional.call_args
        assert call_args.kwargs['length_minutes'] == config.devotional_length_minutes
        
        # Verify audio synthesizer uses config voice
        mock_audio_synthesizer.synthesize.assert_called_once()
        call_args = mock_audio_synthesizer.synthesize.call_args
        assert call_args.kwargs['voice'] == config.tts_voice
        
        # Verify music integrator uses config counts
        mock_music_integrator.select_songs.assert_called_once()
        call_args = mock_music_integrator.select_songs.call_args
        assert call_args.kwargs['pre_count'] == config.music_pre_count
        assert call_args.kwargs['post_count'] == config.music_post_count
    
    @pytest.mark.asyncio
    async def test_run_generation_progress_tracking(self, scheduler):
        """Test that progress is tracked during generation."""
        await scheduler.run_generation()
        
        status = scheduler.get_generation_status()
        assert status is not None
        assert status.progress_percent == 100
        assert status.started_at is not None
        assert status.completed_at is not None


class TestFailureHandling:
    """Test failure handling and retry logic."""
    
    @pytest.mark.asyncio
    async def test_generation_failure_updates_status(
        self,
        scheduler,
        mock_devotional_generator
    ):
        """Test that generation failure updates status correctly."""
        # Make generation fail
        mock_devotional_generator.generate_devotional.side_effect = Exception("LLM connection failed")
        
        await scheduler.run_generation()
        
        status = scheduler.get_generation_status()
        assert status is not None
        assert status.status == "failed"
        assert status.error_message is not None
        assert "LLM connection failed" in status.error_message
    
    @pytest.mark.asyncio
    async def test_failure_schedules_retry(
        self,
        scheduler,
        mock_devotional_generator
    ):
        """Test that failure schedules retry after 30 minutes."""
        scheduler.start()
        
        # Make generation fail
        mock_devotional_generator.generate_devotional.side_effect = Exception("Test failure")
        
        await scheduler.run_generation()
        
        # Verify retry was scheduled
        jobs = scheduler.scheduler.get_jobs()
        retry_jobs = [job for job in jobs if 'retry' in job.id]
        assert len(retry_jobs) > 0
        
        # Verify retry count incremented
        assert scheduler.retry_count == 1
        
        scheduler.stop()
    
    @pytest.mark.asyncio
    async def test_max_retries_reached(
        self,
        scheduler,
        mock_devotional_generator
    ):
        """Test that retries stop after max attempts."""
        scheduler.start()
        
        # Make generation fail
        mock_devotional_generator.generate_devotional.side_effect = Exception("Test failure")
        
        # Simulate 3 failed attempts
        for i in range(3):
            await scheduler.run_generation()
        
        # Verify retry count is at max
        assert scheduler.retry_count == 3
        
        # One more failure should reset retry count
        await scheduler.run_generation()
        assert scheduler.retry_count == 0
        
        scheduler.stop()
    
    @pytest.mark.asyncio
    async def test_successful_generation_resets_retry_count(
        self,
        scheduler,
        mock_devotional_generator
    ):
        """Test that successful generation resets retry count."""
        scheduler.retry_count = 2
        
        # Make generation succeed
        devotional = Devotional(
            topic="Test",
            date=date.today(),
            text_content="Test content",
            verses=[BibleVerse(reference=f"John {i}:1", text="Test", translation="NIV") for i in range(10)],
            generated_at=datetime.now(),
            length_minutes=15
        )
        mock_devotional_generator.generate_devotional.return_value = devotional
        
        await scheduler.run_generation()
        
        # Verify retry count was reset
        assert scheduler.retry_count == 0


class TestManualGeneration:
    """Test manual generation trigger."""
    
    @pytest.mark.asyncio
    async def test_trigger_manual_generation(self, scheduler):
        """Test triggering manual generation."""
        scheduler.start()
        
        job_id = scheduler.trigger_manual_generation()
        
        # Verify job ID format
        assert job_id.startswith("manual_")
        
        # Verify job was scheduled
        job = scheduler.scheduler.get_job(job_id)
        assert job is not None
        assert job.name == 'Manual Devotional Generation'
        
        scheduler.stop()
    
    @pytest.mark.asyncio
    async def test_manual_generation_returns_unique_job_ids(self, scheduler):
        """Test that each manual trigger gets unique job ID."""
        scheduler.start()
        
        job_id1 = scheduler.trigger_manual_generation()
        job_id2 = scheduler.trigger_manual_generation()
        
        assert job_id1 != job_id2
        
        scheduler.stop()


class TestStatusTracking:
    """Test generation status tracking."""
    
    def test_get_generation_status_initially_none(self, scheduler):
        """Test that status is None before any generation."""
        status = scheduler.get_generation_status()
        assert status is None
    
    @pytest.mark.asyncio
    async def test_get_generation_status_during_generation(self, scheduler):
        """Test getting status during generation."""
        await scheduler.run_generation()
        
        status = scheduler.get_generation_status()
        assert status is not None
        assert status.job_id is not None
        assert status.status in ["running", "completed", "failed"]
    
    @pytest.mark.asyncio
    async def test_get_scheduled_jobs(self, scheduler):
        """Test getting list of scheduled jobs."""
        scheduler.start()
        
        jobs = scheduler.get_scheduled_jobs()
        assert isinstance(jobs, list)
        assert len(jobs) > 0
        
        # Verify job structure
        job = jobs[0]
        assert 'id' in job
        assert 'name' in job
        assert 'next_run_time' in job
        assert 'trigger' in job
        
        scheduler.stop()


class TestCronScheduling:
    """Test cron-based scheduling."""
    
    @pytest.mark.asyncio
    async def test_default_schedule_6am(self, scheduler):
        """Test default schedule is 6:00 AM."""
        scheduler.start()
        
        job = scheduler.scheduler.get_job('daily_generation')
        assert job is not None
        
        # Verify trigger is cron-based
        trigger = job.trigger
        assert hasattr(trigger, 'fields')
        
        scheduler.stop()
    
    @pytest.mark.asyncio
    async def test_reschedule_generation_time(self, scheduler):
        """Test rescheduling to different time."""
        scheduler.start()
        
        # Initial schedule
        scheduler.schedule_generation("06:00")
        job1 = scheduler.scheduler.get_job('daily_generation')
        
        # Reschedule
        scheduler.schedule_generation("20:00")
        job2 = scheduler.scheduler.get_job('daily_generation')
        
        # Verify job was replaced
        assert job2 is not None
        
        scheduler.stop()
