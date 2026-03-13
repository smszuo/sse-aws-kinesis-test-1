# AI Transcript Analysis & Chat

## Status
Completed

## Description
Provide AI-powered features for call transcripts:
1. **Analyze**: Detect scenarios from transcript and provide actionable recommendations with links
2. **Chat**: Interactive chat with AI about the transcript content

## Scenarios

AI analyzes the transcript to detect specific scenarios and provides appropriate actions.

### Scenario 1: Work Order Request
**Trigger**: Customer reports equipment/asset not working and needs repair service.

**Detection Keywords**: 
- "not working", "broken", "doesn't work", "stopped working"
- "work order", "technician", "repair", "fix"
- Asset types: "AC", "air conditioning", "heater", "HVAC", "appliance"

**AI Response**:
```json
{
  "scenario": "work_order_request",
  "confidence": 0.95,
  "summary": "Customer reports AC unit not cooling. Technician visit requested.",
  "recommended_action": {
    "type": "create_work_order",
    "label": "Create Work Order",
    "url": "https://your-crm.example.com/work-orders/new?type=repair&asset=AC&contact_id={contact_id}",
    "prefill": {
      "asset_type": "AC",
      "issue": "Unit not cooling, clicking sound when starting",
      "customer_address": "123 Main Street",
      "priority": "normal"
    }
  }
}
```

### Scenario 2: Appointment Scheduling
**Trigger**: Customer wants to schedule or reschedule an appointment.

**AI Response**:
```json
{
  "scenario": "appointment_scheduling",
  "confidence": 0.92,
  "summary": "Customer wants to schedule technician visit.",
  "recommended_action": {
    "type": "schedule_appointment",
    "label": "Schedule Appointment",
    "url": "https://your-crm.example.com/appointments/new?contact_id={contact_id}"
  }
}
```

## API Endpoints

### `POST /transcripts/{contact_id}/analyze`
Analyze transcript and detect scenario with recommended action.

**Response:**
```json
{
  "contact_id": "ac-workorder-002",
  "scenario": "work_order_request",
  "confidence": 0.95,
  "summary": "Customer reports AC unit not cooling. Fan runs but no cold air. Clicking sound detected. Customer requested work order for technician visit.",
  "recommended_action": {
    "type": "create_work_order",
    "label": "Create Work Order",
    "url": "https://your-crm.example.com/work-orders/new?type=repair&asset=AC&contact_id=ac-workorder-002",
    "prefill": {
      "asset_type": "AC - Carrier (3 years old)",
      "issue": "Fan runs but no cold air, clicking sound when starting",
      "customer_address": "123 Main Street",
      "priority": "normal"
    }
  },
  "analyzed_at": "2026-03-13T10:16:00Z"
}
```

### `POST /transcripts/{contact_id}/chat`
Chat with AI about the transcript.

**Request Body:**
```json
{
  "message": "What should I do next?",
  "conversation_id": "optional-session-id"
}
```

**Response:**
```json
{
  "contact_id": "ac-workorder-002",
  "response": "Based on the conversation, you should create a work order for the customer. They have a Carrier AC unit (3 years old) that's not cooling - the fan runs but no cold air comes out, and there's a clicking sound. Their address is 123 Main Street. Click the 'Create Work Order' button to proceed.",
  "conversation_id": "conv-abc123"
}
```

## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `AI_PROVIDER` | `openai` | AI provider |
| `OPENAI_API_KEY` | - | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI model name |
| `OPENAI_BASE_URL` | - | Custom OpenAI base URL (optional) |
| `WORK_ORDER_BASE_URL` | `/work-orders` | Base URL for work order system |

## Implementation

### Analysis Prompt
```
You are an AI assistant for a call center. Analyze this customer service transcript and detect the scenario.

SCENARIOS:
1. work_order_request - Customer reports equipment/asset not working, needs repair
2. appointment_scheduling - Customer wants to schedule/reschedule

TRANSCRIPT:
---
{transcript}
---

Respond in JSON format:
{
  "scenario": "work_order_request|appointment_scheduling",
  "confidence": 0.0-1.0,
  "summary": "Brief summary of the issue (1-2 sentences)",
  "extracted_info": {
    "asset_type": "if applicable",
    "issue_description": "if applicable", 
    "customer_address": "if mentioned",
    "priority": "urgent|normal|low"
  }
}
```

### Chat System Prompt
```
You are a helpful AI assistant for call center agents. You help agents understand the customer conversation and suggest next actions.

TRANSCRIPT:
---
{transcript}
---

Help the agent with their questions. Be concise and actionable. If the customer needs a work order, remind the agent to create one.
```

## UI Display

### Analysis Result Card
```
┌─────────────────────────────────────────────────┐
│ 🔍 AI Analysis                                  │
├─────────────────────────────────────────────────┤
│ DETECTED: Work Order Request                    │
│                                                 │
│ Customer reports AC unit not cooling.           │
│ Fan runs but no cold air. Clicking sound.       │
│                                                 │
│ ┌─────────────────────────────────────────────┐ │
│ │ 📋 Create Work Order                    [→] │ │
│ │                                             │ │
│ │ Asset: AC - Carrier (3 years old)           │ │
│ │ Issue: Fan runs, no cold air, clicking      │ │
│ │ Address: 123 Main Street                    │ │
│ └─────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────┘
```

## Usage Example

```bash
# After running push-example-1.sh, analyze the transcript
curl -X POST http://localhost:8999/transcripts/ac-workorder-002/analyze \
  -H "Content-Type: application/json"

# Chat about next steps
curl -X POST http://localhost:8999/transcripts/ac-workorder-002/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What information do I need for the work order?"}'
```
