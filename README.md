# Daily Devotional Website

A containerized web application that automatically generates, stores, and presents daily devotional content with integrated music and text-to-speech capabilities. The system uses a local LLM (Ollama) to generate reflective devotional content based on user-specified topics, combines it with Bible verses and images, converts it to audio with selectable voices, and presents it through a mobile-friendly web interface.

## Features

- **Automated Content Generation**: Daily devotionals generated using Ollama LLM with customizable topics
- **Text-to-Speech**: Multiple voice options for audio synthesis
- **Music Integration**: Random song selection before and after devotional content
- **Topic Management**: Plan devotional themes up to 4 weeks in advance
- **Archive System**: Browse and replay past devotionals in a week view
- **Mobile-Friendly**: Responsive design optimized for all devices
- **Jellyfin Compatible**: Media files organized for integration with Jellyfin media server
- **Scheduled Generation**: Automatic daily generation at configurable times
- **Image Integration**: Topic-appropriate images fetched from web sources

## Quick Start

### Prerequisites

- Docker and Docker Compose (or Portainer)
- Ollama LLM server running at http://192.168.0.57:11434
- (Optional) Jellyfin server at http://192.168.0.67:8096 for media library integration
- (Optional) Music files for pre/post devotional playback

### Installation with Docker Compose

1. Clone the repository:
```bash
git clone <repository-url>
cd daily-devotional-website
```

2. Create required directories:
```bash
mkdir -p data/devotionals data/music data/images data/config
```

3. (Optional) Add music files to `data/music/` directory

4. Start the application:
```bash
docker-compose up -d
```

5. Access the web interface at `http://localhost:5000`

### Installation with Portainer

1. In Portainer, navigate to **Stacks** → **Add Stack**

2. Name your stack (e.g., "daily-devotional")

3. Copy the contents of `portainer-stack.yml` into the web editor

4. Configure environment variables (see Configuration section below)

5. Deploy the stack

6. Access the web interface at `http://<your-server>:5000`

## Configuration

### Environment Variables

Configure the application using these environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_URL` | `http://192.168.0.57:11434` | Ollama LLM server endpoint |
| `OLLAMA_MODEL` | `ollama3` | Ollama model name to use |
| `JELLYFIN_URL` | `http://192.168.0.67:8096` | Jellyfin server endpoint (optional) |
| `JELLYFIN_API_KEY` | `5b8cc581a77f4ac1a25a6f69c78b43b6` | Jellyfin API key (optional) |
| `DEVOTIONAL_LENGTH` | `15` | Target devotional length in minutes |
| `GENERATION_TIME` | `06:00` | Daily generation time (HH:MM format) |
| `TTS_VOICE` | `en_US-female-medium` | Default text-to-speech voice |
| `MUSIC_PRE_COUNT` | `1` | Number of songs before devotional |
| `MUSIC_POST_COUNT` | `2` | Number of songs after devotional |
| `DEFAULT_TOPIC` | `Daily Reflection and Prayer` | Default topic when none assigned |
| `UNSPLASH_API_KEY` | _(optional)_ | Unsplash API key for image fetching |
| `PIXABAY_API_KEY` | _(optional)_ | Pixabay API key for image fetching |

### Volume Mounts

The application requires these volume mounts for persistent storage:

| Container Path | Purpose | Required |
|----------------|---------|----------|
| `/data/devotionals` | Stored devotional audio and metadata | Yes |
| `/data/music` | Music files for integration | No |
| `/data/images` | Image cache | Yes |
| `/data/config` | Configuration files | Yes |
| `/data/logs` | Application logs | No |

### Web Interface Configuration

After starting the application, access the Settings page to configure:

- **Voice Selection**: Choose from available TTS voices
- **Devotional Length**: Set target duration (5-30 minutes)
- **Generation Time**: Schedule daily generation time
- **Weekly Topics**: Assign topics up to 4 weeks in advance
- **Music Settings**: Configure music folder and song counts

## Usage

### Daily Playback

1. Navigate to the home page (Playback)
2. The current day's devotional loads automatically
3. Use the audio player controls to play, pause, or seek
4. View the devotional text, Bible verses, and topic image

### Archive Browsing

1. Navigate to the Archive page
2. Browse devotionals by week
3. Use Previous/Next buttons to navigate between weeks
4. Click on any past devotional to load and play it

### Topic Management

1. Navigate to the Settings page
2. Scroll to the "Weekly Topics" section
3. Assign topics for upcoming weeks (up to 4 weeks ahead)
4. Topics automatically apply to devotionals generated during that week

### Manual Generation

Trigger a manual devotional generation:

```bash
curl -X POST http://localhost:5000/api/devotional/generate
```

## API Documentation

See [docs/API.md](docs/API.md) for complete API documentation including:

