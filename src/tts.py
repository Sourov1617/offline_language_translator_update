"""
Text-to-Speech Module  
Optimized TTS using lightweight models and fast fallbacks
"""
import logging
import os
import tempfile
import subprocess
import threading
import time
from typing import Optional, Tuple, Dict, Any
import numpy as np

try:
    import soundfile as sf
except ImportError:
    sf = None

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

try:
    import gtts
    from io import BytesIO
    import pygame
except ImportError:
    gtts = None
    BytesIO = None
    pygame = None

logger = logging.getLogger(__name__)


class FastTTS:
    """
    Fast Text-to-Speech system optimized for minimal latency
    Uses lightweight fallback chain: pyttsx3 -> gtts -> espeak
    """
    
    def __init__(self, model_cache_dir: str = "./models/tts/"):
        """
        Initialize FastTTS
        
        Args:
            model_cache_dir: Directory to cache TTS models
        """
        self.model_cache_dir = model_cache_dir
        self.sample_rate = 22050  # Standard TTS sample rate
        
        # Initialize engines
        self.pyttsx3_engine = None
        self.pyttsx3_lock = threading.Lock()
        self.engine_initialized = False
        
        # Check for dependencies
        self.has_soundfile = sf is not None
        self.has_pyttsx3 = pyttsx3 is not None
        self.has_gtts = gtts is not None
        self.has_espeak = self._check_espeak()
        
        # Performance settings
        self.max_text_length = 300  # Shorter texts for faster processing
        self.use_caching = True
        self.audio_cache = {}  # Simple in-memory cache
        
        # Ensure model directory exists
        os.makedirs(model_cache_dir, exist_ok=True)
        
        # Preload pyttsx3 engine in background
        if self.has_pyttsx3:
            threading.Thread(target=self._preload_pyttsx3, daemon=True).start()
        
        logger.info("FastTTS initialized with fallbacks: pyttsx3=%s, gtts=%s, espeak=%s", 
                   self.has_pyttsx3, self.has_gtts, self.has_espeak)
    def _preload_pyttsx3(self):
        """Preload pyttsx3 engine in background"""
        try:
            with self.pyttsx3_lock:
                if not self.engine_initialized:
                    self.pyttsx3_engine = pyttsx3.init()
                    # Set optimal settings for speed
                    self.pyttsx3_engine.setProperty('rate', 180)  # Faster speech
                    self.pyttsx3_engine.setProperty('volume', 0.9)
                    
                    # Try to set a good default voice
                    voices = self.pyttsx3_engine.getProperty('voices')
                    if voices:
                        # Prefer first available voice (usually default system voice)
                        self.pyttsx3_engine.setProperty('voice', voices[0].id)
                    
                    self.engine_initialized = True
                    logger.info("pyttsx3 engine preloaded successfully")
        except Exception as e:
            logger.warning("Failed to preload pyttsx3 engine: %s", e)
            self.has_pyttsx3 = False
    def _check_espeak(self) -> bool:
        """Check if eSpeak is available as fallback"""
        try:
            result = subprocess.run(['espeak', '--version'], 
                                 capture_output=True, text=True, timeout=3, check=False)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, OSError, FileNotFoundError):
            return False
            
    def _get_cache_key(self, text: str, language: str) -> str:
        """Generate cache key for text and language"""
        import hashlib
        return hashlib.md5(f"{text}_{language}".encode()).hexdigest()[:16]
    
    def _synthesize_with_pyttsx3(self, text: str, language: str) -> Optional[np.ndarray]:
        """
        Synthesize speech using pyttsx3 (fastest option)
        
        Args:
            text: Text to synthesize
            language: Language code
            
        Returns:
            Audio array or None
        """
        if not self.has_pyttsx3:
            return None
            
        # Check cache first
        if self.use_caching:
            cache_key = self._get_cache_key(text, language)
            if cache_key in self.audio_cache:
                logger.debug("Using cached audio for pyttsx3")
                return self.audio_cache[cache_key]
            
        try:
            # Ensure engine is ready
            if not self.engine_initialized:
                self._preload_pyttsx3()
                
            if not self.engine_initialized:
                return None
                
            with self.pyttsx3_lock:
                # Create temporary file for audio output
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                    temp_path = temp_file.name
                
                try:
                    # Set language-specific voice if available (simplified)
                    voices = self.pyttsx3_engine.getProperty('voices')
                    if voices and len(voices) > 0:
                        # Just use the first available voice for simplicity
                        self.pyttsx3_engine.setProperty('voice', voices[0].id)
                    
                    # Generate speech with timeout protection
                    self.pyttsx3_engine.save_to_file(text, temp_path)
                    
                    # Use a separate thread with timeout to avoid hanging
                    import threading
                    import queue
                    
                    result_queue = queue.Queue()
                    
                    def run_tts():
                        try:
                            self.pyttsx3_engine.runAndWait()
                            result_queue.put("success")
                        except Exception as e:
                            result_queue.put(f"error: {e}")
                    
                    tts_thread = threading.Thread(target=run_tts)
                    tts_thread.daemon = True
                    tts_thread.start()
                    
                    # Wait with timeout
                    try:
                        result = result_queue.get(timeout=10.0)  # 10 second timeout
                        if result != "success":
                            logger.error("pyttsx3 TTS failed: %s", result)
                            return None
                    except queue.Empty:
                        logger.error("pyttsx3 TTS timed out")
                        return None
                    
                    # Load the generated audio
                    if os.path.exists(temp_path) and os.path.getsize(temp_path) > 100:  # At least 100 bytes
                        if self.has_soundfile:
                            audio_data, sr = sf.read(temp_path)
                        else:
                            # Fallback without soundfile
                            audio_data = self._load_wav_simple(temp_path)
                            sr = self.sample_rate
                        
                        if audio_data is None:
                            return None
                            
                        # Ensure mono audio
                        if len(audio_data.shape) > 1:
                            audio_data = np.mean(audio_data, axis=1)
                        
                        # Resample if needed
                        if sr != self.sample_rate:
                            audio_data = self._resample_audio_simple(audio_data, sr, self.sample_rate)
                        
                        # Ensure float32 format and proper range
                        audio_data = audio_data.astype(np.float32)
                        
                        # Normalize to [-1, 1] range if needed
                        max_val = np.max(np.abs(audio_data))
                        if max_val > 1.0:
                            audio_data = audio_data / max_val
                        elif max_val == 0:
                            return None
                        
                        # Cache the result
                        if self.use_caching and len(self.audio_cache) < 50:  # Limit cache size
                            cache_key = self._get_cache_key(text, language)
                            self.audio_cache[cache_key] = audio_data
                        
                        return audio_data
                    else:
                        logger.error("pyttsx3 failed to generate audio file or file too small")
                        return None
                        
                finally:
                    # Clean up temporary file
                    if os.path.exists(temp_path):
                        try:
                            os.unlink(temp_path)
                        except OSError:
                            pass
                        
        except Exception as e:
            logger.error("pyttsx3 synthesis failed: %s", e)
            return None
    def _synthesize_with_gtts(self, text: str, language: str) -> Optional[np.ndarray]:
        """
        Synthesize speech using Google TTS (online, high quality)
        
        Args:
            text: Text to synthesize
            language: Language code
            
        Returns:
            Audio array or None
        """
        if not self.has_gtts or not gtts:
            return None
            
        # Check cache first
        if self.use_caching:
            cache_key = self._get_cache_key(text, language)
            if cache_key in self.audio_cache:
                logger.debug("Using cached audio for gtts")
                return self.audio_cache[cache_key]
            
        try:
            # Map language codes for gTTS
            gtts_lang_map = {
                'en': 'en', 'es': 'es', 'fr': 'fr', 'de': 'de',
                'hi': 'hi', 'it': 'it', 'pt': 'pt', 'ru': 'ru',
                'zh': 'zh', 'ja': 'ja', 'ko': 'ko', 'ar': 'ar'
            }
            
            gtts_lang = gtts_lang_map.get(language, 'en')
            
            # Create gTTS object with timeout
            tts = gtts.gTTS(text=text, lang=gtts_lang, slow=False)
            
            # Save to BytesIO buffer
            mp3_buffer = BytesIO()
            tts.write_to_fp(mp3_buffer)
            mp3_buffer.seek(0)
            
            # Save to temporary file for conversion
            with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as tmp_mp3:
                tmp_mp3.write(mp3_buffer.getvalue())
                tmp_mp3_path = tmp_mp3.name
                
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_wav:
                tmp_wav_path = tmp_wav.name
            
            try:
                # Convert MP3 to WAV using FFmpeg (if available)
                result = subprocess.run([
                    'ffmpeg', '-i', tmp_mp3_path, '-acodec', 'pcm_s16le',
                    '-ar', str(self.sample_rate), '-ac', '1', '-y', tmp_wav_path
                ], capture_output=True, text=True, timeout=15, check=False)
                
                if result.returncode == 0 and os.path.exists(tmp_wav_path):
                    if self.has_soundfile:
                        audio_data, sr = sf.read(tmp_wav_path)
                    else:
                        audio_data = self._load_wav_simple(tmp_wav_path)
                        sr = self.sample_rate
                    
                    # Ensure mono
                    if len(audio_data.shape) > 1:
                        audio_data = np.mean(audio_data, axis=1)
                    
                    # Resample if needed
                    if sr != self.sample_rate:
                        audio_data = self._resample_audio_simple(audio_data, sr, self.sample_rate)
                    
                    audio_data = audio_data.astype(np.float32)
                    
                    # Normalize
                    max_val = np.max(np.abs(audio_data))
                    if max_val > 1.0:
                        audio_data = audio_data / max_val
                    elif max_val == 0:
                        return None
                    
                    # Cache the result
                    if self.use_caching and len(self.audio_cache) < 50:
                        cache_key = self._get_cache_key(text, language)
                        self.audio_cache[cache_key] = audio_data
                    
                    return audio_data
                else:
                    logger.warning("FFmpeg conversion failed for gTTS, trying direct MP3 load")
                    return None
                    
            finally:
                # Clean up
                for path in [tmp_mp3_path, tmp_wav_path]:
                    if os.path.exists(path):
                        try:
                            os.unlink(path)
                        except OSError:
                            pass
                            
        except Exception as e:
            logger.error("gTTS synthesis failed: %s", e)
            return None
    def _synthesize_with_espeak(self, text: str, language: str) -> Optional[np.ndarray]:
        """
        Synthesize speech using eSpeak (lightweight fallback)
        
        Args:
            text: Text to synthesize  
            language: Language code
            
        Returns:
            Audio array or None
        """
        if not self.has_espeak:
            return None
            
        try:
            # Map language codes to eSpeak voices
            espeak_voices = {
                "en": "en", "es": "es", "fr": "fr", "de": "de",
                "hi": "hi", "it": "it", "pt": "pt", "ru": "ru",
                "zh": "zh", "ja": "ja", "ko": "ko", "ar": "ar"
            }
            
            voice = espeak_voices.get(language, "en")
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
                tmp_path = tmp_file.name
                
            # Run eSpeak with optimized settings for speed
            cmd = [
                'espeak',
                '-v', voice,
                '-s', '200',  # Faster speed
                '-p', '50',   # Pitch
                '-a', '80',   # Lower amplitude for safety
                '-w', tmp_path,  # Output file
                text
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=False)
            
            if result.returncode == 0 and os.path.exists(tmp_path):
                try:
                    # Load audio data
                    if self.has_soundfile:
                        audio_data, sr = sf.read(tmp_path)
                    else:
                        audio_data = self._load_wav_simple(tmp_path)
                        sr = self.sample_rate
                    
                    # Resample if necessary
                    if sr != self.sample_rate:
                        audio_data = self._resample_audio_simple(audio_data, sr, self.sample_rate)
                        
                    return audio_data.astype(np.float32)
                finally:
                    # Clean up
                    try:
                        os.unlink(tmp_path)
                    except OSError:
                        pass
            else:
                logger.error("eSpeak failed: %s", result.stderr)
                return None
                
        except (subprocess.CalledProcessError, OSError, ValueError) as e:
            logger.error("eSpeak synthesis failed: %s", e)
            return None
    def _load_wav_simple(self, filepath: str) -> Optional[np.ndarray]:
        """
        Simple WAV file loader when soundfile is not available
        
        Args:
            filepath: Path to WAV file
            
        Returns:
            Audio array or None
        """
        try:
            import wave
            with wave.open(filepath, 'rb') as wf:
                frames = wf.readframes(wf.getnframes())
                audio_data = np.frombuffer(frames, dtype=np.int16)
                
                # Convert to float32 and normalize
                audio_data = audio_data.astype(np.float32) / 32768.0
                
                return audio_data
        except Exception as e:
            logger.error("Simple WAV loading failed: %s", e)
            return None
    
    def _resample_audio_simple(self, audio: np.ndarray, src_sr: int, target_sr: int) -> np.ndarray:
        """
        Simple audio resampling without librosa
        
        Args:
            audio: Input audio array
            src_sr: Source sample rate
            target_sr: Target sample rate
            
        Returns:
            Resampled audio array
        """
        if src_sr == target_sr:
            return audio
            
        # Simple linear interpolation resampling
        try:
            from scipy import signal
            return signal.resample(audio, int(len(audio) * target_sr / src_sr))
        except ImportError:
            # Fallback: simple decimation/interpolation
            ratio = target_sr / src_sr
            new_length = int(len(audio) * ratio)
            
            # Simple linear interpolation
            x_old = np.linspace(0, 1, len(audio))
            x_new = np.linspace(0, 1, new_length)
            
            return np.interp(x_new, x_old, audio)
    def _preprocess_text(self, text: str, language: str) -> str:
        """
        Preprocess text for TTS synthesis (optimized for speed)
        
        Args:
            text: Input text
            language: Language code
            
        Returns:
            Preprocessed text
        """
        # Basic text cleaning
        text = text.strip()
        
        if not text:
            return ""
        
        # Limit text length for faster processing
        if len(text) > self.max_text_length:
            # Simple truncation at word boundary
            words = text.split()
            truncated_words = []
            char_count = 0
            
            for word in words:
                if char_count + len(word) + 1 <= self.max_text_length:
                    truncated_words.append(word)
                    char_count += len(word) + 1
                else:
                    break
            
            text = " ".join(truncated_words)
            if text and not text.endswith(('.', '!', '?')):
                text += "."
        
        # Quick punctuation normalization
        import re
        text = re.sub(r'[.]{3,}', '...', text)
        text = re.sub(r'[!]{2,}', '!', text) 
        text = re.sub(r'[?]{2,}', '?', text)
        
        # Remove problematic characters for TTS
        text = re.sub(r'[^\w\s.,!?\'"-]', '', text, flags=re.UNICODE)
        
        return text
    def synthesize(
        self, 
        text: str, 
        language: str = "en",
        use_fallback: bool = True
    ) -> Tuple[Optional[np.ndarray], int]:
        """
        Synthesize speech from text using optimized fallback chain
        
        Args:
            text: Text to synthesize
            language: Language code (ISO 639-1)
            use_fallback: Whether to use fallback TTS if primary fails
            
        Returns:
            Tuple of (audio_array, sample_rate) or (None, 0) if failed
        """
        if not text or not text.strip():
            return None, 0
            
        # Preprocess text for faster processing
        processed_text = self._preprocess_text(text, language)
        
        if not processed_text:
            return None, 0
            
        start_time = time.time()
        
        try:
            # Fast fallback chain: pyttsx3 -> gtts -> espeak
            
            # 1. Try pyttsx3 first (fastest, offline)
            if self.has_pyttsx3:
                audio_data = self._synthesize_with_pyttsx3(processed_text, language)
                if audio_data is not None:
                    elapsed = time.time() - start_time
                    logger.info("pyttsx3 TTS completed in %.2fs", elapsed)
                    return audio_data, self.sample_rate
            
            # 2. Try gTTS if fallback enabled and online
            if use_fallback and self.has_gtts:
                logger.info("Falling back to gTTS")
                audio_data = self._synthesize_with_gtts(processed_text, language)
                if audio_data is not None:
                    elapsed = time.time() - start_time
                    logger.info("gTTS completed in %.2fs", elapsed)
                    return audio_data, self.sample_rate
                    
            # 3. Try eSpeak as last resort
            if use_fallback and self.has_espeak:
                logger.info("Falling back to eSpeak")
                audio_data = self._synthesize_with_espeak(processed_text, language)
                if audio_data is not None:
                    elapsed = time.time() - start_time
                    logger.info("eSpeak completed in %.2fs", elapsed)
                    return audio_data, self.sample_rate
                    
            logger.error("All TTS methods failed for language: %s", language)
            return None, 0
            
        except (ValueError, RuntimeError, AttributeError) as e:
            logger.error("TTS synthesis failed: %s", e)
            return None, 0
    def save_audio(self, audio_data: np.ndarray, output_path: str, sample_rate: int = None) -> bool:
        """
        Save audio data to file
        
        Args:
            audio_data: Audio array
            output_path: Output file path
            sample_rate: Sample rate (uses default if None)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            sr = sample_rate or self.sample_rate
            
            if self.has_soundfile:
                sf.write(output_path, audio_data, sr)
            else:
                # Fallback using wave module
                import wave
                
                # Convert to int16
                audio_int16 = (audio_data * 32767).astype(np.int16)
                
                with wave.open(output_path, 'wb') as wf:
                    wf.setnchannels(1)  # Mono
                    wf.setsampwidth(2)  # 16-bit
                    wf.setframerate(sr)
                    wf.writeframes(audio_int16.tobytes())
                    
            return True
        except (IOError, OSError, ValueError) as e:
            logger.error("Failed to save audio: %s", e)
            return False
            
    def get_supported_languages(self) -> list:
        """
        Get list of supported languages
        
        Returns:
            List of supported language codes
        """
        # Basic support for most common languages
        base_languages = ["en", "es", "fr", "de", "hi", "it", "pt", "ru"]
        
        # Add additional languages based on available engines
        if self.has_gtts:
            base_languages.extend(["zh", "ja", "ko", "ar"])
            
        if self.has_espeak:
            # eSpeak supports many more languages
            base_languages.extend(["nl", "sv", "da", "no", "fi", "pl", "cs", "sk"])
            
        return sorted(list(set(base_languages)))
        
    def is_language_supported(self, language: str) -> bool:
        """
        Check if language is supported
        
        Args:
            language: Language code
            
        Returns:
            True if supported, False otherwise
        """
        return language in self.get_supported_languages()
    
    def clear_cache(self):
        """Clear audio cache to free memory"""
        self.audio_cache.clear()
        logger.info("TTS audio cache cleared")
    
    def get_engine_status(self) -> Dict[str, Any]:
        """Get status of available TTS engines"""
        return {
            "pyttsx3": {
                "available": self.has_pyttsx3,
                "initialized": self.engine_initialized,
                "priority": 1
            },
            "gtts": {
                "available": self.has_gtts,
                "requires_internet": True,
                "priority": 2
            },
            "espeak": {
                "available": self.has_espeak,
                "priority": 3
            },
            "cache_size": len(self.audio_cache),
            "max_text_length": self.max_text_length
        }


# Alias for backward compatibility
CompactTTS = FastTTS