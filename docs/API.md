# API Documentation

This document provides comprehensive documentation for the Daily Devotional Website REST API.

## Base URL

```
http://localhost:5000/api
```

Replace `localhost:5000` with your server address and port.

## Response Format

All API responses use JSON format. Successful responses include the requested data, while error responses follow a consistent error format.

### Success Response

```json
{
  "data": { ... }
}
```

### Error Response

All errors follow this format:

```json
{
  "error": {
    "type": "ErrorType",
    "message": "Human-readable error message",
    "details": {
      "field": "additional context"
    },
    "timestamp": "2024-01-15T06:05:23Z",
    "request_id": "abc123"
  }
}
```

## Authentication

Currently, the API does not require authentication. If authentication is implemented in the future, it will use API key-based authentication via the `X-API-Key` header.

## Endpoints

### Devotional Endpoints

#### Get Today's Devotional

Retrieves the most recent devotional (today's or the latest available).

**Endpoint**: `GET /api/devotional/today`

**Response**: `200 OK`

```json
{
  "date": "2024-01-15",
  "topic": "Faith and Trust",
  "text": "Today we reflect on the nature of faith...",
  "verses": [
    {
      "reference": "Hebrews 11:1",
      "text": "Now faith is confidence in what we hope for and assurance about what we do not see."
    },
    {
      "reference": "Proverbs 3:5-6",
      "text": "Trust in the Lord with all your heart and lean not on your own understanding..."
    }
  ],
  "audio_url": "/media/2024-01-15/devotional.mp3",
  "image_url": "/media/2024-01-15/cover.jpg",
  "duration": 1200,
  "generated_at": "2024-01-15T06:00:00Z"
}
```

**Error Responses**:
- `404 Not Found`: No devotionals available

**Example**:

```bash
curl http://localhost:5000/api/devotional/today
```

---

#### Get Devotional by Date

Retrieves a specific devotional by date.

**Endpoint**: `GET /api/devotional/{date}`

**Parameters**:
- `date` (path parameter): Date in ISO format (YYYY-MM-DD)

**Response**: `200 OK`

```json
{
  "date": "2024-01-10",
  "topic": "Love and Compassion",
  "text": "In today's reflection, we explore...",
  "verses": [ ... ],
  "audio_url": "/media/2024-01-10/devotional.mp3",
  "image_url": "/media/2024-01-10/cover.jpg",
  "duration": 1180,
  "generated_at": "2024-01-10T06:00:00Z"
}
```

**Error Responses**:
- `400 Bad Request`: Invalid date format
- `404 Not Found`: Devotional not found for specified date

**Example**:

```bash
curl http://localhost:5000/api/devotional/2024-01-10
```

---

#### Get Week of Devotionals

Retrieves all devotionals for a specific week.

**Endpoint**: `GET /api/devotional/week/{date}`

**Parameters**:
- `date` (path parameter): Any date within the desired week (YYYY-MM-DD)

**Response**: `200 OK`

```json
{
  "week_start": "2024-01-15",
  "week_end": "2024-01-21",
  "topic": "Faith and Trust",
  "devotionals": [
    {
      "date": "2024-01-15",
      "has_audio": true,
      "duration": 1200,
      "preview": "Today we reflect on the nature of faith..."
    },
    {
      "date": "2024-01-16",
      "has_audio": true,
      "duration": 1180,
      "preview": "Continuing our exploration of faith..."
    },
    {
      "date": "2024-01-17",
      "has_audio": false,
      "duration": 0,
      "preview": null
    }
  ]
}
```

**Error Responses**:
- `400 Bad Request`: Invalid date format

**Example**:

```bash
curl http://localhost:5000/api/devotional/week/2024-01-15
```

---

#### Generate Devotional

Triggers manual devotional generation for today.

**Endpoint**: `POST /api/devotional/generate`

**Request Body**: None required (optional parameters may be added in future)

**Response**: `202 Accepted`

```json
{
  "job_id": "gen_20240115_060000",
  "status": "pending",
  "message": "Devotional generation started",
  "status_url": "/api/status/generation?job_id=gen_20240115_060000"
}
```

**Error Responses**:
- `409 Conflict`: Generation already in progress
- `500 Internal Server Error`: Failed to start generation

**Example**:

```bash
curl -X POST http://localhost:5000/api/devotional/generate
```

---

### Configuration Endpoints

#### Get Configuration

Retrieves current system configuration.

**Endpoint**: `GET /api/config`

**Response**: `200 OK`

```json
{
  "devotional_length_minutes": 15,
  "generation_time": "06:00",
  "tts_voice": "en_US-female-medium",
  "music_pre_count": 1,
  "music_post_count": 2,
  "default_topic": "Daily Reflection and Prayer",
  "ollama_url": "http://192.168.0.57:11434",
  "ollama_model": "ollama3"
}
```

**Example**:

```bash
curl http://localhost:5000/api/config
```

---

#### Update Configuration

Updates system configuration settings.

**Endpoint**: `PUT /api/config`

**Request Body**:

```json
{
  "devotional_length_minutes": 20,
  "generation_time": "07:00",
  "tts_voice": "en_US-male-medium",
  "music_post_count": 3
}
```

**Response**: `200 OK`

```json
{
  "message": "Configuration updated successfully",
  "config": {
    "devotional_length_minutes": 20,
    "generation_time": "07:00",
    "tts_voice": "en_US-male-medium",
    "music_pre_count": 1,
    "music_post_count": 3,
    "default_topic": "Daily Reflection and Prayer",
    "ollama_url": "http://192.168.0.57:11434",
    "ollama_model": "ollama3"
  }
}
```

**Error Responses**:
- `400 Bad Request`: Invalid configuration values

```json
{
  "error": {
    "type": "ConfigValidationError",
    "message": "Invalid configuration values",
    "details": {
      "devotional_length_minutes": "Must be between 5 and 30",
      "generation_time": "Must be in HH:MM format"
    }
  }
}
```

**Example**:

```bash
curl -X PUT http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{"devotional_length_minutes": 20, "generation_time": "07:00"}'
```

---

#### List Available Voices

Retrieves list of available text-to-speech voices.

**Endpoint**: `GET /api/config/voices`

**Response**: `200 OK`

```json
{
  "voices": [
    {
      "id": "en_US-female-medium",
      "name": "English Female (Medium)",
      "language": "en_US",
      "gender": "female",
      "sample_rate": 22050
    },
    {
      "id": "en_US-male-medium",
      "name": "English Male (Medium)",
      "language": "en_US",
      "gender": "male",
      "sample_rate": 22050
    },
    {
      "id": "en_US-neutral-medium",
      "name": "English Neutral (Medium)",
      "language": "en_US",
      "gender": "neutral",
      "sample_rate": 22050
    }
  ]
}
```

**Example**:

```bash
curl http://localhost:5000/api/config/voices
```

---

### Topic Management Endpoints

#### Get Topic Assignments

Retrieves topic assignments for upcoming weeks.

**Endpoint**: `GET /api/topics`

**Query Parameters**:
- `weeks_ahead` (optional): Number of weeks to retrieve (default: 4, max: 8)

**Response**: `200 OK`

```json
{
  "topics": {
    "2024-01-15": "Faith and Trust",
    "2024-01-22": "Love and Compassion",
    "2024-01-29": "Hope and Perseverance",
    "2024-02-05": "Gratitude and Thanksgiving"
  },
  "default_topic": "Daily Reflection and Prayer"
}
```

**Example**:

```bash
curl http://localhost:5000/api/topics?weeks_ahead=4
```

---

#### Set Topic for Week

Assigns a topic to a specific week.

**Endpoint**: `PUT /api/topics/{week_start}`

**Parameters**:
- `week_start` (path parameter): Monday date of the week (YYYY-MM-DD)

**Request Body**:

```json
{
  "topic": "Forgiveness and Reconciliation"
}
```

**Response**: `200 OK`

```json
{
  "message": "Topic assigned successfully",
  "week_start": "2024-02-12",
  "topic": "Forgiveness and Reconciliation"
}
```

**Error Responses**:
- `400 Bad Request`: Invalid date format or date not a Monday
- `400 Bad Request`: Date more than 4 weeks in the future
- `400 Bad Request`: Topic is empty or too long

**Example**:

```bash
curl -X PUT http://localhost:5000/api/topics/2024-02-12 \
  -H "Content-Type: application/json" \
  -d '{"topic": "Forgiveness and Reconciliation"}'
```

---

### Archive Endpoints

#### List Available Weeks

Retrieves list of weeks that have devotionals.

**Endpoint**: `GET /api/archive/weeks`

**Response**: `200 OK`

```json
{
  "weeks": [
    {
      "week_start": "2024-01-15",
      "week_end": "2024-01-21",
      "topic": "Faith and Trust",
      "devotional_count": 7
    },
    {
      "week_start": "2024-01-08",
      "week_end": "2024-01-14",
      "topic": "Love and Compassion",
      "devotional_count": 6
    },
    {
      "week_start": "2024-01-01",
      "week_end": "2024-01-07",
      "topic": "New Beginnings",
      "devotional_count": 5
    }
  ]
}
```

**Example**:

```bash
curl http://localhost:5000/api/archive/weeks
```

---

#### Search Devotionals

Searches devotionals by topic, date range, or text content.

**Endpoint**: `GET /api/archive/search`

**Query Parameters**:
- `q` (optional): Search query for text content
- `topic` (optional): Filter by topic
- `start_date` (optional): Start date (YYYY-MM-DD)
- `end_date` (optional): End date (YYYY-MM-DD)
- `limit` (optional): Maximum results (default: 20, max: 100)

**Response**: `200 OK`

```json
{
  "results": [
    {
      "date": "2024-01-15",
      "topic": "Faith and Trust",
      "preview": "Today we reflect on the nature of faith...",
      "audio_url": "/media/2024-01-15/devotional.mp3",
      "image_url": "/media/2024-01-15/cover.jpg",
      "duration": 1200
    }
  ],
  "total": 1,
  "query": {
    "q": "faith",
    "start_date": "2024-01-01",
    "end_date": "2024-01-31"
  }
}
```

**Example**:

```bash
curl "http://localhost:5000/api/archive/search?q=faith&start_date=2024-01-01&end_date=2024-01-31"
```

---

### Status Endpoints

#### Get System Status

Retrieves overall system health and status.

**Endpoint**: `GET /api/status`

**Response**: `200 OK`

```json
{
  "status": "healthy",
  "checks": {
    "ollama_connection": "ok",
    "storage_available": "ok",
    "tts_engine": "ok",
    "scheduler": "ok"
  },
  "storage": {
    "total_gb": 100,
    "used_gb": 25,
    "free_gb": 75
  },
  "devotionals": {
    "total_count": 45,
    "latest_date": "2024-01-15"
  },
  "timestamp": "2024-01-15T12:30:00Z"
}
```

**Status Values**:
- `healthy`: All systems operational
- `degraded`: Some non-critical issues
- `unhealthy`: Critical issues affecting functionality

**Example**:

```bash
curl http://localhost:5000/api/status
```

---

#### Get Generation Status

Retrieves status of devotional generation process.

**Endpoint**: `GET /api/status/generation`

**Query Parameters**:
- `job_id` (optional): Specific job ID to check

**Response**: `200 OK`

```json
{
  "job_id": "gen_20240115_060000",
  "status": "running",
  "started_at": "2024-01-15T06:00:00Z",
  "progress_percent": 65,
  "current_step": "Synthesizing audio",
  "steps": [
    {
      "name": "Retrieve topic",
      "status": "completed",
      "duration_seconds": 0.5
    },
    {
      "name": "Generate content",
      "status": "completed",
      "duration_seconds": 45.2
    },
    {
      "name": "Synthesize audio",
      "status": "running",
      "duration_seconds": 12.3
    },
    {
      "name": "Integrate music",
      "status": "pending"
    },
    {
      "name": "Store devotional",
      "status": "pending"
    }
  ]
}
```

**Status Values**:
- `pending`: Job queued but not started
- `running`: Job currently executing
- `completed`: Job finished successfully
- `failed`: Job failed with errors

**Example**:

```bash
curl "http://localhost:5000/api/status/generation?job_id=gen_20240115_060000"
```

---

## Error Codes

| HTTP Status | Error Type | Description |
|-------------|------------|-------------|
| 400 | `BadRequestError` | Invalid request parameters or body |
| 404 | `NotFoundError` | Requested resource not found |
| 409 | `ConflictError` | Resource conflict (e.g., generation already running) |
| 422 | `ValidationError` | Request validation failed |
| 500 | `InternalServerError` | Unexpected server error |
| 503 | `ServiceUnavailableError` | External service unavailable (e.g., Ollama) |

## Rate Limiting

Currently, no rate limiting is implemented. Future versions may implement rate limiting with the following headers:

- `X-RateLimit-Limit`: Maximum requests per time window
- `X-RateLimit-Remaining`: Remaining requests in current window
- `X-RateLimit-Reset`: Time when the rate limit resets (Unix timestamp)

## Webhooks

Webhook support is planned for future releases to notify external systems of:
- Devotional generation completion
- Generation failures
- Configuration changes

## Versioning

The API currently does not use versioning. Future versions will use URL-based versioning:

```
/api/v1/devotional/today
/api/v2/devotional/today
```

## Examples

### Complete Workflow Example

```bash
# 1. Check system status
curl http://localhost:5000/api/status

# 2. Get available voices
curl http://localhost:5000/api/config/voices

# 3. Update configuration
curl -X PUT http://localhost:5000/api/config \
  -H "Content-Type: application/json" \
  -d '{
    "devotional_length_minutes": 20,
    "tts_voice": "en_US-male-medium"
  }'

# 4. Set topic for next week
curl -X PUT http://localhost:5000/api/topics/2024-01-22 \
  -H "Content-Type: application/json" \
  -d '{"topic": "Love and Compassion"}'

# 5. Trigger manual generation
curl -X POST http://localhost:5000/api/devotional/generate

# 6. Check generation status
curl http://localhost:5000/api/status/generation

# 7. Get today's devotional
curl http://localhost:5000/api/devotional/today

# 8. Browse archive
curl http://localhost:5000/api/archive/weeks

# 9. Search devotionals
curl "http://localhost:5000/api/archive/search?topic=Faith"
```

## Client Libraries

Client libraries are planned for future releases:
- Python SDK
- JavaScript/TypeScript SDK
- Go SDK

## Support

For API issues or questions:
- Open an issue on GitHub
- Check the troubleshooting guide in README.md
- Review application logs for detailed error information
