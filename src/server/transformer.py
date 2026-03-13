"""Transform AWS Transcribe format to internal segment format."""
from datetime import datetime, timezone
from typing import Any


# Channel to participant role mapping
CHANNEL_TO_ROLE = {
    "from_customer": "CUSTOMER",
    "to_customer": "AGENT",
    "from_agent": "AGENT",
}


def transform_aws_transcribe(data: dict[str, Any]) -> dict[str, Any]:
    """
    Transform AWS Transcribe format to internal segment format.
    
    Supports both TRANSCRIPT_RAW_RESULT and TRANSCRIPT_RESULT event types.
    """
    event_type = data.get("event", "")
    channel = data.get("channel", "")
    contact_id = data.get("contact_id", "")
    timestamp_ms = data.get("timestamp_ms", 0)
    
    # Map channel to participant role
    participant_role = CHANNEL_TO_ROLE.get(channel, channel.upper())
    
    # Convert timestamp_ms to ISO format
    if timestamp_ms:
        absolute_time = datetime.fromtimestamp(
            timestamp_ms / 1000, tz=timezone.utc
        ).isoformat().replace("+00:00", "Z")
    else:
        absolute_time = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    
    # Extract transcript text and metadata based on event type
    if event_type == "TRANSCRIPT_RAW_RESULT":
        result = data.get("result", {})
        is_partial = result.get("is_partial", data.get("is_partial", True))
        result_id = result.get("result_id", "")
        alternatives = result.get("alternatives", [])
        transcript_text = alternatives[0].get("transcript", "") if alternatives else ""
    elif event_type == "TRANSCRIPT_RESULT":
        is_partial = data.get("is_partial", False)
        result_id = data.get("result_id", "")
        transcript_text = data.get("transcript", "")
    else:
        # Unknown event type, try to extract what we can
        is_partial = data.get("is_partial", False)
        result_id = data.get("result_id", "")
        transcript_text = data.get("transcript", "")
    
    # Build segment
    if is_partial:
        segment = {
            "Utterance": {
                "ParticipantId": participant_role,
                "ParticipantRole": participant_role,
                "Id": result_id,
                "TranscriptId": result_id,
                "PartialContent": transcript_text,
                "Time": {"AbsoluteTime": absolute_time},
            }
        }
    else:
        segment = {
            "Transcript": {
                "ParticipantId": participant_role,
                "ParticipantRole": participant_role,
                "Id": result_id,
                "Content": transcript_text,
                "Time": {"AbsoluteTime": absolute_time},
            }
        }
    
    return {
        "Segments": [segment],
        "ContactId": contact_id,
    }
