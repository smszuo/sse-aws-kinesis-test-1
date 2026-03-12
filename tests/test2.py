#!/usr/bin/env python3
# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0.

"""
KVS raw PCM stream consumer for Amazon Connect — WebSocket push mode.

Extracts per-channel PCM audio from Connect KVS fragments and pushes it to a
downstream STT platform via WebSocket using a 3-step protocol:

  Step 1  →  Send session-init JSON (contactId, participantRole, format info)
  Step 2  →  Stream raw binary PCM frames (s16le, 8000 Hz, mono)
  Step 3  →  Send stop-signal JSON {"type": "stop"}

Each audio channel (FROM_CUSTOMER / TO_CUSTOMER) opens its own WebSocket
connection so the downstream server can handle them independently.

All logging goes to stderr.  Optional local WAV files are written for
debugging / offline replay.

Optional local WAV files:
  <OUTPUT_DIR>/<contact_id>_from_customer.wav
  <OUTPUT_DIR>/<contact_id>_to_customer.wav
"""

import json
import os
import queue
import struct
import sys
import threading
import time
import wave

# ---------------------------------------------------------------------------
sys.stderr.write("[startup] KVS PCM WebSocket consumer (example2) starting.\n")
sys.stderr.flush()
# ---------------------------------------------------------------------------

import boto3
import logging
import websocket   # pip install websocket-client

from src.amazon_kinesis_video_consumer_library.kinesis_video_streams_parser import KvsConsumerLibrary
from src.amazon_kinesis_video_consumer_library.kinesis_video_fragment_processor import KvsFragementProcessor

