#!/bin/bash
# Push transcript segments with 3 second delays to simulate real-time conversation

# Start a stream
curl -X POST http://localhost:8999/contacts/streams/status \
  -H "Content-Type: application/json" \
  -d '{
    "ContactId": "test-123",
    "AgentUsername": "awsconnecttest2",
    "StreamArn": "arn:aws:kinesisvideo:us-east-1:123:stream/test",
    "StreamStatus": "Started"
  }'
sleep 3

# Customer: Initial complaint
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-001",
    "channel": "from_customer",
    "transcript": "Hi, my air conditioning unit is not working at all. It just stopped cooling yesterday.",
    "is_partial": false,
    "start_ms": 0,
    "end_ms": 5000,
    "timestamp_ms": 1710320000000
  }'
sleep 3

# Agent: Greeting and acknowledgment
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-002",
    "channel": "from_agent",
    "transcript": "Hello! I am sorry to hear about your AC issue. Let me help you with that. Can you tell me what model you have?",
    "is_partial": false,
    "start_ms": 5000,
    "end_ms": 12000,
    "timestamp_ms": 1710320005000
  }'

# propmt user to use AI to get next action
echo "Please use AI to get next action"
sleep 30

# Customer: More details
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-003",
    "channel": "from_customer",
    "transcript": "It is a Carrier unit, about 3 years old. The fan runs but no cold air comes out. I already checked the thermostat and it is set correctly.",
    "is_partial": false,
    "start_ms": 12000,
    "end_ms": 22000,
    "timestamp_ms": 1710320012000
  }'
sleep 3

# Agent: Troubleshooting
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-004",
    "channel": "from_agent",
    "transcript": "Thank you for that information. It sounds like it could be a refrigerant issue or a compressor problem. Have you noticed any unusual sounds or ice buildup on the unit?",
    "is_partial": false,
    "start_ms": 22000,
    "end_ms": 32000,
    "timestamp_ms": 1710320022000
  }'
sleep 3

# Customer: Requesting work order
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-005",
    "channel": "from_customer",
    "transcript": "No ice, but there is a clicking sound when it tries to start. I would like to request a work order to have a technician come out and fix it please.",
    "is_partial": false,
    "start_ms": 32000,
    "end_ms": 42000,
    "timestamp_ms": 1710320032000
  }'
sleep 3

# Agent: Confirming work order
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-006",
    "channel": "from_agent",
    "transcript": "Absolutely, I will create a work order for you right now. A technician will contact you within 24 hours to schedule a visit. Is your address still 123 Main Street?",
    "is_partial": false,
    "start_ms": 42000,
    "end_ms": 52000,
    "timestamp_ms": 1710320042000
  }'
sleep 3

# Customer: Confirmation
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-007",
    "channel": "from_customer",
    "transcript": "Yes, that is correct. Thank you so much for your help!",
    "is_partial": false,
    "start_ms": 52000,
    "end_ms": 58000,
    "timestamp_ms": 1710320052000
  }'
sleep 3

# Agent: Closing
curl -X POST http://localhost:8999/push \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "ac-workorder-002",
    "agent_username": "awsconnecttest2",
    "result_id": "seg-008",
    "channel": "from_agent",
    "transcript": "You are welcome! Your work order number is WO-2024-5678. Is there anything else I can help you with today?",
    "is_partial": false,
    "start_ms": 58000,
    "end_ms": 66000,
    "timestamp_ms": 1710320058000
  }'

sleep 3

# Stop a stream (banner auto-hides after 5 seconds)
curl -X POST http://localhost:8999/contacts/streams/status \
  -H "Content-Type: application/json" \
  -d '{
    "ContactId": "test-123",
    "AgentUsername": "awsconnecttest2",
    "StreamArn": "arn:aws:kinesisvideo:us-east-1:123:stream/test",
    "StreamStatus": "Stopped"
  }'
  
echo ""
echo "Done! All transcript segments pushed."