#!/usr/bin/env python3
"""
Quick VAD responsiveness test
"""
import sys
import numpy as np

sys.path.append('.')
from src.realtime_audio import VoiceActivityDetector

def test_vad_responsiveness():
    """Test VAD with different audio signals"""
    print("🎤 Testing Improved VAD Responsiveness")
    print("=" * 50)
    
    vad = VoiceActivityDetector()
    
    # Test scenarios
    scenarios = [
        ("Complete silence", np.zeros(1024)),
        ("Very quiet noise", np.random.normal(0, 0.001, 1024)),
        ("Background noise", np.random.normal(0, 0.01, 1024)),
        ("Louder background", np.random.normal(0, 0.05, 1024)),
        ("Simulated whisper", 0.1 * np.sin(2 * np.pi * 200 * np.arange(1024) / 16000) + np.random.normal(0, 0.005, 1024)),
        ("Normal speech simulation", 0.3 * np.sin(2 * np.pi * 150 * np.arange(1024) / 16000) + 0.2 * np.sin(2 * np.pi * 300 * np.arange(1024) / 16000)),
        ("Loud speech simulation", 0.6 * np.sin(2 * np.pi * 120 * np.arange(1024) / 16000) + 0.4 * np.sin(2 * np.pi * 240 * np.arange(1024) / 16000)),
    ]
    
    print("\\nTest Results:")
    for name, audio_chunk in scenarios:
        result = vad.detect_voice(audio_chunk)
        
        status = "🟢 VOICE" if result["has_voice"] else "🔴 NO VOICE"
        energy = result["energy"]
        confidence = result["confidence"]
        
        print(f"{status} {name:25} | Energy: {energy:.6f} | Confidence: {confidence:.2f}")
    
    print("\\n✅ VAD sensitivity test completed!")
    print("\\n🎯 Expected behavior:")
    print("   • Silence/quiet noise: NO VOICE")
    print("   • Speech simulations: VOICE")
    print("   • Higher energy = higher chance of detection")

if __name__ == "__main__":
    test_vad_responsiveness()