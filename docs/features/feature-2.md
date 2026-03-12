# Get Agent Status(Enable/Disable) for Stream Processing in AWS Connect

## Status
Done

## Description
Add a API [GET] `/agents/{AgentUsername}/audio-processing`
```json
{
  "enabled": true
}
{
  "enabled": false
}
```
Use simple a file to store status:
```
alice,1
bob,0
```