# ---------------------------------------------------------------------------
# Logging — stderr only
# ---------------------------------------------------------------------------
log = logging.getLogger(__name__)
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(line_buffering=True)
logging.basicConfig(
    format="[%(asctime)s] [%(levelname)s] %(name)s - %(message)s",
    stream=sys.stderr,
    level=logging.INFO,
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.getLogger("botocore").setLevel(logging.WARNING)
logging.getLogger("boto3").setLevel(logging.WARNING)

# ---------------------------------------------------------------------------
# ── Configuration ────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

REGION = 'us-east-1'
# Stream name must match [a-zA-Z0-9_.-]+ only.
# Extract from ARN: arn:aws:kinesisvideo:<region>:<account>:stream/<name>/<ts>
#                   → stream name is the part between the last two "/"
KVS_STREAM01_NAME = 'vm-streams-connect-smsa-contact-c0e288b8-b118-4241-a952-871a06665210'

# StartFragmentNumber from the Contact event / CloudWatch Logs.
# Leave empty ('') to use StartSelectorType=NOW (live call mode).
START_FRAGMENT_NUMBER = '91343852333181452199722691243982513383603874271'

# Directory for optional local WAV files (created automatically).
OUTPUT_DIR = r'D:\Code\OpenSource\amazon-kinesis-video-streams-consumer-py\Ivr-Voice-Record'

# Whether to save a local WAV file per channel (useful for debugging / replay).
# Set to True only when you need offline replay; False for pure streaming mode.
SAVE_WAV_FILES = False

# ---------------------------------------------------------------------------
# ── WebSocket configuration ──────────────────────────────────────────────────
# ---------------------------------------------------------------------------

# Downstream STT WebSocket endpoint.
# Local network (no TLS):  ws://192.168.x.x:port/path
# ngrok / public HTTPS  :  wss://xxxx.ngrok-free.dev/path   ← must use wss://
WS_URL = 'wss://zincy-vonda-unfrizzly.ngrok-free.dev/push-audio-stream'

# Language code sent in the Step-1 session-init message.
LANGUAGE_CODE = 'en-US'

# WebSocket connect / send timeout in seconds (per attempt).
WS_TIMEOUT_SEC = 10

# How many times to retry the WebSocket connect before giving up.
# Audio is buffered in-memory during retries; WAV file is unaffected.
WS_CONNECT_RETRIES = 3

# Seconds to wait between connect attempts.
WS_RETRY_DELAY_SEC = 2.0

# ---------------------------------------------------------------------------
# ── Audio constants ──────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

SAMPLE_RATE    = 8000   # Hz
CHANNELS       = 1      # mono per track
SAMPLE_WIDTH   = 2      # bytes per sample (16-bit)
BITS_PER_SAMPLE = SAMPLE_WIDTH * 8   # 16

# Chunk size pushed per WebSocket binary message: 200 ms of audio.
# 200 ms × 8000 Hz × 2 bytes = 3 200 bytes per frame.
CHUNK_MS    = 200
CHUNK_BYTES = SAMPLE_RATE * SAMPLE_WIDTH * CHUNK_MS // 1000   # 3200

# Connect uses L16 (big-endian). Downstream STT platforms need little-endian.
SWAP_BYTES_BE_TO_LE = True

# ---------------------------------------------------------------------------
# ── Participant role mapping ─────────────────────────────────────────────────
# ---------------------------------------------------------------------------

# Maps KVS track name → participantRole sent in the Step-1 init message.
PARTICIPANT_ROLE = {
    'from_customer': 'CUSTOMER',
    'to_customer':   'AGENT',
}

# ---------------------------------------------------------------------------
# ── Helpers ──────────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

def _pcm_be_to_le(raw: bytes) -> bytes:
    """Swap every 16-bit sample from network byte order (BE) to little-endian."""
    n = len(raw) // 2
    samples = struct.unpack(f'>{n}h', raw[:n * 2])
    return struct.pack(f'<{n}h', *samples)


def _chunk_pcm(pcm: bytes, chunk_size: int):
    """Yield successive non-overlapping chunks of *chunk_size* bytes."""
    for offset in range(0, len(pcm), chunk_size):
        yield pcm[offset:offset + chunk_size]


def _ts_ms() -> int:
    return int(time.time() * 1000)


def _emit_event(obj: dict):
    """Write a session lifecycle event as a JSON line to stderr."""
    sys.stderr.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stderr.flush()


def _is_placeholder(s: str) -> bool:
    if not s or not s.strip():
        return True
    s = s.strip()
    return s.startswith('[') or 'ENTER_' in s.upper()


# ---------------------------------------------------------------------------
# ── Per-channel audio pipeline ───────────────────────────────────────────────
# ---------------------------------------------------------------------------

class AudioChannel:
    """
    Manages the full pipeline for one audio channel (FROM or TO customer):

      1. KVS callback thread calls write_pcm() — enqueues raw LE-PCM bytes.
      2. Background worker thread drains the queue, slices into CHUNK_BYTES
         pieces, and pushes each piece to the downstream WebSocket server.
      3. Optionally writes a local WAV file in parallel.

    WebSocket protocol (per connection):
      Step 1  →  JSON text  — session-init (contactId, participantRole, …)
      Step 2  →  binary     — raw PCM chunks (s16le, 8000 Hz, mono)
      Step 3  →  JSON text  — {"type": "stop"}
    """

    def __init__(self, channel_name: str, output_dir: str, save_wav: bool):
        self._channel          = channel_name
        self._participant_role = PARTICIPANT_ROLE.get(channel_name, channel_name.upper())
        self._output_dir       = output_dir
        self._save_wav         = save_wav

        self._contact_id       = ''
        self._ws: websocket.WebSocket | None = None
        self._pcm_queue: queue.Queue = queue.Queue()
        self._worker_thread: threading.Thread | None = None
        self._wav_fh   = None
        self._wav_path = ''
        self._total_bytes  = 0
        self._total_chunks = 0
        self._remainder    = b''   # leftover bytes shorter than one chunk

    # ── session lifecycle ────────────────────────────────────────────────────

    def open(self, contact_id: str):
        """
        Open optional WAV file and start the background worker thread.

        WebSocket connection is established *inside* the worker thread so the
        KVS callback thread is never blocked by network I/O or timeouts.
        PCM data queued before the connection is ready is held in memory and
        flushed once the socket is open.
        """
        self._contact_id   = contact_id
        self._total_bytes  = 0
        self._total_chunks = 0
        self._remainder    = b''
        session_id = contact_id.replace('/', '_').replace(':', '_')

        # ── Optional WAV file (local I/O — fast, safe to do here) ────────────
        if self._save_wav:
            os.makedirs(self._output_dir, exist_ok=True)
            self._wav_path = os.path.join(
                self._output_dir, f"{session_id}_{self._channel}.wav")
            self._wav_fh = wave.open(self._wav_path, 'wb')
            self._wav_fh.setnchannels(CHANNELS)
            self._wav_fh.setsampwidth(SAMPLE_WIDTH)
            self._wav_fh.setframerate(SAMPLE_RATE)
            log.info("[%s] WAV file opened: %s", self._channel, self._wav_path)

        # ── Background worker thread (WS connect happens inside) ─────────────
        self._worker_thread = threading.Thread(
            target=self._worker_loop,
            name=f"audio-worker-{self._channel}",
            daemon=True,
        )
        self._worker_thread.start()
        log.info("[%s] Pipeline started (role=%s, chunk=%d ms / %d bytes).",
                 self._channel, self._participant_role, CHUNK_MS, CHUNK_BYTES)

    def write_pcm(self, le_pcm: bytes):
        """Called from the KVS callback thread — enqueues LE-PCM bytes."""
        if le_pcm:
            self._pcm_queue.put(le_pcm)

    def close(self) -> int:
        """Send end-of-stream sentinel and wait for the worker to finish."""
        self._pcm_queue.put(None)
        if self._worker_thread:
            self._worker_thread.join(timeout=60)
            self._worker_thread = None
        return self._total_bytes

    # ── background worker ────────────────────────────────────────────────────

    def _worker_loop(self):
        """
        Worker thread entry point.

        1. Connect WebSocket with retries (non-blocking from the caller's view).
        2. Send Step-1 session-init JSON.
        3. Drain the PCM queue, pushing binary frames as they arrive.
        4. On sentinel: flush remainder → Step-3 stop signal → close.
        """
        # Step 1 + Step-1 init — network, done here not in open()
        self._ws = self._connect_ws_with_retry()
        if self._ws:
            self._send_init()

        try:
            while True:
                item = self._pcm_queue.get()
                if item is None:         # sentinel — flush then exit
                    self._flush_remainder()
                    break
                self._process_pcm(item)
        except Exception:
            log.exception("[%s] Worker thread error.", self._channel)
        finally:
            self._finalize()

    def _connect_ws_with_retry(self) -> 'websocket.WebSocket | None':
        """
        Try to connect to WS_URL up to WS_CONNECT_RETRIES times.
        Returns a connected WebSocket, or None if all attempts fail.
        Audio already queued is not lost — it waits in _pcm_queue.
        """
        for attempt in range(1, WS_CONNECT_RETRIES + 1):
            try:
                log.info("[%s] Connecting to WebSocket (attempt %d/%d): %s",
                         self._channel, attempt, WS_CONNECT_RETRIES, WS_URL)
                ws = websocket.WebSocket()
                ws.settimeout(WS_TIMEOUT_SEC)
                ws.connect(WS_URL)
                log.info("[%s] WebSocket connected.", self._channel)
                return ws
            except Exception as exc:
                log.warning("[%s] WS connect failed (attempt %d/%d): %s",
                            self._channel, attempt, WS_CONNECT_RETRIES, exc)
                if attempt < WS_CONNECT_RETRIES:
                    time.sleep(WS_RETRY_DELAY_SEC)

        log.error(
            "[%s] All %d WebSocket connect attempts failed. "
            "PCM will be saved to WAV only (if enabled).",
            self._channel, WS_CONNECT_RETRIES,
        )
        return None

    def _send_init(self):
        """Send Step-1 session-init JSON over the open WebSocket."""
        init_msg = {
            'contactId':       self._contact_id,
            'participantRole': self._participant_role,
            'language':        LANGUAGE_CODE,
            'sampleRate':      SAMPLE_RATE,
            'bitsPerSample':   BITS_PER_SAMPLE,
            'channels':        CHANNELS,
        }
        try:
            self._ws.send(json.dumps(init_msg))
            log.info("[%s] Step-1 sent: %s", self._channel, init_msg)
        except Exception:
            log.exception("[%s] Failed to send Step-1 init.", self._channel)
            self._ws = None

    def _process_pcm(self, pcm: bytes):
        """Accumulate PCM and push full CHUNK_BYTES chunks via WebSocket."""
        data = self._remainder + pcm
        offset = 0
        while offset + CHUNK_BYTES <= len(data):
            chunk = data[offset:offset + CHUNK_BYTES]
            self._push_chunk(chunk)
            offset += CHUNK_BYTES
        self._remainder = data[offset:]   # save incomplete tail

    def _flush_remainder(self):
        """Push whatever is left (may be < CHUNK_BYTES)."""
        if self._remainder:
            self._push_chunk(self._remainder)
            self._remainder = b''

    def _push_chunk(self, chunk: bytes):
        """
        Step 2: push one binary PCM chunk over WebSocket.
        Also write to WAV file if enabled.
        """
        self._total_bytes  += len(chunk)
        self._total_chunks += 1

        # WebSocket binary send
        if self._ws:
            try:
                self._ws.send_binary(chunk)
                # Log every 25 chunks (~5 s) so progress is visible without flooding
                if self._total_chunks % 25 == 0:
                    log.info(
                        "[%s] Step-2 streaming ✓ — chunk #%d sent, "
                        "total %.1f KB via WSS",
                        self._channel, self._total_chunks,
                        self._total_bytes / 1024,
                    )
            except Exception:
                log.exception("[%s] WebSocket send error on chunk #%d.",
                              self._channel, self._total_chunks)
                self._ws = None   # mark dead; stop sending further chunks
        else:
            # WS not available — log once when the first chunk is dropped
            if self._total_chunks == 1:
                log.warning(
                    "[%s] No WebSocket connection — audio chunk dropped "
                    "(WS connect failed or not yet ready).",
                    self._channel,
                )

        if self._wav_fh:
            self._wav_fh.writeframes(chunk)

    def _finalize(self):
        """Step 3: send stop signal, close WebSocket, close WAV file."""
        # Step 3: stop signal
        if self._ws:
            try:
                stop_msg = json.dumps({'type': 'stop'})
                self._ws.send(stop_msg)
                log.info("[%s] Step-3 sent: %s", self._channel, stop_msg)
            except Exception:
                log.exception("[%s] Failed to send stop signal.", self._channel)
            finally:
                try:
                    self._ws.close()
                except Exception:
                    pass
                self._ws = None

        if self._wav_fh:
            self._wav_fh.close()
            self._wav_fh = None
            log.info("[%s] WAV file closed: %s (%.1f KB).",
                     self._channel, self._wav_path, self._total_bytes / 1024)

        log.info(
            "[%s] Pipeline done — chunks=%d, total=%.1f KB sent via WSS.",
            self._channel, self._total_chunks, self._total_bytes / 1024,
        )


# ---------------------------------------------------------------------------
# ── KVS consumer ─────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

class KvsAudioConsumer:
    """
    Connects to a KVS stream produced by Amazon Connect, extracts per-channel
    PCM audio from each MKV fragment, and pushes it to the downstream
    WebSocket STT server.
    """

    def __init__(self):
        self.kvs_fragment_processor  = KvsFragementProcessor()
        self.last_good_fragment_tags = None
        self._fragment_count = 0
        self._contact_id     = ''
        self._channel_from   = AudioChannel('from_customer', OUTPUT_DIR, SAVE_WAV_FILES)
        self._channel_to     = AudioChannel('to_customer',   OUTPUT_DIR, SAVE_WAV_FILES)
        self._session_open   = False

        log.info("Initializing KVS client (region=%s).", REGION)
        self._session    = boto3.Session(region_name=REGION)
        self._kvs_client = self._session.client("kinesisvideo")

    # ── main loop ────────────────────────────────────────────────────────────

    def service_loop(self):
        log.info("Getting GetMedia endpoint for stream: %s", KVS_STREAM01_NAME)
        try:
            endpoint = self._get_data_endpoint(KVS_STREAM01_NAME, 'GET_MEDIA')
            log.info("GetMedia endpoint: %s", endpoint)
        except Exception as e:
            log.exception("Failed to get GetMedia endpoint: %s", e)
            raise

        media_client = self._session.client(
            'kinesis-video-media', endpoint_url=endpoint)

        if START_FRAGMENT_NUMBER:
            selector = {
                'StartSelectorType': 'FRAGMENT_NUMBER',
                'AfterFragmentNumber': START_FRAGMENT_NUMBER,
            }
            log.info("StartSelector: FRAGMENT_NUMBER, AfterFragmentNumber=%s",
                     START_FRAGMENT_NUMBER)
        else:
            selector = {'StartSelectorType': 'NOW'}
            log.info("StartSelector: NOW (live stream mode).")

        try:
            response = media_client.get_media(
                StreamName=KVS_STREAM01_NAME,
                StartSelector=selector,
            )
            log.info("GetMedia OK.")
        except Exception as e:
            log.exception("GetMedia failed: %s", e)
            raise

        consumer = KvsConsumerLibrary(
            KVS_STREAM01_NAME, response,
            self.on_fragment_arrived,
            self.on_stream_read_complete,
            self.on_stream_read_exception,
        )
        log.info("Consumer thread starting.")
        consumer.start()

        log.info("Main loop running. Ctrl-C to stop.")
        while True:
            time.sleep(5)

    # ── KVS callbacks ────────────────────────────────────────────────────────

    def on_fragment_arrived(self, stream_name, fragment_bytes, fragment_dom,
                            fragment_receive_duration):
        try:
            tags = self.kvs_fragment_processor.get_fragment_tags(fragment_dom)
            self.last_good_fragment_tags = tags

            contact_id      = tags.get('ContactId', stream_name)
            fragment_number = tags.get('AWS_KINESISVIDEO_FRAGMENT_NUMBER', 'unknown')
            mime_type       = tags.get('MimeType', '')

            # ── First fragment: open WebSocket sessions for both channels ─────
            if not self._session_open:
                self._contact_id   = contact_id
                self._session_open = True
                self._channel_from.open(contact_id)
                self._channel_to.open(contact_id)
                _emit_event({
                    'event':        'SESSION_START',
                    'contact_id':   contact_id,
                    'stream_name':  stream_name,
                    'ws_url':       WS_URL,
                    'sample_rate':  SAMPLE_RATE,
                    'encoding':     'pcm_s16le',
                    'chunk_ms':     CHUNK_MS,
                    'mime_type':    mime_type,
                    'timestamp_ms': _ts_ms(),
                })
                log.info("Session started: contact_id=%s, MimeType=%s",
                         contact_id, mime_type)

            self._fragment_count += 1

            # ── Extract raw PCM per track ─────────────────────────────────────
            track_from = self.kvs_fragment_processor.get_track_number_by_name(
                fragment_dom, 'AUDIO_FROM_CUSTOMER')
            track_to   = self.kvs_fragment_processor.get_track_number_by_name(
                fragment_dom, 'AUDIO_TO_CUSTOMER')

            bytes_from_len = bytes_to_len = 0

            if track_from:
                raw = bytes(self.kvs_fragment_processor.get_track_bytearray(
                    fragment_dom, track_from))
                le_pcm = _pcm_be_to_le(raw) if SWAP_BYTES_BE_TO_LE else raw
                self._channel_from.write_pcm(le_pcm)
                bytes_from_len = len(le_pcm)

            if track_to:
                raw = bytes(self.kvs_fragment_processor.get_track_bytearray(
                    fragment_dom, track_to))
                le_pcm = _pcm_be_to_le(raw) if SWAP_BYTES_BE_TO_LE else raw
                self._channel_to.write_pcm(le_pcm)
                bytes_to_len = len(le_pcm)

            log.info(
                "Fragment #%d: contact=%s, frag=%s, from=%d B, to=%d B, dur=%.3fs",
                self._fragment_count, contact_id, fragment_number,
                bytes_from_len, bytes_to_len, fragment_receive_duration,
            )

        except Exception:
            log.exception("on_fragment_arrived error.")

    def on_stream_read_complete(self, stream_name):
        total_from = self._channel_from.close()
        total_to   = self._channel_to.close()
        _emit_event({
            'event':            'SESSION_END',
            'contact_id':       self._contact_id,
            'stream_name':      stream_name,
            'total_fragments':  self._fragment_count,
            'total_bytes_from': total_from,
            'total_bytes_to':   total_to,
            'timestamp_ms':     _ts_ms(),
        })
        if self._fragment_count == 0:
            log.warning(
                "Stream ended with no fragments received (stream=%s). "
                "If using NOW mode, start before/during the call, "
                "or set START_FRAGMENT_NUMBER to read historical data.",
                stream_name,
            )
        else:
            log.info(
                "Stream complete: fragments=%d, from=%.1f KB, to=%.1f KB",
                self._fragment_count, total_from / 1024, total_to / 1024,
            )

    def on_stream_read_exception(self, stream_name, error):
        log.exception(
            "Stream exception: stream=%s, error=%s. Last fragment tags: %s",
            stream_name, error, self.last_good_fragment_tags,
        )
        self._channel_from.close()
        self._channel_to.close()

    # ── helpers ──────────────────────────────────────────────────────────────

    def _get_data_endpoint(self, stream_name: str, api_name: str) -> str:
        response = self._kvs_client.get_data_endpoint(
            StreamName=stream_name, APIName=api_name)
        return response['DataEndpoint']


# ---------------------------------------------------------------------------
# ── Entry point ───────────────────────────────────────────────────────────────
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    log.info("KVS PCM WebSocket consumer started.")
    log.info("Stream   : %s | Region: %s", KVS_STREAM01_NAME, REGION)
    log.info("Audio    : %d Hz, s16le, mono | Chunk: %d ms (%d bytes)",
             SAMPLE_RATE, CHUNK_MS, CHUNK_BYTES)
    log.info("WebSocket: %s | Language: %s", WS_URL, LANGUAGE_CODE)
    log.info("WAV save : %s | Dir: %s", SAVE_WAV_FILES, OUTPUT_DIR)

    # ── Validate WS_URL scheme ────────────────────────────────────────────────
    if not WS_URL.startswith(('ws://', 'wss://')):
        log.error("WS_URL must start with ws:// or wss://. Got: %s", WS_URL)
        sys.exit(1)
    if '//' in WS_URL[6:]:   # double-slash after scheme
        log.warning(
            "WS_URL contains a double slash in the path: %s  "
            "— this is likely a misconfiguration.", WS_URL)
    if WS_URL.startswith('ws://') and not any(
            WS_URL[5:].startswith(h) for h in ('localhost', '127.', '192.168.', '10.', '172.')):
        log.warning(
            "WS_URL uses ws:// (plain text) for a non-local host. "
            "Public/ngrok endpoints require wss:// (TLS). Current URL: %s", WS_URL)

    if _is_placeholder(REGION) or _is_placeholder(KVS_STREAM01_NAME):
        log.error(
            "REGION or KVS_STREAM01_NAME is still a placeholder. "
            "Edit the config section at the top of this file and try again."
        )
        sys.exit(1)

    try:
        consumer = KvsAudioConsumer()
        consumer.service_loop()
    except KeyboardInterrupt:
        log.info("Interrupted by user.")
    except Exception as e:
        log.exception("Fatal error: %s", e)
        sys.exit(1)
