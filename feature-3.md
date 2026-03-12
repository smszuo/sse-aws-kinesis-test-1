# Supports AWS Trascribe format

## Status
In Progress

## Descrption
Add api `/push-aws-transcribe` for AWS lambda. accept data and show on the page.

There are three examples for format:
```

# 1

{"event": "TRANSCRIPT_RAW_RESULT", "channel": "from_customer", "contact_id": "4222c75b-2e74-4f85-8292-1afc52700ce8", "final_count": 1, "timestamp_ms": 1773209511675, "result": {"result_id": "c33cdab1-f967-497c-be81-0c5569c5b6a1", "is_partial": true, "start_ms": 5486, "end_ms": 6496, "alternatives": [{"transcript": "Hello,", "items": [{"type": null, "content": "Hello", "start_ms": 5496, "end_ms": 5526}, {"type": null, "content": ",", "start_ms": 5526, "end_ms": 5526}]}]}}

# 2

{"event": "TRANSCRIPT_RAW_RESULT", "channel": "to_customer", "contact_id": "4222c75b-2e74-4f85-8292-1afc52700ce8", "final_count": 4, "timestamp_ms": 1773209528744, "result": {"result_id": "df4287b4-fe00-4886-8f9e-496110a9686b", "is_partial": false, "start_ms": 58046, "end_ms": 58846, "alternatives": [{"transcript": "a", "items": [{"type": null, "content": "a", "start_ms": 58086, "end_ms": 58686}]}]}}

# 3
{"event": "TRANSCRIPT_RESULT", "channel": "to_customer", "contact_id": "4222c75b-2e74-4f85-8292-1afc52700ce8", "is_partial": false, "result_id": "df4287b4-fe00-4886-8f9e-496110a9686b", "start_ms": 58046, "end_ms": 58846, "transcript": "a", "final_count": 4, "timestamp_ms": 1773209528744}
```