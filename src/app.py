"""
Flask web application for the Daily Devotional Website.

This module provides the REST API endpoints for devotional playback,
archive access, configuration management, and system status.
"""

import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

from flask import Flask, jsonify, request, send_from_directory, Response
from flask_cors import CORS

from src.config_manager import ConfigManager, ConfigValidationError
from src.topic_manager import TopicManager
from src.media_library import MediaLibrary
from src.scheduler import ContentScheduler
from src.audio_synthesizer import AudioSynthesizer
from src.devotional_generator import DevotionalGenerator
from src.music_integrator import MusicIntegrator
from src.image_fetcher import ImageFetcher
from src.ollama_client import OllamaClient
from src.logging_config import setup_logging


# Initialize logging
setup_logging()
logger = logging.getLogger(__name__)


def create_app(config_path: str = "/data/config/config.yaml",
               topics_path: str = "/data/config/topics.yaml",
               media_path: str = "/data/devotionals") -> Flask:
    """
    Create and configure Flask application.
    
    Args:
        config_path: Path to configuration file
        topics_path: Path to topics storage file
        media_path: Path to media library storage
        
    Returns:
        Configured Flask application
    """
    app = Flask(__name__, static_folder='static')
    
    # Enable CORS for frontend development
    CORS(app)
    
    # Initialize components
    config_manager = ConfigManager(Path(config_path))
    topic_manager = TopicManager(Path(topics_path))
    
    # Load configuration
    config = config_manager.load()
    
    # Initialize media library with Jellyfin integration
    media_library = MediaLibrary(
        base_path=Path(media_path),
        jellyfin_url="http://192.168.0.67:8096",
        jellyfin_api_key="5b8cc581a77f4ac1a25a6f69c78b43b6"
    )
    
    # Initialize generation components
    ollama_client = OllamaClient(config.ollama_url, config.ollama_model)
    devotional_generator = DevotionalGenerator(ollama_client, topic_manager, config)
    audio_synthesizer = AudioSynthesizer(config.tts_engine, config)
    music_integrator = MusicIntegrator(Path(config.music_folder), config)
    image_fetcher = ImageFetcher(Path(config.image_cache_path), config)
    
    # Initialize scheduler
    scheduler = ContentScheduler(
        config_manager=config_manager,
        topic_manager=topic_manager,
        devotional_generator=devotional_generator,
        audio_synthesizer=audio_synthesizer,
        music_integrator=music_integrator,
        image_fetcher=image_fetcher,
        media_library=media_library
    )
    
    # Store components in app context
    app.config['config_manager'] = config_manager
    app.config['topic_manager'] = topic_manager
    app.config['media_library'] = media_library
    app.config['scheduler'] = scheduler
    app.config['audio_synthesizer'] = audio_synthesizer
    
    # ========== Devotional Endpoints ==========
    
    @app.route('/api/devotional/today', methods=['GET'])
    def get_today_devotional():
        """Get current devotional (most recent, not future)."""
        try:
            # Find most recent devotional that's not in the future
            current_date = date.today()
            record = media_library.get_devotional(current_date)
            
            # If today's doesn't exist, search backwards
            if not record:
                for days_back in range(1, 30):
                    check_date = current_date - timedelta(days=days_back)
                    record = media_library.get_devotional(check_date)
                    if record:
                        break
            
            if not record:
                return jsonify({
                    "error": {
                        "type": "NotFoundError",
                        "message": "No devotional found",
                        "timestamp": datetime.now().isoformat()
                    }
                }), 404
            
            return jsonify(record.to_dict()), 200
        
        except Exception as e:
            logger.error(f"Error retrieving today's devotional: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve devotional",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    @app.route('/api/devotional/<date_str>', methods=['GET'])
    def get_devotional_by_date(date_str: str):
        """Get devotional by specific date (YYYY-MM-DD format)."""
        try:
            devotional_date = date.fromisoformat(date_str)
            record = media_library.get_devotional(devotional_date)
            
            if not record:
                return jsonify({
                    "error": {
                        "type": "NotFoundError",
                        "message": f"No devotional found for {date_str}",
                        "timestamp": datetime.now().isoformat()
                    }
                }), 404
            
            return jsonify(record.to_dict()), 200
        
        except ValueError:
            return jsonify({
                "error": {
                    "type": "BadRequestError",
                    "message": "Invalid date format. Use YYYY-MM-DD",
                    "timestamp": datetime.now().isoformat()
                }
            }), 400
        
        except Exception as e:
            logger.error(f"Error retrieving devotional for {date_str}: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve devotional",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    @app.route('/api/devotional/week/<date_str>', methods=['GET'])
    def get_week_devotionals(date_str: str):
        """Get devotionals for the week containing the specified date."""
        try:
            reference_date = date.fromisoformat(date_str)
            
            # Calculate week start (Monday)
            week_start = reference_date - timedelta(days=reference_date.weekday())
            week_end = week_start + timedelta(days=6)
            
            # Get topic for the week
            topic = topic_manager.get_topic(week_start)
            
            # Get all devotionals for the week
            records = media_library.get_week_devotionals(week_start)
            
            # Build response
            devotionals = []
            for day_offset in range(7):
                day_date = week_start + timedelta(days=day_offset)
                record = next((r for r in records if r.devotional.date == day_date), None)
                
                if record:
                    devotionals.append({
                        "date": day_date.isoformat(),
                        "has_audio": True,
                        "duration": record.audio_file.duration_seconds,
                        "preview": record.devotional.text_content[:100] + "..."
                    })
                else:
                    devotionals.append({
                        "date": day_date.isoformat(),
                        "has_audio": False,
                        "duration": 0,
                        "preview": ""
                    })
            
            return jsonify({
                "week_start": week_start.isoformat(),
                "week_end": week_end.isoformat(),
                "topic": topic,
                "devotionals": devotionals
            }), 200
        
        except ValueError:
            return jsonify({
                "error": {
                    "type": "BadRequestError",
                    "message": "Invalid date format. Use YYYY-MM-DD",
                    "timestamp": datetime.now().isoformat()
                }
            }), 400
        
        except Exception as e:
            logger.error(f"Error retrieving week devotionals: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve week devotionals",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    @app.route('/api/devotional/generate', methods=['POST'])
    def trigger_generation():
        """Trigger manual devotional generation."""
        try:
            job_id = scheduler.trigger_manual_generation()
            
            return jsonify({
                "job_id": job_id,
                "message": "Generation triggered successfully",
                "timestamp": datetime.now().isoformat()
            }), 202
        
        except Exception as e:
            logger.error(f"Error triggering generation: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to trigger generation",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    # ========== Configuration Endpoints ==========
    
    @app.route('/api/config', methods=['GET'])
    def get_config():
        """Get current configuration."""
        try:
            config = config_manager.load()
            voices = audio_synthesizer.list_voices()
            
            return jsonify({
                "devotional_length_minutes": config.devotional_length_minutes,
                "generation_time": config.generation_time,
                "tts_voice": config.tts_voice,
                "tts_engine": config.tts_engine,
                "music_pre_count": config.music_pre_count,
                "music_post_count": config.music_post_count,
                "music_folder": config.music_folder,
                "default_topic": config.default_topic,
                "ollama_url": config.ollama_url,
                "ollama_model": config.ollama_model,
                "available_voices": [v.to_dict() for v in voices]
            }), 200
        
        except Exception as e:
            logger.error(f"Error retrieving configuration: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve configuration",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    @app.route('/api/config', methods=['PUT'])
    def update_config():
        """Update configuration with validation."""
        try:
            updates = request.get_json()
            
            if not updates:
                return jsonify({
                    "error": {
                        "type": "BadRequestError",
                        "message": "No configuration updates provided",
                        "timestamp": datetime.now().isoformat()
                    }
                }), 400
            
            # Update configuration
            new_config = config_manager.update(updates)
            
            # Update scheduler if generation time changed
            if 'generation_time' in updates:
                scheduler.schedule_generation(new_config.generation_time)
            
            return jsonify({
                "message": "Configuration updated successfully",
                "config": new_config.to_dict(),
                "timestamp": datetime.now().isoformat()
            }), 200
        
        except ConfigValidationError as e:
            return jsonify({
                "error": {
                    "type": "ConfigValidationError",
                    "message": str(e),
                    "timestamp": datetime.now().isoformat()
                }
            }), 400
        
        except Exception as e:
            logger.error(f"Error updating configuration: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to update configuration",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    @app.route('/api/config/voices', methods=['GET'])
    def get_voices():
        """List available TTS voices."""
        try:
            voices = audio_synthesizer.list_voices()
            
            return jsonify({
                "voices": [v.to_dict() for v in voices]
            }), 200
        
        except Exception as e:
            logger.error(f"Error retrieving voices: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve voices",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    # ========== Topic Management Endpoints ==========
    
    @app.route('/api/topics', methods=['GET'])
    def get_topics():
        """Get topic assignments for upcoming weeks."""
        try:
            weeks_ahead = request.args.get('weeks', default=4, type=int)
            topics = topic_manager.get_topics(weeks_ahead=weeks_ahead)
            
            # Convert to list format
            topics_list = [
                {
                    "week_start": week_start.isoformat(),
                    "topic": topic
                }
                for week_start, topic in topics.items()
            ]
            
            return jsonify({
                "topics": topics_list
            }), 200
        
        except Exception as e:
            logger.error(f"Error retrieving topics: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve topics",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    @app.route('/api/topics/<week_start_str>', methods=['PUT'])
    def set_topic(week_start_str: str):
        """Set topic for a specific week."""
        try:
            week_start = date.fromisoformat(week_start_str)
            
            # Validate it's a Monday
            if week_start.weekday() != 0:
                return jsonify({
                    "error": {
                        "type": "BadRequestError",
                        "message": "week_start must be a Monday",
                        "timestamp": datetime.now().isoformat()
                    }
                }), 400
            
            data = request.get_json()
            if not data or 'topic' not in data:
                return jsonify({
                    "error": {
                        "type": "BadRequestError",
                        "message": "Topic is required",
                        "timestamp": datetime.now().isoformat()
                    }
                }), 400
            
            topic = data['topic']
            topic_manager.set_topic(week_start, topic)
            
            return jsonify({
                "message": "Topic set successfully",
                "week_start": week_start.isoformat(),
                "topic": topic,
                "timestamp": datetime.now().isoformat()
            }), 200
        
        except ValueError as e:
            return jsonify({
                "error": {
                    "type": "BadRequestError",
                    "message": str(e),
                    "timestamp": datetime.now().isoformat()
                }
            }), 400
        
        except Exception as e:
            logger.error(f"Error setting topic: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to set topic",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    # ========== Archive Endpoints ==========
    
    @app.route('/api/archive/weeks', methods=['GET'])
    def get_archive_weeks():
        """List all available weeks with devotionals."""
        try:
            weeks = media_library.list_available_weeks()
            
            # Build response with week info
            weeks_list = []
            for week_start in weeks:
                week_end = week_start + timedelta(days=6)
                topic = topic_manager.get_topic(week_start)
                
                # Count devotionals in week
                records = media_library.get_week_devotionals(week_start)
                
                weeks_list.append({
                    "week_start": week_start.isoformat(),
                    "week_end": week_end.isoformat(),
                    "topic": topic,
                    "devotional_count": len(records)
                })
            
            return jsonify({
                "weeks": weeks_list
            }), 200
        
        except Exception as e:
            logger.error(f"Error retrieving archive weeks: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve archive weeks",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    @app.route('/api/archive/search', methods=['GET'])
    def search_devotionals():
        """Search devotionals by topic or date range."""
        try:
            query = request.args.get('q', '').lower()
            start_date_str = request.args.get('start_date')
            end_date_str = request.args.get('end_date')
            
            # Get all available weeks
            weeks = media_library.list_available_weeks()
            results = []
            
            for week_start in weeks:
                # Filter by date range if provided
                if start_date_str:
                    start_date = date.fromisoformat(start_date_str)
                    if week_start < start_date:
                        continue
                
                if end_date_str:
                    end_date = date.fromisoformat(end_date_str)
                    if week_start > end_date:
                        continue
                
                # Get devotionals for the week
                records = media_library.get_week_devotionals(week_start)
                
                for record in records:
                    # Search in topic and text content
                    if query:
                        if (query in record.devotional.topic.lower() or
                            query in record.devotional.text_content.lower()):
                            results.append(record.to_dict())
                    else:
                        results.append(record.to_dict())
            
            return jsonify({
                "results": results,
                "count": len(results)
            }), 200
        
        except ValueError:
            return jsonify({
                "error": {
                    "type": "BadRequestError",
                    "message": "Invalid date format. Use YYYY-MM-DD",
                    "timestamp": datetime.now().isoformat()
                }
            }), 400
        
        except Exception as e:
            logger.error(f"Error searching devotionals: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to search devotionals",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    # ========== Status Endpoints ==========
    
    @app.route('/api/status', methods=['GET'])
    def get_system_status():
        """Get system health status."""
        try:
            config = config_manager.load()
            
            # Check Ollama connection
            ollama_status = "ok"
            try:
                # Simple connectivity check
                import requests
                response = requests.get(f"{config.ollama_url}/api/tags", timeout=5)
                if response.status_code != 200:
                    ollama_status = "error"
            except Exception:
                ollama_status = "error"
            
            # Check storage availability
            storage_status = "ok"
            try:
                media_path = Path(media_path)
                if not media_path.exists() or not media_path.is_dir():
                    storage_status = "error"
            except Exception:
                storage_status = "error"
            
            # Check TTS engine
            tts_status = "ok"
            try:
                audio_synthesizer.list_voices()
            except Exception:
                tts_status = "error"
            
            # Check scheduler
            scheduler_status = "ok" if scheduler.scheduler.running else "stopped"
            
            overall_status = "healthy"
            if any(s == "error" for s in [ollama_status, storage_status, tts_status]):
                overall_status = "degraded"
            if scheduler_status == "stopped":
                overall_status = "degraded"
            
            return jsonify({
                "status": overall_status,
                "checks": {
                    "ollama_connection": ollama_status,
                    "storage_available": storage_status,
                    "tts_engine": tts_status,
                    "scheduler": scheduler_status
                },
                "timestamp": datetime.now().isoformat()
            }), 200
        
        except Exception as e:
            logger.error(f"Error checking system status: {e}", exc_info=True)
            return jsonify({
                "status": "error",
                "checks": {},
                "timestamp": datetime.now().isoformat()
            }), 500
    
    @app.route('/api/status/generation', methods=['GET'])
    def get_generation_status():
        """Get current generation status."""
        try:
            status = scheduler.get_generation_status()
            
            if not status:
                return jsonify({
                    "status": "idle",
                    "message": "No generation in progress",
                    "timestamp": datetime.now().isoformat()
                }), 200
            
            return jsonify(status.to_dict()), 200
        
        except Exception as e:
            logger.error(f"Error retrieving generation status: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to retrieve generation status",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    # ========== Media File Serving ==========
    
    @app.route('/media/<path:filename>', methods=['GET'])
    def serve_media(filename: str):
        """Serve media files (audio, images) from devotional storage."""
        try:
            # Security: prevent directory traversal
            safe_path = Path(filename).resolve()
            media_base = Path(media_path).resolve()
            
            if not str(safe_path).startswith(str(media_base)):
                return jsonify({
                    "error": {
                        "type": "BadRequestError",
                        "message": "Invalid file path",
                        "timestamp": datetime.now().isoformat()
                    }
                }), 400
            
            return send_from_directory(media_path, filename)
        
        except FileNotFoundError:
            return jsonify({
                "error": {
                    "type": "NotFoundError",
                    "message": "File not found",
                    "timestamp": datetime.now().isoformat()
                }
            }), 404
        
        except Exception as e:
            logger.error(f"Error serving media file: {e}", exc_info=True)
            return jsonify({
                "error": {
                    "type": "InternalServerError",
                    "message": "Failed to serve media file",
                    "timestamp": datetime.now().isoformat()
                }
            }), 500
    
    # ========== Static File Serving ==========
    
    @app.route('/', methods=['GET'])
    def serve_index():
        """Serve main index page."""
        return send_from_directory(app.static_folder, 'index.html')
    
    @app.route('/<path:path>', methods=['GET'])
    def serve_static(path: str):
        """Serve static frontend files."""
        try:
            return send_from_directory(app.static_folder, path)
        except FileNotFoundError:
            # Fallback to index for client-side routing
            return send_from_directory(app.static_folder, 'index.html')
    
    # ========== Error Handlers ==========
    
    @app.errorhandler(400)
    def bad_request(error):
        """Handle 400 Bad Request errors."""
        return jsonify({
            "error": {
                "type": "BadRequestError",
                "message": "Bad request",
                "timestamp": datetime.now().isoformat()
            }
        }), 400
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 Not Found errors."""
        return jsonify({
            "error": {
                "type": "NotFoundError",
                "message": "Resource not found",
                "timestamp": datetime.now().isoformat()
            }
        }), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 Internal Server Error."""
        logger.error(f"Internal server error: {error}", exc_info=True)
        return jsonify({
            "error": {
                "type": "InternalServerError",
                "message": "An internal error occurred",
                "timestamp": datetime.now().isoformat()
            }
        }), 500
    
    logger.info("Flask application created successfully")
    return app


def main():
    """Main entry point for running the Flask application."""
    app = create_app()
    
    # Start scheduler
    scheduler = app.config['scheduler']
    scheduler.start()
    
    try:
        # Run Flask app
        app.run(host='0.0.0.0', port=5000, debug=False)
    finally:
        # Stop scheduler on shutdown
        scheduler.stop()


if __name__ == '__main__':
    main()
