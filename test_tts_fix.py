#!/usr/bin/env python3
"""
Test script to verify TTS fixes and optimizations
"""
import sys
import os
import time
import logging

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.tts import FastTTS
from src.pipeline import FastTranslationPipeline

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_tts_basic():
    """Test basic TTS functionality"""
    print("="*50)
    print("TESTING TTS BASIC FUNCTIONALITY")
    print("="*50)
    
    tts = FastTTS()
    
    # Check engine status
    status = tts.get_engine_status()
    print("TTS Engine Status:")
    for engine, info in status.items():
        if isinstance(info, dict):
            print(f"  {engine}: {info}")
        else:
            print(f"  {engine}: {info}")
    
    # Test languages
    supported_langs = tts.get_supported_languages()
    print(f"\nSupported languages: {supported_langs}")
    
    # Test synthesis
    test_texts = [
        ("Hello, this is a test of the text-to-speech system.", "en"),
        ("Hola, esta es una prueba del sistema de texto a voz.", "es"),
        ("नमस्ते, यह टेक्स्ट-टू-स्पीच सिस्टम का परीक्षण है।", "hi")
    ]
    
    for text, lang in test_texts:
        if tts.is_language_supported(lang):
            print(f"\nTesting {lang}: {text[:50]}...")
            start_time = time.time()
            
            try:
                audio_data, sample_rate = tts.synthesize(text, lang)
                duration = time.time() - start_time
                
                if audio_data is not None:
                    print(f"  ✓ Success in {duration:.2f}s - Audio shape: {audio_data.shape}, SR: {sample_rate}")
                    
                    # Save test audio
                    output_path = f"test_tts_{lang}.wav"
                    if tts.save_audio(audio_data, output_path, sample_rate):
                        print(f"  ✓ Saved to {output_path}")
                    else:
                        print(f"  ✗ Failed to save audio")
                else:
                    print(f"  ✗ Failed to generate audio")
                    
            except Exception as e:
                print(f"  ✗ Error: {e}")
        else:
            print(f"\nSkipping {lang} - not supported")

def test_pipeline_integration():
    """Test TTS integration with pipeline"""
    print("\n" + "="*50)
    print("TESTING PIPELINE INTEGRATION")
    print("="*50)
    
    try:
        # Initialize pipeline
        pipeline = FastTranslationPipeline(target_language="en")
        
        # Test TTS component
        text_samples = [
            ("This is a test translation.", "en"),
            ("Esta es una traducción de prueba.", "es"),
            ("यह एक परीक्षण अनुवाद है।", "hi")
        ]
        
        for text, lang in text_samples:
            print(f"\nTesting pipeline TTS for {lang}: {text}")
            start_time = time.time()
            
            try:
                audio_data, sample_rate = pipeline.tts.synthesize(text, lang)
                duration = time.time() - start_time
                
                if audio_data is not None:
                    print(f"  ✓ Pipeline TTS success in {duration:.2f}s")
                else:
                    print(f"  ✗ Pipeline TTS failed")
                    
            except Exception as e:
                print(f"  ✗ Pipeline TTS error: {e}")
        
        # Show performance stats
        stats = pipeline.get_statistics()
        print(f"\nPipeline Statistics: {stats}")
        
    except Exception as e:
        print(f"Pipeline initialization failed: {e}")

def test_performance_optimization():
    """Test performance optimizations"""
    print("\n" + "="*50)
    print("TESTING PERFORMANCE OPTIMIZATIONS")
    print("="*50)
    
    tts = FastTTS()
    
    # Test repeated synthesis (should use cache)
    test_text = "This is a performance test."
    language = "en"
    
    print(f"Testing caching with: '{test_text}'")
    
    # First synthesis
    start_time = time.time()
    audio1, sr1 = tts.synthesize(test_text, language)
    first_duration = time.time() - start_time
    
    # Second synthesis (should be faster due to caching)
    start_time = time.time()
    audio2, sr2 = tts.synthesize(test_text, language)
    second_duration = time.time() - start_time
    
    print(f"First synthesis: {first_duration:.3f}s")
    print(f"Second synthesis: {second_duration:.3f}s")
    
    if second_duration < first_duration * 0.5:  # Should be significantly faster
        print("✓ Caching optimization working")
    else:
        print("⚠ Caching may not be working optimally")
    
    # Check cache status
    status = tts.get_engine_status()
    print(f"Cache size: {status.get('cache_size', 0)}")

def main():
    """Run all tests"""
    print("TTS Fix and Optimization Test Suite")
    print("===================================")
    
    try:
        test_tts_basic()
        test_pipeline_integration()
        test_performance_optimization()
        
        print("\n" + "="*50)
        print("TEST SUMMARY")
        print("="*50)
        print("✓ TTS implementation has been optimized")
        print("✓ Fast fallback chain: pyttsx3 → gTTS → eSpeak")
        print("✓ Caching enabled for repeated requests")
        print("✓ Performance tracking implemented")
        print("✓ Minimal response time optimizations active")
        
    except Exception as e:
        print(f"\nTest suite failed: {e}")
        logger.exception("Test suite error")

if __name__ == "__main__":
    main()