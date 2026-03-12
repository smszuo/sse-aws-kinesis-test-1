"""WebSocket handler for receiving audio streams from Lambda and transcribing to text."""
import json
import logging

from fastapi import WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from server.audio_transcriber import AudioTranscriber
from server.sse_manager import SSEManager

logger = logging.getLogger(__name__)


async def handle_audio_stream(websocket: WebSocket, sse_manager: SSEManager) -> None:
    """
    Handle a WebSocket connection for audio streaming.

    Protocol:
    1. First message must be JSON: {"contactId": "xxx", "participantRole": "CUSTOMER"}
       - contactId is required
       - participantRole is optional (defaults to "CUSTOMER")
    2. Subsequent messages are binary audio chunks (16kHz, 16-bit, mono PCM)
    3. Connection close stops transcription

    Args:
        websocket: The WebSocket connection.
        sse_manager: SSE manager for broadcasting transcripts to clients.
    """
    await websocket.accept()
    logger.info("Audio stream WebSocket connection accepted")

    transcriber: AudioTranscriber | None = None
    connection_closed = False

    async def safe_close(code: int, reason: str) -> None:
        """Safely close WebSocket if not already closed."""
        nonlocal connection_closed
        if not connection_closed and websocket.client_state == WebSocketState.CONNECTED:
            try:
                await websocket.close(code=code, reason=reason)
            except RuntimeError:
                pass  # Already closed
        connection_closed = True

    try:
        # Wait for initial configuration message
        init_data = await websocket.receive_text()
        config = json.loads(init_data)

        contact_id = config.get("contactId")
        if not contact_id:
            await safe_close(4000, "Missing contactId in initial message")
            return

        participant_role = config.get("participantRole", "CUSTOMER")
        language = config.get("language", "en-US")
        
        # Audio format configuration (defaults to 16kHz, 16-bit, mono)
        sample_rate = config.get("sampleRate", 16000)
        bits_per_sample = config.get("bitsPerSample", 16)
        channels = config.get("channels", 1)

        logger.info(
            f"Audio stream initialized: contactId={contact_id}, "
            f"participantRole={participant_role}, language={language}, "
            f"audio={sample_rate}Hz/{bits_per_sample}bit/{channels}ch"
        )

        # Create transcript callback that broadcasts to SSE clients
        async def on_transcript(segment: dict) -> None:
            await sse_manager.broadcast(segment)

        # Initialize and start the transcriber
        transcriber = AudioTranscriber(
            contact_id=contact_id,
            on_transcript=on_transcript,
            language=language,
            participant_role=participant_role,
            sample_rate=sample_rate,
            bits_per_sample=bits_per_sample,
            channels=channels,
        )
        await transcriber.start()

        # Process incoming audio chunks
        while True:
            message = await websocket.receive()

            # Check for disconnect message
            if message.get("type") == "websocket.disconnect":
                logger.info("Received WebSocket disconnect message")
                connection_closed = True
                break

            if "bytes" in message:
                # Binary audio data
                audio_chunk = message["bytes"]
                transcriber.push_audio_chunk(audio_chunk)
            elif "text" in message:
                # Could be a control message
                text = message["text"]
                try:
                    control = json.loads(text)
                    if control.get("type") == "stop":
                        logger.info(f"Received stop signal for contact: {contact_id}")
                        break
                except json.JSONDecodeError:
                    logger.warning(f"Received unexpected text message: {text[:100]}")

    except WebSocketDisconnect:
        logger.info("Audio stream WebSocket disconnected")
        connection_closed = True
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        await safe_close(4001, str(e))
    except RuntimeError as e:
        # Handle "Cannot call receive once disconnect" error
        if "disconnect" in str(e).lower():
            logger.info("WebSocket already disconnected")
            connection_closed = True
        else:
            logger.exception(f"Runtime error in audio stream handler: {e}")
    except Exception as e:
        logger.exception(f"Error in audio stream handler: {e}")
        await safe_close(4002, "Internal server error")
    finally:
        if transcriber:
            await transcriber.stop()
            logger.info("Audio transcriber stopped and cleaned up")
