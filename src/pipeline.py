"""Pipeline Module - Optimized for Fast Response Times"""
import logging
import time
import threading
import concurrent.futures
from src.asr import StreamingASR
from src.language_detection import LanguageDetector  
from src.translation import QuantizedTranslator
from src.tts import FastTTS

logger = logging.getLogger(__name__)

class FastTranslationPipeline:
    def __init__(self, asr_model_size="small", cache_dir="./models/", target_language="en", 
                 asr_compute_type="int8", confidence_threshold=0.3, max_workers=2):
        self.target_language = target_language
        self.cache_dir = cache_dir
        self.confidence_threshold = confidence_threshold
        self.max_workers = max_workers
        
        # Initialize components with performance optimizations
        self.asr = StreamingASR(model_size=asr_model_size, compute_type=asr_compute_type)
        self.language_detector = LanguageDetector()
        self.translator = QuantizedTranslator()
        self.tts = FastTTS()
        
        # Threading pool for parallel processing
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)
        
        # Simple caching for repeated translations
        self.translation_cache = {}
        self.max_cache_size = 100
        
        # Performance tracking
        self.performance_stats = {
            "total_requests": 0,
            "cache_hits": 0,
            "avg_response_time": 0.0,
            "component_times": {
                "asr": 0.0,
                "translation": 0.0,
                "tts": 0.0
            }
        }
    def _get_cache_key(self, text: str, source_lang: str, target_lang: str) -> str:
        """Generate cache key for translation"""
        import hashlib
        key = f"{text}_{source_lang}_{target_lang}"
        return hashlib.md5(key.encode()).hexdigest()[:16]
    
    def _update_performance_stats(self, component: str, duration: float):
        """Update performance statistics"""
        self.performance_stats["component_times"][component] = duration
        
    def translate_file(self, audio_file, target_language=None, source_language=None, use_cache=True):
        """
        Process audio file through the complete translation pipeline with optimizations
        
        Args:
            audio_file: Path to input audio file
            target_language: Target language code
            source_language: Source language hint (optional)
            use_cache: Whether to use translation caching
            
        Returns:
            dict: Result containing transcription, translation, and metadata
        """
        start_time = time.time()
        target_lang = target_language or self.target_language
        
        try:
            logger.info("Starting optimized translation pipeline: %s -> %s", audio_file, target_lang)
            
            # Step 1: Speech-to-Text (ASR) - Optimized with faster settings
            logger.info("Step 1: Transcribing audio...")
            asr_start = time.time()
            
            transcribed_text, detected_language, asr_confidence = self.asr.transcribe_file(
                audio_file, language=source_language
            )
            
            asr_duration = time.time() - asr_start
            self._update_performance_stats("asr", asr_duration)
            
            # Clean and validate transcription
            transcribed_text = transcribed_text.strip() if transcribed_text else ""
            
            if not transcribed_text or asr_confidence < self.confidence_threshold:
                logger.warning("Low confidence transcription: %s (conf: %.2f)", 
                             transcribed_text, asr_confidence)
                return {
                    "success": False,
                    "message": f"Low confidence transcription (conf: {asr_confidence:.2f})",
                    "source_text": transcribed_text,
                    "asr_confidence": asr_confidence,
                    "processing_time": time.time() - start_time
                }
            
            # Safely handle Unicode characters for logging
            safe_text = transcribed_text.encode('ascii', 'replace').decode('ascii')
            logger.info("Transcription: '%s' (lang: %s, conf: %.2f, time: %.2fs)", 
                       safe_text, detected_language, asr_confidence, asr_duration)
            
            # Step 2: Language Detection (if not detected by ASR) - Parallel with translation prep
            if not detected_language or detected_language == "unknown":
                logger.info("Step 2: Detecting language...")
                detected_language, lang_confidence = self.language_detector.detect_language(transcribed_text)
                logger.info("Detected language: %s (conf: %.2f)", detected_language, lang_confidence)
            
            # Step 3: Translation with caching
            translation_start = time.time()
            
            if detected_language == target_lang:
                logger.info("Source and target languages are the same, skipping translation")
                translated_text = transcribed_text
                translation_confidence = 1.0
                translation_duration = 0.0
            else:
                # Check cache first
                cache_key = self._get_cache_key(transcribed_text, detected_language, target_lang)
                
                if use_cache and cache_key in self.translation_cache:
                    logger.info("Using cached translation")
                    translated_text, translation_confidence = self.translation_cache[cache_key]
                    self.performance_stats["cache_hits"] += 1
                    translation_duration = 0.001  # Negligible time for cache hit
                else:
                    logger.info("Step 3: Translating %s -> %s", detected_language, target_lang)
                    translated_text, translation_confidence = self.translator.translate(
                        transcribed_text, detected_language, target_lang
                    )
                    
                    translation_duration = time.time() - translation_start
                    
                    # Cache the translation if successful
                    if use_cache and translation_confidence > 0.5 and len(self.translation_cache) < self.max_cache_size:
                        self.translation_cache[cache_key] = (translated_text, translation_confidence)
                
                # Safely handle Unicode characters for logging
                safe_translation = translated_text.encode('ascii', 'replace').decode('ascii')
                logger.info("Translation: '%s' (conf: %.2f, time: %.2fs)", 
                           safe_translation, translation_confidence, translation_duration)
            
            self._update_performance_stats("translation", translation_duration)
            
            # Step 4: Text-to-Speech (optimized)
            logger.info("Step 4: Generating speech...")
            tts_start = time.time()
            
            tts_result = self.tts.synthesize(translated_text, target_lang)
            
            tts_duration = time.time() - tts_start
            self._update_performance_stats("tts", tts_duration)
            
            # Handle TTS result (returns tuple of audio_data, sample_rate)
            audio_path = None
            if tts_result and tts_result[0] is not None:
                # Save audio to temporary file
                import tempfile
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
                    audio_path = f.name
                    self.tts.save_audio(tts_result[0], audio_path, tts_result[1])
            
            total_time = time.time() - start_time
            
            # Update performance statistics
            self.performance_stats["total_requests"] += 1
            self.performance_stats["avg_response_time"] = (
                (self.performance_stats["avg_response_time"] * (self.performance_stats["total_requests"] - 1) + total_time) /
                self.performance_stats["total_requests"]
            )
            
            # Prepare result
            result = {
                "success": True,
                "source_text": transcribed_text,
                "translated_text": translated_text,
                "source_language": detected_language,
                "target_language": target_lang,
                "asr_confidence": asr_confidence,
                "translation_confidence": translation_confidence,
                "output_audio_path": audio_path,
                "processing_time": total_time,
                "component_times": {
                    "asr": asr_duration,
                    "translation": translation_duration,
                    "tts": tts_duration
                },
                "cache_used": use_cache and cache_key in self.translation_cache if 'cache_key' in locals() else False
            }
            
            logger.info("Pipeline completed successfully in %.2fs (ASR: %.2fs, Translation: %.2fs, TTS: %.2fs)", 
                       total_time, asr_duration, translation_duration, tts_duration)
            return result
            
        except Exception as e:
            logger.error("Pipeline failed: %s", e)
            return {
                "success": False,
                "message": f"Pipeline error: {str(e)}",
                "source_text": None,
                "translated_text": None,
                "processing_time": time.time() - start_time
            }
    def get_statistics(self):
        """Get performance statistics"""
        return {
            "total_requests": self.performance_stats["total_requests"],
            "cache_hits": self.performance_stats["cache_hits"],
            "cache_hit_rate": (
                self.performance_stats["cache_hits"] / max(1, self.performance_stats["total_requests"]) * 100
            ),
            "avg_response_time": self.performance_stats["avg_response_time"],
            "component_times": self.performance_stats["component_times"].copy(),
            "cache_size": len(self.translation_cache),
            "max_cache_size": self.max_cache_size
        }
        
    def clear_cache(self):
        """Clear translation cache"""
        self.translation_cache.clear()
        self.tts.clear_cache()
        logger.info("Translation and TTS caches cleared")
        
    def get_supported_languages(self):
        """Get supported languages from all components"""
        return ["en", "es", "fr", "hi", "de", "it", "pt", "ru"]
        
    def save_output_audio(self, result, output_file):
        """Save output audio from pipeline result"""
        if result.get("output_audio_path") and result["output_audio_path"]:
            try:
                import shutil
                shutil.copy2(result["output_audio_path"], output_file)
                logger.info("Audio saved to %s", output_file)
                return True
            except Exception as e:
                logger.error("Failed to save audio: %s", e)
                return False
        return False
    
    def close(self):
        """Clean up resources"""
        self.executor.shutdown(wait=True)
        self.clear_cache()


# Alias for backward compatibility  
TranslationPipeline = FastTranslationPipeline