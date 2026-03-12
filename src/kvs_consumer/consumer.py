"""KVS Consumer for processing Amazon Connect audio streams with AWS Transcribe."""
import asyncio
import json
import logging
import struct
import threading
import time
import urllib.request
import urllib.error
from typing import Any

import boto3

from src.amazon_kinesis_video_consumer_library.kinesis_video_streams_parser import KvsConsumerLibrary
from src.amazon_kinesis_video_consumer_library.kinesis_video_fragment_processor import KvsFragementProcessor

from src.kvs_consumer.config import (
    AWS_REGION,
    CHUNK_BYTES,
    CHUNK_MS,
    ENABLE_PARTIAL_RESULTS,
    PUSH_HTTP_URL,
    SAMPLE_RATE,
    SAMPLE_WIDTH,
    TRANSCRIBE_LANGUAGE_CODE,
)

# Try to import amazon-transcribe SDK
try:
    from amazon_transcribe.client import TranscribeStreamingClient
    from amazon_transcribe.handlers import TranscriptResultStreamHandler
    _AMAZON_TRANSCRIBE_AVAILABLE = True
except ImportError:
    _AMAZON_TRANSCRIBE_AVAILABLE = False
    TranscribeStreamingClient = None

    class TranscriptResultStreamHandler:
        """Dummy base when SDK not installed."""
        def __init__(self, output_stream):
            self.output_stream = output_stream
        async def handle_events(self):
            pass

log = logging.getLogger(__name__)


def _ts_ms() -> int:
    """Return current timestamp in milliseconds."""
    return int(time.time() * 1000)