- All available endpoints
- Request/response formats
- Error handling
- Authentication details
- Example curl commands

## Deployment Guide

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for detailed deployment instructions including:

- Docker Compose setup
- Portainer stack configuration
- Ollama LLM setup
- Jellyfin integration
- Network configuration
- Troubleshooting

## Troubleshooting

### Devotional Generation Fails

**Symptom**: No new devotionals are generated

**Possible Causes**:
- Ollama LLM server is not accessible
- Insufficient disk space
- TTS engine initialization failed

**Solutions**:
1. Check Ollama server status: `curl http://192.168.0.57:11434/api/tags`
2. Verify network connectivity between containers
3. Check logs: `docker logs daily-devotional-website`
4. Ensure sufficient disk space (>1GB free)

### Audio Playback Issues

**Symptom**: Audio player shows errors or won't play

**Possible Causes**:
- Audio file not generated correctly
- Browser compatibility issues
- File permissions

**Solutions**:
1. Check if audio file exists in `/data/devotionals/YYYY/MM/YYYY-MM-DD/`
2. Try a different browser
3. Check container logs for TTS errors
4. Verify volume mount permissions

### Music Not Playing

**Symptom**: Devotional plays but no music before/after

**Possible Causes**:
- Music folder is empty
- Music files are in unsupported format
- Music folder path is incorrect

**Solutions**:
1. Add MP3 files to `/data/music/` directory
2. Verify music folder is mounted correctly
3. Check logs for music integration warnings
4. Supported formats: MP3, WAV, OGG

### Images Not Displaying

**Symptom**: Default image shows instead of topic-specific images

**Possible Causes**:
- Image API keys not configured
- Network connectivity issues
- API rate limits exceeded

**Solutions**:
1. Configure `UNSPLASH_API_KEY` or `PIXABAY_API_KEY` environment variables
2. Check internet connectivity from container
3. Review logs for image fetch errors
4. Default image will be used as fallback

### Settings Not Persisting

**Symptom**: Configuration changes are lost after restart

**Possible Causes**:
- Config volume not mounted correctly
- File permission issues

**Solutions**:
1. Verify `/data/config` volume mount
2. Check file permissions on host directory
3. Ensure container has write access to volume

### Scheduled Generation Not Running

**Symptom**: Devotionals not generated at scheduled time

**Possible Causes**:
- Scheduler not started
- Incorrect time zone configuration
- System time mismatch

**Solutions**:
1. Check scheduler status: `curl http://localhost:5000/api/status`
2. Verify container time zone matches your local time
3. Check logs for scheduler errors
4. Manually trigger generation to test: `curl -X POST http://localhost:5000/api/devotional/generate`

## Architecture

The system consists of these major components:

- **Flask Web Application**: RESTful API and static file serving
- **Devotional Generator**: LLM integration for content generation
- **Audio Synthesizer**: Text-to-speech conversion with voice selection
- **Music Integrator**: Song selection and audio concatenation
- **Image Fetcher**: Topic-appropriate image retrieval
- **Media Library**: Jellyfin-compatible file organization
- **Topic Manager**: Weekly topic assignment and retrieval
- **Content Scheduler**: Automated daily generation with cron

## Technology Stack

- **Backend**: Python 3.11+, Flask 3.0+
- **Scheduling**: APScheduler 3.10+
- **Audio Processing**: pydub, Coqui TTS
- **LLM Integration**: Ollama (llama3 model)
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Containerization**: Docker, Docker Compose

## Development

### Running Tests

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run with coverage
pytest --cov --cov-report=html

# Run property-based tests
pytest tests/property -v --hypothesis-show-statistics
```

### Project Structure

```
daily-devotional-website/
├── src/                    # Python source code
│   ├── app.py             # Flask application
│   ├── devotional_generator.py
│   ├── audio_synthesizer.py
│   ├── music_integrator.py
│   ├── image_fetcher.py
│   ├── media_library.py
│   ├── topic_manager.py
│   ├── scheduler.py
│   ├── config_manager.py
│   ├── ollama_client.py
│   ├── models.py
│   └── logging_config.py
├── static/                 # Frontend assets
│   ├── index.html         # Playback page
│   ├── archive.html       # Archive page
│   ├── settings.html      # Settings page
│   ├── css/
│   └── js/
├── tests/                  # Test suite
│   ├── unit/
│   ├── property/
│   └── integration/
├── docs/                   # Documentation
│   ├── API.md
│   └── DEPLOYMENT.md
├── Dockerfile
├── docker-compose.yml
├── portainer-stack.yml
├── requirements.txt
└── README.md
```

## License

[Your License Here]

## Contributing

[Your Contributing Guidelines Here]

## Support

For issues, questions, or contributions, please [open an issue](your-repo-url/issues) on GitHub.
