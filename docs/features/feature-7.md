# AI Transcript Analysis & Chat

## Status
Completed

## Description
Provide AI-powered features for call transcripts:
1. **Analyze**: Automatically analyze a transcript to extract insights (summary, sentiment, topics, action items)
2. **Chat**: Interactive chat with AI about the transcript content

## Features

### Feature 1: Transcript Analysis
Generate structured insights from a call transcript:
- **Summary**: Brief 2-3 sentence overview of the call
- **Sentiment**: Overall tone (positive/neutral/negative)
- **Key Topics**: Main subjects discussed (3-5 topics)
- **Action Items**: Follow-up tasks identified
- **Satisfaction Score**: Estimated customer satisfaction (1-10)

### Feature 2: Transcript Chat
Interactive Q&A about the transcript:
- Ask questions about what was discussed
- Get clarifications on specific parts
- Extract specific information (e.g., "What was the customer's issue?")
- Context-aware responses based on the full transcript

## API Endpoints

### `POST /transcripts/{contact_id}/analyze`
Analyze a transcript and return structured insights.

**Request Body (optional):**
```json
{
  "provider": "openai"  // Optional: "openai" (default)
  
}
```

**Response:**
```json
{
  "contact_id": "test-contact-001",
  "summary": "Customer called about a billing discrepancy on their account. Agent verified the issue and initiated a refund process.",
  "sentiment": "neutral",
  "key_topics": ["billing", "refund", "account verification"],
  "action_items": [
    "Process refund within 3-5 business days",
    "Send confirmation email to customer"
  ],
  "satisfaction_score": 7.5,
  "analyzed_at": "2026-03-13T10:16:00Z"
}
```

### `POST /transcripts/{contact_id}/chat`
Chat with AI about the transcript.

**Request Body:**
```json
{
  "message": "What was the customer's main issue?",
  "conversation_id": "optional-session-id"  // For multi-turn conversations
}
```

**Response:**
```json
{
  "contact_id": "test-contact-001",
  "response": "The customer's main issue was a billing discrepancy. They noticed an incorrect charge on their account and called to get it resolved.",
  "conversation_id": "conv-abc123"
}
```

## AI Provider Options

| Provider | Env Variable | Model | Best For |
|----------|--------------|-------|----------|
| OpenAI | `OPENAI_API_KEY` | gpt-4o | High quality, fast |


## Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `AI_PROVIDER` | `openai` | AI provider: `openai`
| `OPENAI_API_KEY` | - | OpenAI API key |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI model name |
| `OPENAI_BASE_URL` | `gpt-4o` | OpenAI model name |


## Implementation

### Isolated Module Structure
```
src/
├── ai_assistant/                    # Isolated AI module
│   ├── __init__.py                  # Export main functions
│   ├── base.py                      # AIProvider abstract base class
│   ├── openai_provider.py           # OpenAI implementation
│   ├── config.py                    # Configuration and factory
│   ├── prompts.py                   # System prompts for analysis/chat
│   └── models.py                    # Pydantic models for responses
├── server/
│   └── app.py                       # Add new endpoints
```

### AI Provider Interface (`src/ai_assistant/base.py`)
```python
from abc import ABC, abstractmethod

class AIProvider(ABC):
    @abstractmethod
    def analyze(self, transcript: str) -> dict:
        """Analyze transcript and return structured insights."""
        pass
    
    @abstractmethod
    def chat(self, transcript: str, message: str, history: list[dict] | None = None) -> str:
        """Chat about the transcript, optionally with conversation history."""
        pass
```

### Analysis Prompt
```
You are a call center quality analyst. Analyze this customer service call transcript and provide:

1. A brief summary (2-3 sentences)
2. Overall sentiment (positive/neutral/negative)
3. Key topics discussed (3-5 topics)
4. Action items or follow-ups needed
5. Customer satisfaction score (1-10)

Transcript:
---
{transcript}
---

Respond in JSON format:
{
  "summary": "...",
  "sentiment": "positive|neutral|negative",
  "key_topics": ["topic1", "topic2", ...],
  "action_items": ["action1", "action2", ...],
  "satisfaction_score": 7.5
}
```

### Chat System Prompt
```
You are a helpful assistant that answers questions about a customer service call transcript.

Here is the transcript:
---
{transcript}
---

Answer questions based only on the information in this transcript. If the answer is not in the transcript, say so.
```

## Usage Examples

### Analyze a transcript
```bash
curl -X POST http://localhost:8999/transcripts/test-contact-001/analyze \
  -H "Content-Type: application/json"
```

### Chat about a transcript
```bash
curl -X POST http://localhost:8999/transcripts/test-contact-001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What was the customer asking about?"}'
```

### Multi-turn conversation
```bash
# First message
curl -X POST http://localhost:8999/transcripts/test-contact-001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Summarize this call"}'

# Follow-up (using conversation_id from previous response)
curl -X POST http://localhost:8999/transcripts/test-contact-001/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What action items were mentioned?", "conversation_id": "conv-abc123"}'
```

## Dependencies

Add to `pyproject.toml`:
```toml
dependencies = [
    # ... existing
    "openai>=1.0.0",           # OpenAI provider
    # boto3 already present    # Bedrock provider (uses existing boto3)
    "httpx>=0.25.0",           # Ollama provider (HTTP client)
]
```

## Performance Considerations

- **Caching**: Cache analysis results to avoid re-analyzing the same transcript
- **Streaming**: For chat responses, consider SSE streaming for better UX
- **Rate Limiting**: Implement rate limiting for AI endpoints to control costs
- **Timeout**: Set reasonable timeouts for AI API calls (30-60 seconds)

## Security Considerations

- API keys should be stored in environment variables, never in code
- Consider adding authentication to AI endpoints
- Log AI usage for auditing and cost tracking
- Sanitize transcript content before sending to AI providers