def _push_result_http(event: dict) -> None:
    """POST a transcript event to PUSH_HTTP_URL in a fire-and-forget daemon thread."""
    if not PUSH_HTTP_URL:
        return

    def _do_post():
        payload = json.dumps(event, ensure_ascii=False).encode('utf-8')
        req = urllib.request.Request(
            PUSH_HTTP_URL,
            data=payload,
            headers={'Content-Type': 'application/json'},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                status = resp.status
            if status < 200 or status >= 300:
                log.warning("[http-push] POST %s -> HTTP %d", PUSH_HTTP_URL, status)
        except Exception as exc:
            log.warning("[http-push] POST failed: %s", exc)

    threading.Thread(target=_do_post, daemon=True, name='http-push').start()


def parse_stream_name_from_arn(stream_arn: str) -> str:
    """
    Extract stream name from ARN.
    
    ARN format: arn:aws:kinesisvideo:region:account:stream/stream-name/timestamp
    """
    if not stream_arn:
        raise ValueError("StreamArn is empty")
    
    parts = stream_arn.split("/")
    if len(parts) >= 2:
        return parts[1]
    
    raise ValueError(f"Invalid StreamArn format: {stream_arn}")


class _TranscribeResultHandler(TranscriptResultStreamHandler):
    """Receives transcript events from Amazon Transcribe and pushes to HTTP endpoint."""

    def __init__(self, output_stream, channel_name: str, contact_id: str, agent_username: str, sender_ref=None):
        super().__init__(output_stream)
        self._channel = channel_name
        self._contact_id = contact_id
        self._agent_username = agent_username
        self._sender_ref = sender_ref
        self._final_count = 0

    async def handle_transcript_event(self, transcript_event):
        results = transcript_event.transcript.results
        for result in results:
            is_partial = result.is_partial
            alts = getattr(result, 'alternatives', None) or []
            best_text = alts[0].transcript if alts else ''
            if not best_text:
                continue

            if not is_partial:
                self._final_count += 1
                if self._sender_ref is not None:
                    self._sender_ref._transcript_result_count = self._final_count

            if is_partial:
                log.debug("[transcribe][%s] partial: %s", self._channel, best_text)
            else:
                log.info("[transcribe][%s] final #%d: %s", self._channel, self._final_count, best_text)

            # Skip partial results if not enabled
            if not ENABLE_PARTIAL_RESULTS and is_partial:
                continue

            # Build event for HTTP push
            event = {
                'event': 'TRANSCRIPT_RESULT',
                'channel': self._channel,
                'contact_id': self._contact_id,
                'agent_username': self._agent_username,
                'is_partial': is_partial,
                'result_id': result.result_id,
                'start_ms': int(result.start_time * 1000),
                'end_ms': int(result.end_time * 1000),
                'transcript': best_text,
                'timestamp_ms': _ts_ms(),
            }
            _push_result_http(event)


class TranscribeChannelSender:
    """Real-time Amazon Transcribe Streaming sender for one audio channel."""

    def __init__(self, channel_name: str, contact_id: str, agent_username: str):
        if not _AMAZON_TRANSCRIBE_AVAILABLE:
            raise ImportError("The 'amazon-transcribe' package is not installed.")
        
        self.channel_name = channel_name
        self.contact_id = contact_id
        self.agent_username = agent_username
        self._loop: asyncio.AbstractEventLoop | None = None
        self._audio_queue: asyncio.Queue | None = None
        self._asyncio_thread: threading.Thread | None = None
        self._stream_ready = threading.Event()
        self._stream_error: Exception | None = None
        self._total_chunks = 0
        self._total_bytes = 0
        self._transcript_result_count = 0

    def start(self):
        """Open the Transcribe streaming session."""
        self._loop = asyncio.new_event_loop()
        self._asyncio_thread = threading.Thread(
            target=self._run_async_session,
            name=f'transcribe-async-{self.channel_name}',
            daemon=True,
        )
        self._asyncio_thread.start()

        if not self._stream_ready.wait(timeout=15):
            raise TimeoutError(f"[{self.channel_name}] Transcribe stream did not become ready")
        if self._stream_error:
            raise self._stream_error

        log.info("[transcribe][%s] Session OPEN (lang=%s, rate=%d Hz)",
                 self.channel_name, TRANSCRIBE_LANGUAGE_CODE, SAMPLE_RATE)

    def send_chunk(self, pcm_chunk: bytes):
        """Thread-safe enqueue of a PCM chunk."""
        if self._loop is not None and self._audio_queue is not None:
            self._loop.call_soon_threadsafe(self._audio_queue.put_nowait, pcm_chunk)
            self._total_chunks += 1
            self._total_bytes += len(pcm_chunk)

    def end(self):
        """Send the stream-end sentinel and wait for completion."""
        if self._loop is not None and self._audio_queue is not None:
            self._loop.call_soon_threadsafe(self._audio_queue.put_nowait, None)

        if self._asyncio_thread is not None:
            self._asyncio_thread.join(timeout=60)

        log.info("[transcribe][%s] Session END — chunks=%d, bytes=%.1f KB, results=%d",
                 self.channel_name, self._total_chunks, self._total_bytes / 1024,
                 self._transcript_result_count)

    def _run_async_session(self):
        """Entry point for the asyncio daemon thread."""
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._async_transcribe())
        except Exception as exc:
            if not self._stream_ready.is_set():
                self._stream_error = exc
                self._stream_ready.set()
            log.exception("[transcribe][%s] Async session error.", self.channel_name)
        finally:
            self._loop.close()

    async def _async_transcribe(self):
        """Core async coroutine for Transcribe streaming."""
        self._audio_queue = asyncio.Queue()

        client = TranscribeStreamingClient(region=AWS_REGION)
        stream = await client.start_stream_transcription(
            language_code=TRANSCRIBE_LANGUAGE_CODE,
            media_sample_rate_hz=SAMPLE_RATE,
            media_encoding='pcm',
        )

        self._stream_ready.set()

        handler = _TranscribeResultHandler(
            stream.output_stream,
            channel_name=self.channel_name,
            contact_id=self.contact_id,
            agent_username=self.agent_username,
            sender_ref=self,
        )

        await asyncio.gather(
            self._send_audio_loop(stream),
            handler.handle_events(),
        )

    async def _send_audio_loop(self, stream):
        """Drain the queue and forward each PCM chunk to Transcribe."""
        try:
            while True:
                chunk = await self._audio_queue.get()
                if chunk is None:
                    break
                await stream.input_stream.send_audio_event(audio_chunk=chunk)
        finally:
            await stream.input_stream.end_stream()


class TranscribeChannel:
    """Manages the pipeline for one audio channel."""

    def __init__(self, channel_name: str):
        self._channel = channel_name
        self._sender: TranscribeChannelSender | None = None
        self._pcm_buffer = b''
        self._total_bytes = 0

    def open(self, contact_id: str, agent_username: str):
        """Open Transcribe session."""
        self._total_bytes = 0
        self._pcm_buffer = b''
        self._sender = TranscribeChannelSender(
            channel_name=self._channel,
            contact_id=contact_id,
            agent_username=agent_username,
        )
        self._sender.start()
        log.info("[%s] Pipeline started (chunk=%d ms / %d bytes)", self._channel, CHUNK_MS, CHUNK_BYTES)

    def write_pcm(self, le_pcm: bytes):
        """Write PCM data, chunking into CHUNK_BYTES pieces."""
        if not le_pcm:
            return
        
        data = self._pcm_buffer + le_pcm
        offset = 0
        while offset + CHUNK_BYTES <= len(data):
            chunk = data[offset:offset + CHUNK_BYTES]
            self._total_bytes += len(chunk)
            if self._sender:
                self._sender.send_chunk(chunk)
            offset += CHUNK_BYTES
        self._pcm_buffer = data[offset:]

    def close(self) -> int:
        """Close the channel and return total bytes processed."""
        # Send remaining buffer
        if self._pcm_buffer and self._sender:
            self._sender.send_chunk(self._pcm_buffer)
            self._total_bytes += len(self._pcm_buffer)
            self._pcm_buffer = b''
        
        if self._sender:
            try:
                self._sender.end()
            except Exception:
                log.exception("[%s] Error closing sender", self._channel)
            self._sender = None
        
        return self._total_bytes


