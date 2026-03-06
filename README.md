
# Arch
```
AWS Connect (real-time audio)
        │
        ▼
Kinesis Data Stream (Base64 JSON)
        │
        ▼
Lambda (Consume Kinesis)
        │
        ▼
HTTP Request / Webhook → SSE Service
        │
        ▼
Browser EventSource
```