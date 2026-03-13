"""AI Transcript Analysis & Chat API routes."""
import logging
import os
import uuid
from datetime import datetime, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException

from src.transcript_storage import get_storage
from src.ai_assistant import (
    get_ai_provider,
    AnalysisRequest,
    AnalysisResponse,
    ExtractedInfo,
    RecommendedAction,
    ChatRequest,
    ChatResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/transcripts", tags=["AI"])

# Configuration
WORK_ORDER_BASE_URL = os.getenv("WORK_ORDER_BASE_URL", "/work-orders")
APPOINTMENTS_BASE_URL = os.getenv("APPOINTMENTS_BASE_URL", "/appointments")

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


def _build_recommended_action(
    scenario: str,
    contact_id: str,
    extracted_info: dict,
) -> RecommendedAction | None:
    """Build recommended action based on detected scenario."""
    
    if scenario == "work_order_request":
        # Build work order URL with prefill data
        params = {"contact_id": contact_id, "type": "repair"}
        prefill = {}
        
        if extracted_info.get("asset_type"):
            params["asset"] = extracted_info["asset_type"]
            prefill["asset_type"] = extracted_info["asset_type"]
        
        if extracted_info.get("issue_description"):
            prefill["issue"] = extracted_info["issue_description"]
        
        if extracted_info.get("customer_address"):
            prefill["customer_address"] = extracted_info["customer_address"]
        
        if extracted_info.get("priority"):
            prefill["priority"] = extracted_info["priority"]
        
        url = f"{WORK_ORDER_BASE_URL}/new?{urlencode(params)}"
        
        return RecommendedAction(
            type="create_work_order",
            label="Create Work Order",
            url=url,
            prefill=prefill if prefill else None,
        )
    
    elif scenario == "appointment_scheduling":
        url = f"{APPOINTMENTS_BASE_URL}/new?contact_id={contact_id}"
        return RecommendedAction(
            type="schedule_appointment",
            label="Schedule Appointment",
            url=url,
            prefill=None,
        )
    
    return None


@router.post("/{contact_id}/analyze", response_model=AnalysisResponse)
async def analyze_transcript(
    contact_id: str,
    request: AnalysisRequest | None = None,
):
    """Analyze a transcript and detect scenario with recommended action."""
    provider_name = request.provider if request else "openai"
    
    try:
        transcript_text = _get_transcript_text(contact_id)
        ai_provider = get_ai_provider(provider_name)
        analysis = ai_provider.analyze(transcript_text)
        
        # Build extracted info
        raw_info = analysis.get("extracted_info", {})
        extracted_info = ExtractedInfo(
            asset_type=raw_info.get("asset_type"),
            issue_description=raw_info.get("issue_description"),
            customer_address=raw_info.get("customer_address"),
            priority=raw_info.get("priority", "normal"),
            work_order_number=raw_info.get("work_order_number"),
        )
        
        # Build recommended action
        recommended_action = _build_recommended_action(
            scenario=analysis["scenario"],
            contact_id=contact_id,
            extracted_info=raw_info,
        )
        
        return AnalysisResponse(
            contact_id=contact_id,
            scenario=analysis["scenario"],
            confidence=analysis["confidence"],
            summary=analysis["summary"],
            extracted_info=extracted_info,
            recommended_action=recommended_action,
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
