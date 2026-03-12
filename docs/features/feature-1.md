# Real-time Transcript Display

## Status
Done

## Description
SSE server that receives AWS Transcribe format transcript data from Lambda and displays it in real-time on a web page.

## API Endpoints

### `GET /transcript-stream`
SSE endpoint for clients to receive real-time transcript updates.

### `POST /push`
Endpoint for Lambda to push AWS Transcribe format transcript data.

### `GET /health`
Health check endpoint.

## AWS Transcribe Format Examples

### 1. Partial transcript (TRANSCRIPT_RAW_RESULT with is_partial: true)
```json
{
  "event": "TRANSCRIPT_RAW_RESULT",
  "channel": "from_customer",
  "contact_id": "4222c75b-2e74-4f85-8292-1afc52700ce8",
  "final_count": 1,
  "timestamp_ms": 1773209511675,
  "result": {
    "result_id": "c33cdab1-f967-497c-be81-0c5569c5b6a1",
    "is_partial": true,
    "start_ms": 5486,
    "end_ms": 6496,
    "alternatives": [
      {
        "transcript": "Hello,",
        "items": [
          {"type": null, "content": "Hello", "start_ms": 5496, "end_ms": 5526},
          {"type": null, "content": ",", "start_ms": 5526, "end_ms": 5526}
        ]
      }
    ]
  }
}
```

### 2. Final transcript (TRANSCRIPT_RAW_RESULT with is_partial: false)
```json
{
  "event": "TRANSCRIPT_RAW_RESULT",
  "channel": "to_customer",
  "contact_id": "4222c75b-2e74-4f85-8292-1afc52700ce8",
  "final_count": 4,
  "timestamp_ms": 1773209528744,
  "result": {
    "result_id": "df4287b4-fe00-4886-8f9e-496110a9686b",
    "is_partial": false,
    "start_ms": 58046,
    "end_ms": 58846,
    "alternatives": [
      {
        "transcript": "a",
        "items": [
          {"type": null, "content": "a", "start_ms": 58086, "end_ms": 58686}
        ]
      }
    ]
  }
}
```

### 3. Simplified final transcript (TRANSCRIPT_RESULT)
```json
{
  "event": "TRANSCRIPT_RESULT",
  "channel": "to_customer",
  "contact_id": "4222c75b-2e74-4f85-8292-1afc52700ce8",
  "is_partial": false,
  "result_id": "df4287b4-fe00-4886-8f9e-496110a9686b",
  "start_ms": 58046,
  "end_ms": 58846,
  "transcript": "a",
  "final_count": 4,
  "timestamp_ms": 1773209528744
}
```

## Channel Mapping
- `from_customer` → CUSTOMER (displayed with green border)
- `to_customer` → AGENT (displayed with blue border)

## Client Features
- Real-time transcript display
- Live Caption for customer transcripts
- Partial transcript updates (shown with dashed border)
- Auto-scroll to latest transcript
