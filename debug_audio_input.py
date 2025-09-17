#!/usr/bin/env python3
"""
Audio input test to diagnose transcription issues
"""

import time
import numpy as np
import soundfile as sf
from src.realtime_audio import RealTimeAudioProcessor

class AudioDebugger:
    def __init__(self):
        self.segment_count = 0
        
    def on_voice_start(self):
        self.segment_count += 1
        print(f"🎤 Voice segment #{self.segment_count} started...")
        
    def on_voice_end(self, audio_data):
        print(f"💾 Saving segment #{self.segment_count}: {len(audio_data)} samples ({len(audio_data)/16000:.2f}s)")
        
        # Save audio to file for inspection
        filename = f"debug_segment_{self.segment_count}.wav"
        sf.write(filename, audio_data, 16000)
        
        # Check audio characteristics
        max_val = np.max(np.abs(audio_data))
        rms_val = np.sqrt(np.mean(audio_data ** 2))
        
        print(f"   📊 Max amplitude: {max_val:.6f}")
        print(f"   📊 RMS energy: {rms_val:.6f}")
        
        if max_val < 0.01:
            print(f"   ⚠️  WARNING: Very low amplitude! Might be background noise.")
        if rms_val < 0.001:
            print(f"   ⚠️  WARNING: Very low energy! Check microphone levels.")
        
        print(f"   ✅ Saved as: {filename}")
        print()

def main():
    print("🎙️  Audio Input Debugger")
    print("=" * 50)
    print("This will capture and save audio segments for analysis.")
    print("Speak clearly and check the saved .wav files.")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    
    processor = RealTimeAudioProcessor(sample_rate=16000, chunk_size=1024)
    debugger = AudioDebugger()
    
    # Set up callbacks
    processor.on_voice_start = debugger.on_voice_start
    processor.on_voice_end = debugger.on_voice_end
    
    # Start recording
    if not processor.start_recording():
        print("❌ Failed to start recording")
        return
        
    print("✅ Recording started. Speak now...")
    
    try:
        while True:
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\\n\\n⏹️ Stopping...")
        
    finally:
        processor.stop_recording()
        print(f"\\n📊 Captured {debugger.segment_count} voice segments")
        print("\\n🔍 Next steps:")
        print("1. Play the debug_segment_*.wav files to check audio quality")
        print("2. If audio is too quiet, increase microphone volume")
        print("3. If audio is clear but transcription fails, check Whisper model")

if __name__ == "__main__":
    main()