# Deployment Guide

This guide provides detailed instructions for deploying the Daily Devotional Website using Docker Compose or Portainer.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Docker Compose Deployment](#docker-compose-deployment)
- [Portainer Stack Deployment](#portainer-stack-deployment)
- [Ollama LLM Setup](#ollama-llm-setup)
- [Jellyfin Integration Setup](#jellyfin-integration-setup)
- [Volume Configuration](#volume-configuration)
- [Environment Variables](#environment-variables)
- [Network Configuration](#network-configuration)
- [Post-Deployment Configuration](#post-deployment-configuration)
- [Troubleshooting](#troubleshooting)
- [Maintenance](#maintenance)

## Prerequisites

Before deploying the Daily Devotional Website, ensure you have:

### Required

- **Docker Engine**: Version 20.10 or higher
- **Docker Compose**: Version 2.0 or higher (for Docker Compose deployment)
- **Portainer**: Version 2.0 or higher (for Portainer deployment)
- **Ollama LLM Server**: Running and accessible on your network
- **Storage**: Minimum 10GB free disk space (more recommended for extensive archives)
- **Network**: Connectivity between the application and Ollama server

### Optional

- **Jellyfin Media Server**: For media library integration
- **Music Files**: MP3, WAV, or OGG files for pre/post devotional playback
- **API Keys**: Unsplash and/or Pixabay API keys for image fetching

### System Requirements

- **CPU**: 2+ cores recommended
- **RAM**: 2GB minimum, 4GB recommended
- **Disk I/O**: SSD recommended for better performance
- **Network**: 100Mbps+ for smooth operation

## Docker Compose Deployment

### Step 1: Prepare the Environment

1. Clone the repository or download the release:

```bash
git clone <repository-url>
cd daily-devotional-website
```

2. Create the required directory structure:

```bash
mkdir -p data/devotionals
mkdir -p data/music
mkdir -p data/images
mkdir -p data/config
mkdir -p data/logs
```

3. Set appropriate permissions:

```bash
chmod -R 755 data/
```

### Step 2: Configure Environment Variables

Create a `.env` file in the project root:

```bash
cat > .env << 'EOF'
# Ollama LLM Configuration
OLLAMA_URL=http://192.168.0.57:11434
OLLAMA_MODEL=ollama3

# Jellyfin Configuration (Optional)
JELLYFIN_URL=http://192.168.0.67:8096
JELLYFIN_API_KEY=5b8cc581a77f4ac1a25a6f69c78b43b6

# Devotional Settings
DEVOTIONAL_LENGTH=15
GENERATION_TIME=06:00
DEFAULT_TOPIC=Daily Reflection and Prayer

# Text-to-Speech Settings
TTS_VOICE=en_US-female-medium

# Music Settings
MUSIC_PRE_COUNT=1
MUSIC_POST_COUNT=2

# Image API Keys (Optional)
UNSPLASH_API_KEY=
PIXABAY_API_KEY=

# Application Settings
FLASK_ENV=production
LOG_LEVEL=INFO
EOF
```

### Step 3: Review docker-compose.yml

The `docker-compose.yml` file should look like this:

```yaml
version: '3.8'

services:
  devotional-website:
    image: ghcr.io/yourusername/daily-devotional-website:latest
    container_name: daily-devotional-website
    restart: unless-stopped
    ports:
      - "5000:5000"
    volumes:
      - ./data/devotionals:/data/devotionals
      - ./data/music:/data/music
      - ./data/images:/data/images
      - ./data/config:/data/config
      - ./data/logs:/data/logs
    environment:
      - OLLAMA_URL=${OLLAMA_URL}
      - OLLAMA_MODEL=${OLLAMA_MODEL}
      - JELLYFIN_URL=${JELLYFIN_URL}
      - JELLYFIN_API_KEY=${JELLYFIN_API_KEY}
      - DEVOTIONAL_LENGTH=${DEVOTIONAL_LENGTH}
      - GENERATION_TIME=${GENERATION_TIME}
      - DEFAULT_TOPIC=${DEFAULT_TOPIC}
      - TTS_VOICE=${TTS_VOICE}
      - MUSIC_PRE_COUNT=${MUSIC_PRE_COUNT}
      - MUSIC_POST_COUNT=${MUSIC_POST_COUNT}
      - UNSPLASH_API_KEY=${UNSPLASH_API_KEY}
      - PIXABAY_API_KEY=${PIXABAY_API_KEY}
      - FLASK_ENV=${FLASK_ENV}
      - LOG_LEVEL=${LOG_LEVEL}
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/api/status"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    networks:
      - devotional-network

networks:
  devotional-network:
    driver: bridge
```

### Step 4: Deploy the Application

1. Pull the latest image:

```bash
docker-compose pull
```

2. Start the application:

```bash
docker-compose up -d
```

3. Verify the deployment:

```bash
docker-compose ps
docker-compose logs -f devotional-website
```

4. Check health status:

```bash
curl http://localhost:5000/api/status
```

### Step 5: Access the Application

Open your web browser and navigate to:

```
http://localhost:5000
```

Or replace `localhost` with your server's IP address.

## Portainer Stack Deployment

### Step 1: Access Portainer

1. Log in to your Portainer instance
2. Navigate to **Stacks** in the left sidebar
3. Click **Add stack**

### Step 2: Configure the Stack

1. **Name**: Enter a name for your stack (e.g., `daily-devotional`)

2. **Build method**: Select **Web editor**

3. **Web editor**: Copy and paste the contents of `portainer-stack.yml`:

```yaml
version: '3.8'

services:
  devotional-website:
    image: ghcr.io/yourusername/daily-devotional-website:latest
    container_name: daily-devotional-website
    restart: unless-stopped
    ports:
      - "5000:5000"
    volumes:
      - devotional-data:/data/devotionals
      - devotional-music:/data/music
      - devotional-images:/data/images
      - devotional-config:/data/config
      - devotional-logs:/data/logs
    environment:
      # Ollama LLM Configuration
      - OLLAMA_URL=http://192.168.0.57:11434
      - OLLAMA_MODEL=ollama3
      
      # Jellyfin Configuration (Optional)
      - JELLYFIN_URL=http://192.168.0.67:8096
      - JELLYFIN_API_KEY=5b8cc581a77f4ac1a25a6f69c78b43b6
      
      # Devotional Settings
      - DEVOTIONAL_LENGTH=15
      - GENERATION_TIME=06:00
      - DEFAULT_TOPIC=Daily Reflection and Prayer
      
      # Text-to-Speech Settings
      - TTS_VOICE=en_US-female-medium
      
      # Music Settings
      - MUSIC_PRE_COUNT=1
      - MUSIC_POST_COUNT=2
      
      # Image API Keys (Optional)
      - UNSPLASH_API_KEY=
      - PIXABAY_API_KEY=
      
      # Application Settings
      - FLASK_ENV=production
      - LOG_LEVEL=INFO
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:5000/api/status"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    networks:
      - devotional-network

volumes:
  devotional-data:
    driver: local
  devotional-music:
    driver: local
  devotional-images:
    driver: local
  devotional-config:
    driver: local
  devotional-logs:
    driver: local

networks:
  devotional-network:
    driver: bridge
```

### Step 3: Configure Environment Variables

In the **Environment variables** section, you can override any of the default values:

| Variable | Value |
|----------|-------|
| `OLLAMA_URL` | `http://192.168.0.57:11434` |
| `OLLAMA_MODEL` | `ollama3` |
| `GENERATION_TIME` | `06:00` |
| `DEVOTIONAL_LENGTH` | `15` |

### Step 4: Deploy the Stack

1. Click **Deploy the stack**
2. Wait for the deployment to complete
3. Navigate to **Containers** to verify the container is running

### Step 5: Access the Application

Navigate to:

```
http://<your-server-ip>:5000
```

## Ollama LLM Setup

The Daily Devotional Website requires an Ollama LLM server for content generation.

### Installing Ollama

1. **On Linux**:

```bash
curl https://ollama.ai/install.sh | sh
```

2. **On macOS**:

```bash
brew install ollama
```

3. **On Windows**:

Download and install from [ollama.ai](https://ollama.ai)

### Configuring Ollama

1. Start the Ollama service:

```bash
ollama serve
```

2. Pull the required model (llama3 or your preferred model):

```bash
ollama pull llama3
```

3. Verify the model is available:

```bash
ollama list
```

### Network Configuration for Ollama

If Ollama is running on a different machine:

1. Configure Ollama to listen on all interfaces:

```bash
# Edit /etc/systemd/system/ollama.service
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
```

2. Restart the service:

```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

3. Verify connectivity from the Docker host:

```bash
curl http://192.168.0.57:11434/api/tags
```

### Testing Ollama Integration

Test the Ollama connection from within the container:

```bash
docker exec -it daily-devotional-website curl http://192.168.0.57:11434/api/tags
```

## Jellyfin Integration Setup

Jellyfin integration is optional but provides enhanced media library features.

### Prerequisites

- Jellyfin server installed and running
- Admin access to Jellyfin

### Step 1: Create API Key

1. Log in to Jellyfin as an administrator
2. Navigate to **Dashboard** → **API Keys**
3. Click **New API Key**
4. Name: `Daily Devotional Website`
5. Copy the generated API key

### Step 2: Configure the Application

Update your environment variables:

```bash
JELLYFIN_URL=http://192.168.0.67:8096
JELLYFIN_API_KEY=5b8cc581a77f4ac1a25a6f69c78b43b6
```

### Step 3: Configure Jellyfin Library

1. In Jellyfin, navigate to **Dashboard** → **Libraries**
2. Click **Add Media Library**
3. Content type: **Music** or **Other**
4. Display name: `Daily Devotionals`
5. Folders: Add the path to your devotionals volume
   - If using Docker: `/path/to/data/devotionals`
6. Save the library

### Step 4: Verify Integration

1. Trigger a devotional generation
2. Check Jellyfin library for the new devotional
3. Verify metadata and artwork display correctly

## Volume Configuration

### Volume Paths

The application uses these volume mounts:

| Container Path | Purpose | Size Estimate |
|----------------|---------|---------------|
| `/data/devotionals` | Generated devotional files | 100MB per devotional |
| `/data/music` | Music files for integration | Varies |
| `/data/images` | Cached images | 5MB per image |
| `/data/config` | Configuration files | <1MB |
| `/data/logs` | Application logs | 10-100MB |

### Docker Compose Volumes

For Docker Compose, volumes are mapped to host directories:

```yaml
volumes:
  - ./data/devotionals:/data/devotionals
  - ./data/music:/data/music
  - ./data/images:/data/images
  - ./data/config:/data/config
  - ./data/logs:/data/logs
```

### Portainer Named Volumes

For Portainer, named volumes are used:

```yaml
volumes:
  devotional-data:
    driver: local
  devotional-music:
    driver: local
```

To access named volumes:

```bash
# List volumes
docker volume ls

# Inspect volume
docker volume inspect daily-devotional_devotional-data

# Backup volume
docker run --rm -v daily-devotional_devotional-data:/data -v $(pwd):/backup alpine tar czf /backup/devotional-data-backup.tar.gz /data
```

### Adding Music Files

To add music files to the container:

**Docker Compose**:
```bash
cp /path/to/music/*.mp3 ./data/music/
```

**Portainer Named Volume**:
```bash
docker run --rm -v daily-devotional_devotional-music:/data -v /path/to/music:/source alpine cp /source/*.mp3 /data/
```

### Backup and Restore

**Backup all data**:

```bash
# Docker Compose
tar czf devotional-backup-$(date +%Y%m%d).tar.gz data/

# Portainer
docker run --rm \
  -v daily-devotional_devotional-data:/data \
  -v daily-devotional_devotional-config:/config \
  -v $(pwd):/backup \
  alpine tar czf /backup/devotional-backup-$(date +%Y%m%d).tar.gz /data /config
```

**Restore from backup**:

```bash
# Docker Compose
tar xzf devotional-backup-20240115.tar.gz

# Portainer
docker run --rm \
  -v daily-devotional_devotional-data:/data \
  -v daily-devotional_devotional-config:/config \
  -v $(pwd):/backup \
  alpine tar xzf /backup/devotional-backup-20240115.tar.gz -C /
```

## Environment Variables

### Complete Environment Variable Reference

| Variable | Default | Required | Description |
|----------|---------|----------|-------------|
| `OLLAMA_URL` | `http://192.168.0.57:11434` | Yes | Ollama LLM server endpoint |
| `OLLAMA_MODEL` | `ollama3` | Yes | Ollama model name |
| `JELLYFIN_URL` | `http://192.168.0.67:8096` | No | Jellyfin server endpoint |
| `JELLYFIN_API_KEY` | `5b8cc581a77f4ac1a25a6f69c78b43b6` | No | Jellyfin API key |
| `DEVOTIONAL_LENGTH` | `15` | No | Target devotional length (minutes) |
| `GENERATION_TIME` | `06:00` | No | Daily generation time (HH:MM) |
| `DEFAULT_TOPIC` | `Daily Reflection and Prayer` | No | Default topic when none assigned |
| `TTS_VOICE` | `en_US-female-medium` | No | Default TTS voice |
| `MUSIC_PRE_COUNT` | `1` | No | Songs before devotional |
| `MUSIC_POST_COUNT` | `2` | No | Songs after devotional |
| `UNSPLASH_API_KEY` | _(empty)_ | No | Unsplash API key |
| `PIXABAY_API_KEY` | _(empty)_ | No | Pixabay API key |
| `FLASK_ENV` | `production` | No | Flask environment |
| `LOG_LEVEL` | `INFO` | No | Logging level |
| `TZ` | `UTC` | No | Container timezone |

### Setting Environment Variables

**Docker Compose (.env file)**:
```bash
OLLAMA_URL=http://192.168.0.57:11434
GENERATION_TIME=07:00
```

**Portainer (Stack editor)**:
```yaml
environment:
  - OLLAMA_URL=http://192.168.0.57:11434
  - GENERATION_TIME=07:00
```

**Docker CLI**:
```bash
docker run -e OLLAMA_URL=http://192.168.0.57:11434 -e GENERATION_TIME=07:00 ...
```

## Network Configuration

### Container Networking

The application requires network access to:

1. **Ollama LLM Server** (port 11434)
2. **Jellyfin Server** (port 8096) - optional
3. **Internet** - for image fetching (optional)

### Firewall Configuration

If using a firewall, allow these connections:

**Incoming**:
- Port 5000 (TCP) - Web interface

**Outgoing**:
- Port 11434 (TCP) - Ollama LLM
- Port 8096 (TCP) - Jellyfin (optional)
- Port 443 (TCP) - HTTPS for image APIs (optional)

### Docker Network

The application uses a bridge network by default:

```yaml
networks:
  devotional-network:
    driver: bridge
```

### Connecting to External Services

If Ollama or Jellyfin are on the same Docker network:

```yaml
services:
  devotional-website:
    networks:
      - devotional-network
      - ollama-network

networks:
  devotional-network:
    driver: bridge
  ollama-network:
    external: true
```

### Reverse Proxy Configuration

To use with Nginx reverse proxy:

```nginx
server {
    listen 80;
    server_name devotional.example.com;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Post-Deployment Configuration

### Initial Setup

1. **Access the web interface**:
   ```
   http://your-server:5000
   ```

2. **Navigate to Settings**

3. **Configure basic settings**:
   - Select preferred TTS voice
   - Set devotional length
   - Configure generation time
   - Assign topics for upcoming weeks

4. **Test manual generation**:
   ```bash
   curl -X POST http://your-server:5000/api/devotional/generate
   ```

5. **Monitor generation status**:
   ```bash
   curl http://your-server:5000/api/status/generation
   ```

### Adding Music

1. Copy music files to the music volume:
   ```bash
   cp /path/to/music/*.mp3 ./data/music/
   ```

2. Verify files are accessible:
   ```bash
   docker exec daily-devotional-website ls /data/music
   ```

3. Restart the container if needed:
   ```bash
   docker-compose restart
   ```

### Configuring Image APIs

1. **Get Unsplash API key**:
   - Visit [unsplash.com/developers](https://unsplash.com/developers)
   - Create an application
   - Copy the Access Key

2. **Get Pixabay API key**:
   - Visit [pixabay.com/api/docs](https://pixabay.com/api/docs/)
   - Sign up and get your API key

3. **Update environment variables**:
   ```bash
   UNSPLASH_API_KEY=your_unsplash_key
   PIXABAY_API_KEY=your_pixabay_key
   ```

4. **Restart the container**:
   ```bash
   docker-compose restart
   ```

## Troubleshooting

### Container Won't Start

**Check logs**:
```bash
docker-compose logs devotional-website
```

**Common issues**:
- Port 5000 already in use
- Volume mount permissions
- Missing environment variables

**Solutions**:
```bash
# Change port
ports:
  - "5001:5000"

# Fix permissions
chmod -R 755 data/

# Verify environment variables
docker-compose config
```

### Ollama Connection Fails

**Test connectivity**:
```bash
docker exec daily-devotional-website curl http://192.168.0.57:11434/api/tags
```

**Common issues**:
- Ollama not running
- Network connectivity
- Firewall blocking connection

**Solutions**:
```bash
# Check Ollama status
systemctl status ollama

# Test from host
curl http://192.168.0.57:11434/api/tags

# Check Docker network
docker network inspect devotional-network
```

### Generation Fails

**Check generation status**:
```bash
curl http://localhost:5000/api/status/generation
```

**Check logs**:
```bash
docker-compose logs -f devotional-website | grep ERROR
```

**Common issues**:
- Ollama timeout
- Insufficient disk space
- TTS engine failure

**Solutions**:
```bash
# Check disk space
df -h

# Increase Ollama timeout (in config)
# Verify TTS engine
docker exec daily-devotional-website python -c "from src.audio_synthesizer import AudioSynthesizer; print('TTS OK')"
```

### Audio Playback Issues

**Check audio file**:
```bash
ls -lh data/devotionals/2024/01/2024-01-15/devotional.mp3
```

**Test audio file**:
```bash
docker exec daily-devotional-website ffprobe /data/devotionals/2024/01/2024-01-15/devotional.mp3
```

**Common issues**:
- Corrupted audio file
- Missing audio file
- Browser compatibility

**Solutions**:
- Regenerate devotional
- Try different browser
- Check file permissions

### Settings Not Persisting

**Check config volume**:
```bash
ls -la data/config/
```

**Verify permissions**:
```bash
docker exec daily-devotional-website ls -la /data/config
```

**Solutions**:
```bash
# Fix permissions
chmod -R 755 data/config/

# Verify volume mount
docker inspect daily-devotional-website | grep -A 10 Mounts
```

## Maintenance

### Log Rotation

Logs are automatically rotated daily with 30-day retention. Manual cleanup:

```bash
# Docker Compose
find data/logs -name "*.log.*" -mtime +30 -delete

# Portainer
docker exec daily-devotional-website find /data/logs -name "*.log.*" -mtime +30 -delete
```

### Database Cleanup

Remove old devotionals (older than 1 year):

```bash
find data/devotionals -type d -mtime +365 -exec rm -rf {} +
```

### Updating the Application

**Docker Compose**:
```bash
docker-compose pull
docker-compose up -d
```

**Portainer**:
1. Navigate to **Stacks**
2. Select your stack
3. Click **Update**
4. Enable **Re-pull image**
5. Click **Update the stack**

### Health Checks

Monitor application health:

```bash
# Check health status
curl http://localhost:5000/api/status

# Check container health
docker inspect --format='{{.State.Health.Status}}' daily-devotional-website

# View health check logs
docker inspect --format='{{range .State.Health.Log}}{{.Output}}{{end}}' daily-devotional-website
```

### Performance Monitoring

Monitor resource usage:

```bash
# Container stats
docker stats daily-devotional-website

# Disk usage
du -sh data/*

# Log size
du -sh data/logs
```

## Security Considerations

### Network Security

- Use firewall rules to restrict access
- Consider using HTTPS with reverse proxy
- Limit Ollama access to trusted networks

### Volume Security

- Set appropriate file permissions (755 for directories, 644 for files)
- Regularly backup data
- Encrypt sensitive data at rest

### API Security

- Consider implementing API authentication
- Use rate limiting for public deployments
- Monitor for unusual activity

## Support

For deployment issues:

1. Check logs: `docker-compose logs -f`
2. Review this guide's troubleshooting section
3. Check system status: `curl http://localhost:5000/api/status`
4. Open an issue on GitHub with logs and configuration details

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Portainer Documentation](https://docs.portainer.io/)
- [Ollama Documentation](https://ollama.ai/docs)
- [Jellyfin Documentation](https://jellyfin.org/docs/)
