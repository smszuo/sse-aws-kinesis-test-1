"""Azure Speech to Text transcriber using PushAudioInputStream for real-time transcription."""
import asyncio
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Callable, Awaitable

import azure.cognitiveservices.speech as speechsdk

logger = logging.getLogger(__name__)


class AudioTranscriber:
    """Wraps Azure Speech SDK for real-time audio transcription with push stream."""

    def __init__(
        self,
        contact_id: str,
        on_transcript: Callable[[dict], Awaitable[None]],
        language: str = "en-US",
        participant_role: str = "CUSTOMER",
        sample_rate: int = 16000,
        bits_per_sample: int = 16,
        channels: int = 1,
    ):
        """
        Initialize the audio transcriber.

        Args:
            contact_id: Unique identifier for the contact/session.
            on_transcript: Async callback invoked with transcript data (partial or final).
            language: Language code for speech recognition (default: en-US).
            participant_role: Role of the speaker (default: CUSTOMER).
            sample_rate: Audio sample rate in Hz (default: 16000).
            bits_per_sample: Bits per sample (default: 16).
            channels: Number of audio channels (default: 1 for mono).
        """
        self._contact_id = contact_id
        self._on_transcript = on_transcript
        self._language = language
        self._participant_role = participant_role
        self._loop = asyncio.get_event_loop()

        # Azure credentials from environment
        speech_key = os.environ.get("AZURE_SPEECH_KEY")
        speech_region = os.environ.get("AZURE_SPEECH_REGION")

        if not speech_key or not speech_region:
            raise ValueError(
                "AZURE_SPEECH_KEY and AZURE_SPEECH_REGION environment variables must be set"
            )

        # Create audio format matching the input audio
        audio_format = speechsdk.audio.AudioStreamFormat(
            samples_per_second=sample_rate,
            bits_per_sample=bits_per_sample,
            channels=channels,
        )
        logger.info(
            f"Audio format: {sample_rate}Hz, {bits_per_sample}bit, {channels}ch"
        )

        # Create push stream for feeding audio data with specified format
        self._push_stream = speechsdk.audio.PushAudioInputStream(stream_format=audio_format)
        audio_config = speechsdk.audio.AudioConfig(stream=self._push_stream)

        # Configure speech recognizer
        speech_config = speechsdk.SpeechConfig(
            subscription=speech_key, region=speech_region
        )
        speech_config.speech_recognition_language = self._language

        self._recognizer = speechsdk.SpeechRecognizer(
            speech_config=speech_config, audio_config=audio_config
        )

        # Track transcript IDs for partial -> final mapping
        self._current_transcript_id: str | None = None

        # Register event handlers
        self._recognizer.recognizing.connect(self._on_recognizing)
        self._recognizer.recognized.connect(self._on_recognized)
        self._recognizer.canceled.connect(self._on_canceled)
        self._recognizer.session_stopped.connect(self._on_session_stopped)

        self._is_running = False

    def _build_segment(self, text: str, is_partial: bool) -> dict:
        """Build a transcript segment matching the Kinesis data format."""
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        if self._current_transcript_id is None:
            self._current_transcript_id = str(uuid.uuid4())

        segment_id = str(uuid.uuid4())

        if is_partial:
            # Utterance format for partial transcripts
            return {
                "Segments": [
                    {
                        "Utterance": {
                            "ParticipantId": self._participant_role,
                            "ParticipantRole": self._participant_role,
                            "Id": segment_id,
                            "TranscriptId": self._current_transcript_id,
                            "PartialContent": text,
                            "Time": {"AbsoluteTime": now},
                        }
                    }
                ],
                "ContactId": self._contact_id,
            }
        else:
            # Transcript format for final transcripts
            transcript_id = self._current_transcript_id
            # Reset for next utterance
            self._current_transcript_id = None
            return {
                "Segments": [
                    {
                        "Transcript": {
                            "ParticipantId": self._participant_role,
                            "ParticipantRole": self._participant_role,
                            "Id": transcript_id,
                            "Content": text,
                            "Time": {"AbsoluteTime": now},
                        }
                    }
                ],
                "ContactId": self._contact_id,
            }

    def _on_recognizing(self, evt: speechsdk.SpeechRecognitionEventArgs) -> None:
        """Handle partial recognition results."""
        if evt.result.reason == speechsdk.ResultReason.RecognizingSpeech:
            text = evt.result.text
            if text:
                segment = self._build_segment(text, is_partial=True)
                asyncio.run_coroutine_threadsafe(
                    self._on_transcript(segment), self._loop
                )

    def _on_recognized(self, evt: speechsdk.SpeechRecognitionEventArgs) -> None:
        """Handle final recognition results."""
        if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
            text = evt.result.text
            if text:
                segment = self._build_segment(text, is_partial=False)
                asyncio.run_coroutine_threadsafe(
                    self._on_transcript(segment), self._loop
                )

    def _on_canceled(self, evt: speechsdk.SpeechRecognitionCanceledEventArgs) -> None:
        """Handle recognition cancellation."""
        if evt.reason == speechsdk.CancellationReason.Error:
            logger.error(
                f"Speech recognition canceled: {evt.error_details} (code: {evt.error_code})"
            )
        else:
            logger.info(f"Speech recognition canceled: {evt.reason}")

    def _on_session_stopped(self, evt: speechsdk.SessionEventArgs) -> None:
        """Handle session stopped event."""
        logger.info(f"Speech recognition session stopped: {evt.session_id}")
        self._is_running = False

    async def start(self) -> None:
        """Start continuous recognition."""
        if self._is_running:
            return

        logger.info(f"Starting audio transcription for contact: {self._contact_id}")
        self._is_running = True
        self._recognizer.start_continuous_recognition_async()

    async def stop(self) -> None:
        """Stop continuous recognition and clean up resources."""
        if not self._is_running:
            return

        logger.info(f"Stopping audio transcription for contact: {self._contact_id}")
        self._recognizer.stop_continuous_recognition_async()
        self._push_stream.close()
        self._is_running = False

    def push_audio_chunk(self, audio_data: bytes) -> None:
        """
        Push an audio chunk to the recognizer.

        Args:
            audio_data: Raw audio bytes (expected format: 16kHz, 16-bit, mono PCM).
        """
        if self._is_running:
            self._push_stream.write(audio_data)

    @property
    def is_running(self) -> bool:
        """Check if the transcriber is currently running."""
        return self._is_running