class KvsTranscribeConsumer:
    """Connects to KVS stream and pipes audio to Transcribe."""

    def __init__(self, stream_arn: str, contact_id: str, agent_username: str):
        self.stream_arn = stream_arn
        self.stream_name = parse_stream_name_from_arn(stream_arn)
        self.contact_id = contact_id
        self.agent_username = agent_username
        
        self.kvs_fragment_processor = KvsFragementProcessor()
        self._fragment_count = 0
        self._channel_from = TranscribeChannel('from_customer')
        self._channel_to = TranscribeChannel('to_customer')
        self._session_open = False
        self._stop_event = threading.Event()
        
        self._session = boto3.Session(region_name=AWS_REGION)
        self._kvs_client = self._session.client("kinesisvideo")

    def stop(self):
        """Signal the consumer to stop."""
        self._stop_event.set()

    def run(self):
        """Main consumer loop - runs synchronously."""
        log.info("Starting KVS consumer for stream: %s (contact: %s)", self.stream_name, self.contact_id)
        
        try:
            endpoint = self._get_data_endpoint(self.stream_name, 'GET_MEDIA')
            media_client = self._session.client('kinesis-video-media', endpoint_url=endpoint)
            
            selector = {'StartSelectorType': 'NOW'}
            response = media_client.get_media(
                StreamName=self.stream_name,
                StartSelector=selector,
            )
            
            consumer = KvsConsumerLibrary(
                self.stream_name, response,
                self.on_fragment_arrived,
                self.on_stream_read_complete,
                self.on_stream_read_exception,
            )
            consumer.start()
            
            # Wait for stop signal or completion
            while not self._stop_event.is_set():
                time.sleep(0.5)
            
            log.info("Stop signal received, closing channels...")
            self._close_channels()
            
        except Exception as e:
            log.exception("KVS consumer error: %s", e)
            self._close_channels()
            raise

    def on_fragment_arrived(self, stream_name, fragment_bytes, fragment_dom, fragment_receive_duration):
        """Handle incoming KVS fragment."""
        if self._stop_event.is_set():
            return
        
        try:
            tags = self.kvs_fragment_processor.get_fragment_tags(fragment_dom)
            
            if not self._session_open:
                self._session_open = True
                self._channel_from.open(self.contact_id, self.agent_username)
                self._channel_to.open(self.contact_id, self.agent_username)
                log.info("Session started: contact_id=%s, agent=%s", self.contact_id, self.agent_username)

            self._fragment_count += 1

            # Extract raw PCM per track
            track_from = self.kvs_fragment_processor.get_track_number_by_name(fragment_dom, 'AUDIO_FROM_CUSTOMER')
            track_to = self.kvs_fragment_processor.get_track_number_by_name(fragment_dom, 'AUDIO_TO_CUSTOMER')

            if track_from:
                raw = bytes(self.kvs_fragment_processor.get_track_bytearray(fragment_dom, track_from))
                self._channel_from.write_pcm(raw)

            if track_to:
                raw = bytes(self.kvs_fragment_processor.get_track_bytearray(fragment_dom, track_to))
                self._channel_to.write_pcm(raw)

            log.debug("Fragment #%d received", self._fragment_count)

        except Exception:
            log.exception("on_fragment_arrived error")

    def on_stream_read_complete(self, stream_name):
        """Handle stream completion."""
        log.info("Stream read complete: %s", stream_name)
        self._stop_event.set()

    def on_stream_read_exception(self, stream_name, error):
        """Handle stream exception."""
        log.exception("Stream exception: %s, error: %s", stream_name, error)
        self._stop_event.set()

    def _close_channels(self):
        """Close both audio channels."""
        total_from = self._channel_from.close()
        total_to = self._channel_to.close()
        log.info("Session ended: fragments=%d, from=%.1f KB, to=%.1f KB",
                 self._fragment_count, total_from / 1024, total_to / 1024)

    def _get_data_endpoint(self, stream_name: str, api_name: str) -> str:
        """Get KVS data endpoint."""
        response = self._kvs_client.get_data_endpoint(StreamName=stream_name, APIName=api_name)
        return response['DataEndpoint']
