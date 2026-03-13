"""AI Transcript Analysis & Chat API routes."""
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from src.transcript_storage import get_storage
from src.ai_assistant import (
    get_ai_provider,
    AnalysisRequest,
    AnalysisResponse,
    ChatRequest,
    ChatResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/transcripts", tags=["AI"])

# In-memory conversation store for multi-turn chat
_conversation_store: dict[str, list[dict[str, str]]] = {}
_transcript_storage = get_storage()


def _get_transcript_text(contact_id: str) -> str:
    """Load transcript segments and format as readable text."""
    segments = _transcript_storage.get_segments(contact_id)
    if not segments:
        raise HTTPException(
            status_code=404,
            detail=f"No transcript found for contact: {contact_id}"
        )
    
    lines = []
    for seg in segments:
        role = seg.get("participant_role", "UNKNOWN")
        content = seg.get("content", "")
        if content:
            lines.append(f"{role}: {content}")
    
    return "\n".join(lines)


@router.post("/{contact_id}/analyze", response_model=AnalysisResponse)
async def analyze_transcript(
    contact_id: str,
    request: AnalysisRequest | None = None,
):
    """Analyze a transcript and return structured insights."""
    provider_name = request.provider if request else "openai"
    
    try:
        transcript_text = _get_transcript_text(contact_id)
        ai_provider = get_ai_provider(provider_name)
        analysis = ai_provider.analyze(transcript_text)
        
        return AnalysisResponse(
            contact_id=contact_id,
            summary=analysis["summary"],
            sentiment=analysis["sentiment"],
            key_topics=analysis["key_topics"],
            action_items=analysis["action_items"],
            satisfaction_score=analysis["satisfaction_score"],
            analyzed_at=datetime.now(timezone.utc),
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Analysis failed for {contact_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.post("/{contact_id}/chat", response_model=ChatResponse)
async def chat_transcript(contact_id: str, request: ChatRequest):
    """Chat with AI about the transcript."""
    try:
        transcript_text = _get_transcript_text(contact_id)
        ai_provider = get_ai_provider()
        
        conversation_id = request.conversation_id or str(uuid.uuid4())
        history = _conversation_store.get(conversation_id, [])
        
        response_text = ai_provider.chat(
            transcript=transcript_text,
            message=request.message,
            history=history if history else None,
        )
        
        history.append({"role": "user", "content": request.message})
        history.append({"role": "assistant", "content": response_text})
        _conversation_store[conversation_id] = history
        
        return ChatResponse(
            contact_id=contact_id,
            response=response_text,
            conversation_id=conversation_id,
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Chat failed for {contact_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")
