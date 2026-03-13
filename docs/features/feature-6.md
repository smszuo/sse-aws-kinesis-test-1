# Transcript Storage

## Status
Completed

## Description
Store transcript segments to local files or S3 for later retrieval and analysis.

## Storage Architecture

### File Structure
```
data/transcripts/{contact_id}/
└── segments.jsonl      # Line-delimited JSON (append-friendly, real-time)
```

### Segment Format (segments.jsonl)
Each line is a JSON object representing one transcript segment:
```json
{
  "id": "result-id-123",
  "contact_id": "4222c75b-2e74-4f85-8292-1afc52700ce8",
  "agent_username": "agent1",
  "channel": "from_customer",
  "participant_role": "CUSTOMER",
  "content": "Hello, I need help with my account",
  "start_ms": 0,
  "end_ms": 2500,
  "is_partial": false,
  "timestamp": "2026-03-13T10:00:00Z"
}
```

## Storage Options

### Option 1: Local File Storage (Default)
- Path: `data/transcripts/{contact_id}/segments.jsonl`
- Best for: Development, single-server deployment

### Option 2: S3 Storage
- Path: `s3://{bucket}/transcripts/{contact_id}/segments.jsonl`
- Best for: Production, multi-server deployment
- Requires: `TRANSCRIPT_S3_BUCKET` environment variable

## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `TRANSCRIPT_STORAGE` | `local` | Storage type: `local` or `s3` |
| `TRANSCRIPT_S3_BUCKET` | - | S3 bucket name (required if storage=s3) |
| `TRANSCRIPT_S3_PREFIX` | `transcripts` | S3 key prefix |

## Integration

Modify `POST /push` endpoint to store segments automatically:
- Only store **final segments** (not partial/interim results)
- Append to `segments.jsonl` in real-time

## Implementation

### Isolated Module Structure
The storage feature should be implemented as an **isolated module** under `src/transcript_storage/`:

```
src/
├── transcript_storage/          # Isolated storage module
│   ├── __init__.py              # Export get_storage(), TranscriptStorage
│   ├── base.py                  # Abstract TranscriptStorage base class
│   ├── local_storage.py         # LocalFileStorage implementation
│   ├── s3_storage.py            # S3Storage implementation
│   └── config.py                # Storage configuration
├── server/
│   └── app.py                   # Import and use storage module
data/
└── transcripts/                 # Local storage directory
    └── {contact_id}/
        └── segments.jsonl
```

### Module Interface (`src/transcript_storage/__init__.py`)
```python
from .base import TranscriptStorage
from .local_storage import LocalFileStorage
from .s3_storage import S3Storage
from .config import get_storage

__all__ = ["TranscriptStorage", "LocalFileStorage", "S3Storage", "get_storage"]
```

### Usage in app.py
```python
from fastapi import BackgroundTasks
from src.transcript_storage import get_storage

storage = get_storage()

@app.post("/push")
async def push_data(data: dict, background_tasks: BackgroundTasks):
    # ... existing SSE broadcast logic ...
    
    # Store final segments (non-blocking background task)
    if not data.get("is_partial", False):
        background_tasks.add_task(storage.append_segment, contact_id, segment)
```

## Performance Considerations

### Non-Blocking Storage with BackgroundTasks
- Storage writes are executed as **background tasks** after the response is sent
- **Zero latency impact** on the `/push` endpoint response
- Event loop is never blocked by file I/O
- Uses FastAPI's built-in `BackgroundTasks` for simplicity

### Trade-offs
| Aspect | Benefit | Risk |
|--------|---------|------|
| Response time | No delay | - |
| Throughput | High | - |
| Reliability | - | Queued writes lost if server crashes |
| Complexity | Simple | - |

### Future Scaling Options
If higher reliability is needed, can upgrade to:
- **Async Queue + Worker**: Persistent queue with dedicated worker
- **Batch Writes**: Accumulate segments and write in batches

## Benefits of Isolated Module
- **Separation of Concerns**: Storage logic is decoupled from server logic
- **Testability**: Can unit test storage independently
- **Extensibility**: Easy to add new storage backends (e.g., database)
- **Reusability**: Module can be imported by other parts of the application
