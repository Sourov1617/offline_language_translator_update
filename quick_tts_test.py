#!/usr/bin/env python3
"""
Quick TTS Test - Focused on core functionality
"""
import sys
import os
import time

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_tts_quick():
    """Quick test of TTS functionality"""
    print("Quick TTS Test")
    print("==============")
    
    try:
        from src.tts import FastTTS
        
        tts = FastTTS()
        
        # Check what engines are available
        status = tts.get_engine_status()
        print("Available engines:")
        for engine, info in status.items():
            if isinstance(info, dict) and info.get('available'):
                print(f"  ✓ {engine}")
            elif not isinstance(info, dict):
                print(f"  {engine}: {info}")
        
        # Simple test
        test_text = "Hello, this is a test."
        print(f"\nTesting: '{test_text}'")
        
        start_time = time.time()
        audio_data, sample_rate = tts.synthesize(test_text, "en")
        duration = time.time() - start_time
        
        if audio_data is not None:
            print(f"✓ TTS Success in {duration:.2f}s")
            print(f"  Audio shape: {audio_data.shape}")
            print(f"  Sample rate: {sample_rate}")
            
            # Try to save
            if tts.save_audio(audio_data, "test_output.wav", sample_rate):
                print("✓ Audio saved to test_output.wav")
            else:
                print("⚠ Could not save audio")
        else:
            print("✗ TTS Failed")
            
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()

def test_pipeline_quick():
    """Quick test of pipeline integration"""
    print("\nPipeline Integration Test")
    print("========================")
    
    try:
        from src.pipeline import FastTranslationPipeline
        
        pipeline = FastTranslationPipeline()
        
        # Test TTS component directly
        test_text = "Pipeline test successful."
        print(f"Testing pipeline TTS: '{test_text}'")
        
        start_time = time.time()
        audio_data, sample_rate = pipeline.tts.synthesize(test_text, "en")
        duration = time.time() - start_time
        
        if audio_data is not None:
            print(f"✓ Pipeline TTS Success in {duration:.2f}s")
        else:
            print("✗ Pipeline TTS Failed")
            
        # Check stats
        stats = pipeline.get_statistics()
        print(f"Pipeline stats: {stats}")
        
    except Exception as e:
        print(f"Pipeline test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_tts_quick()
    test_pipeline_quick()
    print("\nTest completed!")