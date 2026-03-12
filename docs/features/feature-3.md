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

# Notice
  - Use isolation folder to implementment code.
  - Add .env and env.example to support AWS credential