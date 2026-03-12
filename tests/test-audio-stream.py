"""Test audio stream using WAV files from a directory."""
import asyncio
import json
import wave
from pathlib import Path

import websockets


WAV_DIR = Path("/home/zuoli/Documents/WXWork/1688856987282382/Cache/File/2026-03/Ivr-Voice-Record")


async def send_wav_file(ws, wav_path: Path, participant_role: str) -> None:
    """Send a WAV file through the WebSocket connection."""
    print(f"  📤 Sending: {wav_path.name} ({participant_role})")
    
    with wave.open(str(wav_path), "rb") as wf:
        # Print WAV info
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        frame_rate = wf.getframerate()
        n_frames = wf.getnframes()
        duration = n_frames / frame_rate
        print(f"     Format: {channels}ch, {sample_width * 8}bit, {frame_rate}Hz, {duration:.2f}s")
        
        chunk_size = 3200  # 100ms of 16kHz 16-bit mono
        while True:
            data = wf.readframes(chunk_size // 2)
            if not data:
                break
            await ws.send(data)
            await asyncio.sleep(0.1)  # simulate real-time streaming


async def test_audio_stream():
    """Stream all WAV files from the directory, ordered by filename prefix."""
    uri = "wss://zincy-vonda-unfrizzly.ngrok-free.dev/push-audio-stream"
    
    # Get all WAV files and sort by filename (which starts with numeric prefix)
    wav_files = sorted(WAV_DIR.glob("*.wav"), key=lambda p: p.name)
    
    if not wav_files:
        print(f"❌ No WAV files found in {WAV_DIR}")
        return
    
    print(f"📁 Found {len(wav_files)} WAV files in {WAV_DIR}")
    print(f"🔗 Connecting to {uri}...\n")
    
    async with websockets.connect(uri) as ws:
        # Read first WAV file to get audio format
        first_wav = wav_files[0]
        with wave.open(str(first_wav), "rb") as wf:
            sample_rate = wf.getframerate()
            bits_per_sample = wf.getsampwidth() * 8
            channels = wf.getnchannels()
        
        # Send init message with audio format
        await ws.send(json.dumps({
            "contactId": "wav-test-123",
            "participantRole": "CUSTOMER",
            "language": "en-US",
            "sampleRate": sample_rate,
            "bitsPerSample": bits_per_sample,
            "channels": channels,
        }))
        print(f"✅ Connected to WebSocket server (audio: {sample_rate}Hz, {bits_per_sample}bit, {channels}ch)\n")
        
        # Process files in order
        for wav_path in wav_files:
            # Determine participant role from filename
            if "AUDIO_FROM_CUSTOMER" in wav_path.name:
                participant_role = "CUSTOMER"
            elif "AUDIO_TO_CUSTOMER" in wav_path.name:
                participant_role = "AGENT"
            else:
                participant_role = "UNKNOWN"
            
            await send_wav_file(ws, wav_path, participant_role)
            
            # Small delay between files
            await asyncio.sleep(0.5)
        
        print("\n✅ All files sent!")
        
        # Send stop signal
        await ws.send(json.dumps({"type": "stop"}))
        print("✅ Stop signal sent")


if __name__ == "__main__":
    asyncio.run(test_audio_stream())