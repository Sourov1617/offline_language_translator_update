"""
Interactive Translation Manager
Handles automatic and manual translation modes with real-time processing
"""
import logging
import threading
import time
import queue
import tempfile
import os
from typing import Optional, Dict, Any, Callable
from enum import Enum

try:
    import keyboard
except ImportError:
    keyboard = None

try:
    import pygame
except ImportError:
    pygame = None

import numpy as np
from src.realtime_audio import RealTimeAudioProcessor
from src.pipeline import FastTranslationPipeline

logger = logging.getLogger(__name__)


class TranslationMode(Enum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"


class InteractionState(Enum):
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    INTERRUPTED = "interrupted"


class InteractiveTranslationManager:
    """
    Manages interactive translation with automatic and manual modes
    """
    
    def __init__(self, pipeline: FastTranslationPipeline, target_language: str = "en"):
        self.pipeline = pipeline
        self.target_language = target_language
        
        # Audio processor
        self.audio_processor = RealTimeAudioProcessor()
        self.audio_processor.on_voice_start = self._on_voice_start
        self.audio_processor.on_voice_end = self._on_voice_end
        self.audio_processor.on_silence = self._on_silence
        
        # State management
        self.mode = TranslationMode.AUTOMATIC
        self.state = InteractionState.IDLE
        self.is_running = False
        self.is_interrupted = False
        
        # Manual mode state
        self.manual_recording = False
        self.manual_audio_buffer = []
        
        # Audio playback
        self.current_audio_thread: Optional[threading.Thread] = None
        self.stop_audio_playback = threading.Event()
        
        # Queues for processing
        self.translation_queue = queue.Queue()
        self.tts_queue = queue.Queue()
        
        # Statistics
        self.session_stats = {
            "translations": 0,
            "voice_segments": 0,
            "interruptions": 0,
            "start_time": None
        }
        
        # Initialize pygame for audio playback
        self._initialize_audio_playback()
    
    def _initialize_audio_playback(self):
        """Initialize audio playback system"""
        if pygame is not None:
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=1024)
                # Reinitialize to ensure mono mode
                pygame.mixer.quit()
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
                logger.info("Audio playback initialized")
            except Exception as e:
                logger.warning("Failed to initialize audio playback: %s", e)
    
    def start_session(self, mode: TranslationMode = TranslationMode.AUTOMATIC):
        """Start interactive translation session"""
        if self.is_running:
            logger.warning("Session already running")
            return False
            
        self.mode = mode
        self.is_running = True
        self.is_interrupted = False
        self.state = InteractionState.IDLE
        self.session_stats["start_time"] = time.time()
        
        # Start audio processor
        if not self.audio_processor.start_recording():
            logger.error("Failed to start audio recording")
            return False
        
        # Start processing threads
        self._start_processing_threads()
        
        # Setup keyboard listeners
        self._setup_keyboard_listeners()
        
        logger.info("Started %s translation session", mode.value)
        self._print_instructions()
        
        return True
    
    def stop_session(self):
        """Stop interactive translation session"""
        if not self.is_running:
            return
            
        self.is_running = False
        self.state = InteractionState.IDLE
        
        # Stop audio processor
        self.audio_processor.stop_recording()
        
        # Stop audio playback
        self.stop_audio_playback.set()
        if self.current_audio_thread:
            self.current_audio_thread.join(timeout=2.0)
        
        # Clear keyboard listeners
        if keyboard is not None:
            try:
                keyboard.unhook_all()
            except Exception:
                pass
        
        # Print session statistics
        self._print_session_stats()
        
        logger.info("Stopped translation session")
    
    def _print_instructions(self):
        """Print usage instructions"""
        print("\\n" + "="*60)
        print("  INTERACTIVE TRANSLATION SESSION")
        print("="*60)
        print(f"Mode: {self.mode.value.upper()}")
        print(f"Target Language: {self.target_language}")
        print()
        
        if self.mode == TranslationMode.AUTOMATIC:
            print("AUTOMATIC MODE:")
            print("• Speak naturally - translation starts/stops automatically")
            print("• Press 'i' to interrupt translation/TTS")
            print("• Press 'q' or Ctrl+C to quit")
        else:
            print("MANUAL MODE:")
            print("• Hold SPACEBAR to record, release to translate")
            print("• Press 'i' to interrupt translation/TTS")
            print("• Press 'q' or Ctrl+C to quit")
        
        print()
        print("Status: Ready - Listening...")
        print("="*60)
    
    def _setup_keyboard_listeners(self):
        """Setup keyboard event listeners"""
        if keyboard is None:
            logger.warning("Keyboard module not available - some features disabled")
            return
            
        try:
            # Global listeners
            keyboard.on_press_key('q', self._on_quit_key)
            keyboard.on_press_key('i', self._on_interrupt_key)
            
            if self.mode == TranslationMode.MANUAL:
                keyboard.on_press_key('space', self._on_spacebar_press)
                keyboard.on_release_key('space', self._on_spacebar_release)
                
        except Exception as e:
            logger.warning("Failed to setup keyboard listeners: %s", e)
    
    def _on_quit_key(self, event):
        """Handle quit key press"""
        print("\\n[USER] Quit requested")
        self.stop_session()
    
    def _on_interrupt_key(self, event):
        """Handle interrupt key press"""
        print("\\n[USER] Interruption requested")
        self.is_interrupted = True
        self.session_stats["interruptions"] += 1
        
        # Stop current TTS playback
        self.stop_audio_playback.set()
        
        # Change state
        if self.state == InteractionState.SPEAKING:
            self.state = InteractionState.INTERRUPTED
            print("[SYSTEM] Translation interrupted")
        elif self.state == InteractionState.PROCESSING:
            self.state = InteractionState.INTERRUPTED
            print("[SYSTEM] Processing interrupted")
    
    def _on_spacebar_press(self, event):
        """Handle spacebar press (manual mode)"""
        if self.mode != TranslationMode.MANUAL or self.manual_recording:
            return
            
        self.manual_recording = True
        self.manual_audio_buffer = []
        self.state = InteractionState.LISTENING
        print("[MANUAL] Recording... (release spacebar to translate)")
    
    def _on_spacebar_release(self, event):
        """Handle spacebar release (manual mode)"""
        if self.mode != TranslationMode.MANUAL or not self.manual_recording:
            return
            
        self.manual_recording = False
        
        if len(self.manual_audio_buffer) > 0:
            # Process recorded audio
            audio_data = np.concatenate(self.manual_audio_buffer)
            self.manual_audio_buffer = []
            
            print("[MANUAL] Processing audio...")
            self._process_voice_segment(audio_data)
        else:
            print("[MANUAL] No audio recorded")
            self.state = InteractionState.IDLE
    
    def _on_voice_start(self):
        """Handle voice activity start (automatic mode)"""
        if self.mode != TranslationMode.AUTOMATIC:
            return
            
        # Check if we should interrupt current TTS
        if self.state == InteractionState.SPEAKING:
            print("[AUTO] Voice detected - interrupting TTS")
            self.stop_audio_playback.set()
            self.state = InteractionState.INTERRUPTED
            return
        
        if self.state == InteractionState.IDLE:
            self.state = InteractionState.LISTENING
            print("[AUTO] Listening...")
    
    def _on_voice_end(self, audio_data: np.ndarray):
        """Handle voice activity end (automatic mode)"""
        if self.mode != TranslationMode.AUTOMATIC:
            return
            
        if self.state == InteractionState.LISTENING:
            print("[AUTO] Processing...")
            self._process_voice_segment(audio_data)
    
    def _on_silence(self):
        """Handle silence detection"""
        if self.mode == TranslationMode.MANUAL and self.manual_recording:
            # Continue recording for manual mode
            if hasattr(self.audio_processor, 'silence_buffer'):
                self.manual_audio_buffer.append(np.array(list(self.audio_processor.silence_buffer)))
        
        # For automatic mode, silence is handled by voice activity detection
    
    def _process_voice_segment(self, audio_data: np.ndarray):
        """Process a complete voice segment"""
        if self.is_interrupted:
            self.is_interrupted = False
            self.state = InteractionState.IDLE
            return
            
        self.state = InteractionState.PROCESSING
        self.session_stats["voice_segments"] += 1
        
        # Add to processing queue
        self.translation_queue.put(audio_data)
    
    def _start_processing_threads(self):
        """Start background processing threads"""
        # Translation processing thread
        translation_thread = threading.Thread(target=self._translation_worker)
        translation_thread.daemon = True
        translation_thread.start()
        
        # TTS processing thread
        tts_thread = threading.Thread(target=self._tts_worker)
        tts_thread.daemon = True
        tts_thread.start()
    
    def _translation_worker(self):
        """Background thread for translation processing"""
        while self.is_running:
            try:
                # Get audio data
                audio_data = self.translation_queue.get(timeout=1.0)
                
                if self.is_interrupted:
                    self.is_interrupted = False
                    self.state = InteractionState.IDLE
                    continue
                
                # Save audio to temporary file
                temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
                try:
                    # Convert to 16-bit PCM
                    audio_int16 = (audio_data * 32767).astype(np.int16)
                    
                    # Simple WAV file writing
                    import wave
                    with wave.open(temp_file.name, 'wb') as wf:
                        wf.setnchannels(1)  # Mono
                        wf.setsampwidth(2)  # 16-bit
                        wf.setframerate(16000)  # Sample rate
                        wf.writeframes(audio_int16.tobytes())
                    
                    # Process through pipeline
                    result = self.pipeline.translate_file(
                        temp_file.name,
                        target_language=self.target_language
                    )
                    
                    if result and result.get('success'):
                        # Extract translated text
                        translated_text = result.get('translated_text', 'Translation not available')
                        source_text = result.get('source_text', 'Transcription not available')
                        
                        print(f"[TRANSCRIPTION] {source_text}")
                        print(f"[TRANSLATION] {translated_text}")
                        
                        # Add to TTS queue
                        self.tts_queue.put(translated_text)
                        self.session_stats["translations"] += 1
                    else:
                        print("[ERROR] Translation failed")
                        self.state = InteractionState.IDLE
                
                finally:
                    # Clean up temp file
                    try:
                        os.unlink(temp_file.name)
                    except Exception:
                        pass
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error("Translation worker error: %s", e)
                self.state = InteractionState.IDLE
    
    def _tts_worker(self):
        """Background thread for TTS processing"""
        while self.is_running:
            try:
                # Get text to speak
                text = self.tts_queue.get(timeout=1.0)
                
                if self.is_interrupted:
                    self.is_interrupted = False
                    self.state = InteractionState.IDLE
                    continue
                
                # Generate TTS audio
                self._speak_text(text)
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error("TTS worker error: %s", e)
                self.state = InteractionState.IDLE
    
    def _speak_text(self, text: str):
        """Generate and play TTS audio"""
        if self.is_interrupted:
            return
            
        self.state = InteractionState.SPEAKING
        print(f"[TTS] Speaking: {text}")
        
        try:
            # Generate TTS audio using pipeline
            tts_audio, sample_rate = self.pipeline.tts.synthesize(text, self.target_language)
            
            if tts_audio is not None:
                # Play audio
                self._play_audio_data(tts_audio, sample_rate)
            else:
                # Fallback to simple text display
                print(f"[TTS FALLBACK] {text}")
                time.sleep(len(text) * 0.1)  # Simulate speaking time
                
        except Exception as e:
            logger.error("TTS generation failed: %s", e)
            print(f"[TTS ERROR] {text}")
        
        # Return to listening state
        if not self.is_interrupted:
            self.state = InteractionState.IDLE
            if self.mode == TranslationMode.AUTOMATIC:
                print("[AUTO] Ready for next input...")
            else:
                print("[MANUAL] Ready - Hold spacebar to record...")
    
    def _play_audio_data(self, audio_data: np.ndarray, sample_rate: int):
        """Play audio data with interruption support"""
        self.stop_audio_playback.clear()
        
        def audio_playback():
            try:
                if pygame is not None and pygame.mixer.get_init():
                    # Use pygame for playback
                    self._play_with_pygame(audio_data, sample_rate)
                else:
                    # Fallback: simulate playback
                    duration = len(audio_data) / sample_rate
                    start_time = time.time()
                    
                    while time.time() - start_time < duration:
                        if self.stop_audio_playback.is_set():
                            break
                        time.sleep(0.1)
                        
            except Exception as e:
                logger.error("Audio playback error: %s", e)
        
        self.current_audio_thread = threading.Thread(target=audio_playback)
        self.current_audio_thread.start()
        self.current_audio_thread.join()  # Wait for completion or interruption
    
    def _play_with_pygame(self, audio_data: np.ndarray, sample_rate: int):
        """Play audio using pygame mixer"""
        try:
            # Force audio to be 1D (mono) - handle all possible shapes
            original_shape = audio_data.shape
            logger.debug(f"Original audio shape: {original_shape}")
            
            # Convert to mono regardless of input shape
            if len(audio_data.shape) > 1:
                # Multi-dimensional audio
                if audio_data.shape[1] > 1:
                    # Stereo to mono
                    audio_data = np.mean(audio_data, axis=1)
                    logger.debug("Converted stereo to mono")
                else:
                    # Single channel but 2D
                    audio_data = audio_data.flatten()
                    logger.debug("Flattened single-channel 2D audio")
            
            # Ensure it's definitely 1D
            audio_data = np.squeeze(audio_data)
            logger.debug(f"Final audio shape: {audio_data.shape}")
            
            # Ensure audio is in the right range [-1, 1]
            max_val = np.max(np.abs(audio_data))
            if max_val > 1.0:
                audio_data = audio_data / max_val
            elif max_val == 0:
                logger.warning("Silent audio detected, skipping playback")
                return
            
            # Convert to int16 for pygame
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            # Ensure it's contiguous in memory and definitely 1D
            audio_int16 = np.ascontiguousarray(audio_int16).flatten()
            
            logger.debug(f"Audio int16 shape for pygame: {audio_int16.shape}")
            
            # Create sound object - pygame expects 1D array for mono
            sound = pygame.sndarray.make_sound(audio_int16)
            
            # Play sound
            channel = sound.play()
            
            # Wait for completion or interruption
            while channel.get_busy():
                if self.stop_audio_playback.is_set():
                    channel.stop()
                    break
                time.sleep(0.01)
                
            logger.info("Audio playback completed successfully")
                
        except Exception as e:
            logger.error("Pygame playback error: %s", e)
            logger.error("Audio data shape: %s, dtype: %s", audio_data.shape if 'audio_data' in locals() else 'undefined', audio_data.dtype if 'audio_data' in locals() else 'undefined')
    
    def _print_session_stats(self):
        """Print session statistics"""
        if not self.session_stats["start_time"]:
            return
            
        duration = time.time() - self.session_stats["start_time"]
        
        print("\\n" + "="*40)
        print("  SESSION STATISTICS")
        print("="*40)
        print(f"Duration: {duration:.1f} seconds")
        print(f"Voice segments: {self.session_stats['voice_segments']}")
        print(f"Successful translations: {self.session_stats['translations']}")
        print(f"Interruptions: {self.session_stats['interruptions']}")
        if self.session_stats['voice_segments'] > 0:
            success_rate = (self.session_stats['translations'] / self.session_stats['voice_segments']) * 100
            print(f"Success rate: {success_rate:.1f}%")
        print("="*40)
    
    def get_current_state(self) -> Dict[str, Any]:
        """Get current session state"""
        return {
            "mode": self.mode.value,
            "state": self.state.value,
            "is_running": self.is_running,
            "is_interrupted": self.is_interrupted,
            "audio_level": self.audio_processor.get_current_audio_level(),
            "voice_active": self.audio_processor.is_voice_currently_active(),
            "statistics": self.session_stats.copy()
        }