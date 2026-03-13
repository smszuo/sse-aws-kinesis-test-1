# Get Contact Stream Signal in AWS Connect

## Status
Done

## Description
Add a API [POST] `/contacts/streams/status`

## Request format
```json
  {
    "ContactId":"1234456",
    "AgentUsername": "alice",
    "StreamArn":"StreamArn123413241243",
    "StreamStatus":"Started"
  }
```
```json
  {
    "ContactId":"1234456",
    "AgentUsername": "alice",
    "StreamArn":"StreamArn123413241243",
    "StreamStatus":"Stopped"
  }
 ```

## Response
200

## Start consume logic 

When the API accept this start signal, data enter a FIFO queen, then job will consume this data use StreamArn to get audio stream and send to `AWS transcribe` to get trscripts the send to API `/push`.  
Here is a demo `tests/kvs_consumer_library_example3.py`

## Stop consume logic 
When the API accept this stop signal, job task will be stop.
NOTE: job task should be have a timeout that will automatic stop.

## Web Page Notification

When stream status changes, notify the web page via SSE:

### SSE Event Format
```json
{
  "type": "stream_status",
  "ContactId": "1234456",
  "AgentUsername": "alice",
  "StreamStatus": "Started"
}
```

### UI Display
- **Started**: Show green banner "🎙️ Call started - Live transcription active"
- **Stopped**: Show gray banner "📞 Call ended"
- Banner auto-hides after 5 seconds for "Stopped" status

### New Contact Session
When a new contact starts (StreamStatus = "Started"):
- Clear all previous transcript entries
- Reset live caption to initial state
- Clear AI chat history
- Reset current contact ID to the new one
- This ensures each call has a fresh session

# Notice
  - Use isolation folder to implementment code.
  - Add .env and env.example to support AWS credential