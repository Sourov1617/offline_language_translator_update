#!/usr/bin/env python3
"""
Debug script to test live VAD behavior and callback triggering
"""

import time
from src.realtime_audio import RealTimeAudioProcessor

class DebugCallbacks:
    def __init__(self):
        self.voice_starts = 0
        self.voice_ends = 0
        self.last_voice_start = None
        
    def on_voice_start(self):
        self.voice_starts += 1
        self.last_voice_start = time.time()
        print(f"🟢 VOICE START #{self.voice_starts} at {time.strftime('%H:%M:%S')}")
        
    def on_voice_end(self, audio_data):
        self.voice_ends += 1
        duration = time.time() - self.last_voice_start if self.last_voice_start else 0
        print(f"🔴 VOICE END #{self.voice_ends} - Duration: {duration:.2f}s, Audio: {len(audio_data)} samples")
        
    def on_silence(self):
        print("🔇 Silence detected")

def main():
    print("🎤 Live VAD Debug Test")
    print("=" * 50)
    print("Speak and pause to test voice activity detection")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    # Create processor with more aggressive debugging
    processor = RealTimeAudioProcessor(sample_rate=16000, chunk_size=1024)
    
    # Set up callbacks
    callbacks = DebugCallbacks()
    processor.on_voice_start = callbacks.on_voice_start
    processor.on_voice_end = callbacks.on_voice_end
    processor.on_silence = callbacks.on_silence
    
    # Start recording
    if not processor.start_recording():
        print("❌ Failed to start recording")
        return
        
    print("✅ Recording started. Speak now...")
    
    try:
        # Monitor for 60 seconds
        start_time = time.time()
        while time.time() - start_time < 60:
            level = processor.get_current_audio_level()
            print(f"\\rAudio level: {level:.6f} | Voice starts: {callbacks.voice_starts} | Voice ends: {callbacks.voice_ends}", end="", flush=True)
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\\n\\n⏹️ Stopping...")
        
    finally:
        processor.stop_recording()
        print("\\n📊 Final stats:")
        print(f"   Voice starts: {callbacks.voice_starts}")
        print(f"   Voice ends: {callbacks.voice_ends}")
        print(f"   Difference: {callbacks.voice_starts - callbacks.voice_ends}")

if __name__ == "__main__":
    main()