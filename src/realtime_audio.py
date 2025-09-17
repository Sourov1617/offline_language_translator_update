"""
Real-time Audio Processing Module
Handles voice activity detection, noise filtering, and real-time audio capture
"""
import logging
import threading
import time
import queue
import numpy as np
from typing import Optional, Callable, Dict, Any
import collections

try:
    import pyaudio
except ImportError:
    pyaudio = None

try:
    import soundfile as sf
except ImportError:
    sf = None

try:
    import librosa
    import scipy.signal
    from scipy.fft import fft, ifft
except ImportError:
    librosa = None
    scipy = None

logger = logging.getLogger(__name__)


class VoiceActivityDetector:
    """
    Real-time voice activity detection using energy and spectral features
    """
    
    def __init__(self, sample_rate=16000, frame_size=512):
        self.sample_rate = sample_rate
        self.frame_size = frame_size
        
        # Improved thresholds for better speech detection
        self.energy_threshold = 0.003  # Balanced for sensitivity
        self.zero_crossing_threshold = 0.40  # Adjusted for clearer speech
        self.spectral_centroid_threshold = 1200  # Better voice range
        
        # Adaptive thresholds with longer memory
        self.energy_buffer = collections.deque(maxlen=100)  # Longer memory for stability
        self.background_energy = 0.001  # Lower baseline for quiet environments
        
    def detect_voice(self, audio_chunk: np.ndarray) -> Dict[str, Any]:
        """
        Detect voice activity in audio chunk
        
        Args:
            audio_chunk: Audio data
            
        Returns:
            Dict with voice detection results
        """
        if len(audio_chunk) == 0:
            return {"has_voice": False, "confidence": 0.0}
            
        # Calculate energy
        energy = np.mean(audio_chunk ** 2)
        self.energy_buffer.append(energy)
        
        # Update background energy more conservatively (only during very quiet periods)
        if energy < self.background_energy * 1.5:  # Changed from 2 to 1.5 - more conservative
            self.background_energy = 0.98 * self.background_energy + 0.02 * energy  # Slower adaptation
            
        # Adaptive energy threshold - more responsive
        adaptive_threshold = max(self.energy_threshold, self.background_energy * 3)  # Reduced multiplier further
        
        # Energy-based detection - more lenient 
        energy_voice = energy > adaptive_threshold and energy > self.background_energy * 4  # Reduced from 6 to 4
        
        # Zero crossing rate - allow broader range for speech
        zero_crossings = np.sum(np.diff(np.sign(audio_chunk)) != 0)
        zcr = zero_crossings / len(audio_chunk)
        zcr_voice = 0.03 <= zcr <= self.zero_crossing_threshold  # Broader speech range
        
        # Spectral centroid (if librosa is available)
        spectral_voice = False  # Changed default to False for more accurate detection
        if librosa is not None:
            try:
                spectral_centroid = librosa.feature.spectral_centroid(
                    y=audio_chunk, sr=self.sample_rate
                )[0, 0]
                spectral_voice = spectral_centroid > self.spectral_centroid_threshold
            except Exception:
                spectral_voice = False  # Ensure it stays False on error
        
        # Combine indicators - require at least 2 out of 3 for better accuracy
        voice_indicators = [energy_voice, zcr_voice, spectral_voice]
        voice_count = sum(voice_indicators)
        
        # More strict detection - require at least 2 indicators for voice
        # This prevents false positives from background noise
        has_voice = voice_count >= 2 or (energy_voice and energy > adaptive_threshold * 2)  # Strong energy can override
        confidence = voice_count / len(voice_indicators)
        
        return {
            "has_voice": has_voice,
            "confidence": confidence,
            "energy": energy,
            "energy_threshold": adaptive_threshold,
            "zcr": zcr,
            "background_energy": self.background_energy,
            "indicators": {
                "energy": energy_voice,
                "zcr": zcr_voice, 
                "spectral": spectral_voice,
                "count": voice_count
            }
        }


class NoiseFilter:
    """
    Real-time noise filtering using spectral subtraction and adaptive filtering
    """
    
    def __init__(self, sample_rate=16000, frame_size=512):
        self.sample_rate = sample_rate
        self.frame_size = frame_size
        self.noise_profile = None
        self.alpha = 3.0  # Increased over-subtraction factor for more aggressive noise removal
        self.beta = 0.1   # Increased spectral floor to prevent artifacts
        
    def update_noise_profile(self, audio_chunk: np.ndarray):
        """Update noise profile during silent periods"""
        if librosa is None or scipy is None:
            return
            
        try:
            # Convert to frequency domain
            fft_data = fft(audio_chunk)
            magnitude = np.abs(fft_data)
            
            if self.noise_profile is None:
                self.noise_profile = magnitude
            else:
                # Exponential moving average
                self.noise_profile = 0.9 * self.noise_profile + 0.1 * magnitude
        except Exception as e:
            logger.debug("Noise profile update failed: %s", e)
    
    def filter_noise(self, audio_chunk: np.ndarray) -> np.ndarray:
        """
        Apply noise filtering to audio chunk
        
        Args:
            audio_chunk: Input audio data
            
        Returns:
            Filtered audio data
        """
        if librosa is None or scipy is None or self.noise_profile is None:
            # Fallback: simple high-pass filter
            return self._simple_highpass_filter(audio_chunk)
        
        try:
            # Spectral subtraction
            fft_data = fft(audio_chunk)
            magnitude = np.abs(fft_data)
            phase = np.angle(fft_data)
            
            # Spectral subtraction
            gain = 1.0 - self.alpha * (self.noise_profile / (magnitude + 1e-10))
            gain = np.maximum(gain, self.beta)
            
            # Apply gain
            filtered_magnitude = magnitude * gain
            filtered_fft = filtered_magnitude * np.exp(1j * phase)
            
            # Convert back to time domain
            filtered_audio = np.real(ifft(filtered_fft))
            
            return filtered_audio.astype(np.float32)
            
        except Exception as e:
            logger.debug("Spectral subtraction failed: %s", e)
            return self._simple_highpass_filter(audio_chunk)
    
    def _simple_highpass_filter(self, audio_chunk: np.ndarray) -> np.ndarray:
        """Simple high-pass filter fallback"""
        if scipy is None:
            return audio_chunk
            
        try:
            # High-pass filter to remove low-frequency noise
            nyquist = self.sample_rate / 2
            cutoff = 300  # Hz
            sos = scipy.signal.butter(4, cutoff / nyquist, btype='high', output='sos')
            filtered = scipy.signal.sosfilt(sos, audio_chunk)
            return filtered.astype(np.float32)
        except Exception:
            return audio_chunk


class RealTimeAudioProcessor:
    """
    Real-time audio processing with VAD, noise filtering, and buffering
    """
    
    def __init__(self, sample_rate=16000, chunk_size=1024, channels=1):
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.channels = channels
        self.format = pyaudio.paInt16 if pyaudio else None
        
        # Audio stream
        self.audio = None
        self.stream = None
        self.is_recording = False
        
        # Processing components
        self.vad = VoiceActivityDetector(sample_rate)
        self.noise_filter = NoiseFilter(sample_rate)
        
        # Buffers
        self.audio_buffer = queue.Queue()
        self.voice_buffer = collections.deque(maxlen=sample_rate * 10)  # 10 seconds
        self.silence_buffer = collections.deque(maxlen=sample_rate * 2)  # 2 seconds
        
        # State
        self.is_voice_active = False
        self.voice_start_time = None
        self.silence_duration = 0
        self.min_voice_duration = 0.8  # Reduced minimum voice duration 
        self.max_silence_duration = 2.0  # 2 seconds silence triggers translation (reduced from 2.5)
        self.max_voice_duration = 90.0  # 90 seconds max recording before auto-processing
        
        # Callbacks
        self.on_voice_start: Optional[Callable] = None
        self.on_voice_end: Optional[Callable[[np.ndarray], None]] = None
        self.on_silence: Optional[Callable] = None
        
        # Threading
        self.processing_thread = None
        self.stop_processing = threading.Event()
        
    def initialize_audio(self) -> bool:
        """Initialize PyAudio"""
        if pyaudio is None:
            logger.error("PyAudio not available")
            return False
            
        try:
            self.audio = pyaudio.PyAudio()
            return True
        except Exception as e:
            logger.error("Failed to initialize PyAudio: %s", e)
            return False
    
    def start_recording(self) -> bool:
        """Start real-time audio recording"""
        if not self.initialize_audio():
            return False
            
        try:
            self.stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._audio_callback
            )
            
            self.is_recording = True
            self.stop_processing.clear()
            
            # Start processing thread
            self.processing_thread = threading.Thread(target=self._process_audio_loop)
            self.processing_thread.start()
            
            self.stream.start_stream()
            logger.info("Started real-time audio recording")
            return True
            
        except Exception as e:
            logger.error("Failed to start recording: %s", e)
            return False
    
    def stop_recording(self):
        """Stop audio recording"""
        self.is_recording = False
        self.stop_processing.set()
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            
        if self.audio:
            self.audio.terminate()
            
        if self.processing_thread:
            self.processing_thread.join(timeout=2.0)
            
        logger.info("Stopped real-time audio recording")
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio callback for real-time audio"""
        try:
            # Convert to numpy array
            audio_data = np.frombuffer(in_data, dtype=np.int16).astype(np.float32) / 32768.0
            
            # Add to processing queue
            self.audio_buffer.put(audio_data)
            
            return (None, pyaudio.paContinue)
        except Exception as e:
            logger.error("Audio callback error: %s", e)
            return (None, pyaudio.paComplete)
    
    def _process_audio_loop(self):
        """Main audio processing loop"""
        while not self.stop_processing.is_set():
            try:
                # Get audio chunk with timeout
                audio_chunk = self.audio_buffer.get(timeout=0.1)
                self._process_audio_chunk(audio_chunk)
            except queue.Empty:
                continue
            except Exception as e:
                logger.error("Audio processing error: %s", e)
    
    def _process_audio_chunk(self, audio_chunk: np.ndarray):
        """Process individual audio chunk"""
        # Apply noise filtering
        filtered_audio = self.noise_filter.filter_noise(audio_chunk)
        
        # Voice activity detection
        vad_result = self.vad.detect_voice(filtered_audio)
        
        current_time = time.time()
        
        if vad_result["has_voice"]:
            # Voice detected
            if not self.is_voice_active:
                # Voice just started
                self.is_voice_active = True
                self.voice_start_time = current_time
                self.silence_duration = 0
                
                if self.on_voice_start and callable(self.on_voice_start):
                    self.on_voice_start()
                    
                logger.info("Voice activity started - energy: %.6f, confidence: %.2f", 
                           vad_result["energy"], vad_result["confidence"])
            
            # Add to voice buffer
            self.voice_buffer.extend(filtered_audio)
            
            # Check for max recording duration
            voice_duration = current_time - self.voice_start_time if self.voice_start_time else 0
            if voice_duration >= self.max_voice_duration:
                # Force processing due to max duration reached
                logger.info("Max recording duration reached (%.1fs), forcing processing", voice_duration)
                self.is_voice_active = False
                
                # Extract voice audio
                voice_audio = np.array(list(self.voice_buffer))
                self.voice_buffer.clear()
                
                # Amplify audio if needed
                max_amplitude = np.max(np.abs(voice_audio)) if len(voice_audio) > 0 else 0
                if max_amplitude > 0 and max_amplitude < 0.01:
                    amplification_factor = min(0.3 / max_amplitude, 100)
                    voice_audio = voice_audio * amplification_factor
                    logger.info("Amplified quiet audio by %.1fx (was %.6f, now %.6f)", 
                               amplification_factor, max_amplitude, np.max(np.abs(voice_audio)))
                
                logger.info("Voice segment complete! Processing %.2f seconds of audio (%d samples)", 
                           voice_duration, len(voice_audio))
                
                if self.on_voice_end and callable(self.on_voice_end) and len(voice_audio) > 0:
                    self.on_voice_end(voice_audio)
                
                # Reset silence duration
                self.silence_duration = 0
                return
            
            # Update noise profile during silence
            if vad_result["energy"] < vad_result["energy_threshold"] * 0.5:
                self.noise_filter.update_noise_profile(audio_chunk)
        
        else:
            # No voice detected
            if self.is_voice_active:
                # Count silence duration
                self.silence_duration += len(audio_chunk) / self.sample_rate
                
                # Add to voice buffer (might be brief pause)
                self.voice_buffer.extend(filtered_audio)
                
                # Check if voice segment is complete
                voice_duration = current_time - self.voice_start_time if self.voice_start_time else 0
                
                logger.debug("Silence detected - duration: %.2f/%.2f, voice_duration: %.2f", 
                           self.silence_duration, self.max_silence_duration, voice_duration)
                
                if (self.silence_duration >= self.max_silence_duration and 
                    voice_duration >= self.min_voice_duration):
                    
                    # Voice segment complete
                    self.is_voice_active = False
                    
                    # Extract voice audio
                    voice_audio = np.array(list(self.voice_buffer))
                    self.voice_buffer.clear()
                    
                    # Amplify audio if it's too quiet
                    max_amplitude = np.max(np.abs(voice_audio)) if len(voice_audio) > 0 else 0
                    if max_amplitude > 0 and max_amplitude < 0.01:  # Very quiet audio
                        # Calculate amplification factor (target max around 0.3)
                        amplification_factor = min(0.3 / max_amplitude, 100)  # Cap at 100x
                        voice_audio = voice_audio * amplification_factor
                        logger.info("Amplified quiet audio by %.1fx (was %.6f, now %.6f)", 
                                   amplification_factor, max_amplitude, np.max(np.abs(voice_audio)))
                    
                    logger.info("Voice segment complete! Processing %.2f seconds of audio (%d samples)", 
                               voice_duration, len(voice_audio))
                    
                    if self.on_voice_end and callable(self.on_voice_end) and len(voice_audio) > 0:
                        self.on_voice_end(voice_audio)
                    else:
                        logger.warning("⚠️ on_voice_end callback not set or audio empty!")
            
            else:
                # Continuous silence
                self.silence_buffer.extend(filtered_audio)
                
                # Update noise profile
                self.noise_filter.update_noise_profile(audio_chunk)
                
                if self.on_silence and callable(self.on_silence):
                    self.on_silence()
    
    def get_current_audio_level(self) -> float:
        """Get current audio input level"""
        if not self.is_recording:
            return 0.0
            
        try:
            # Get recent audio data
            audio_data = []
            while not self.audio_buffer.empty():
                try:
                    chunk = self.audio_buffer.get_nowait()
                    audio_data.extend(chunk)
                except queue.Empty:
                    break
            
            if audio_data:
                return float(np.sqrt(np.mean(np.array(audio_data) ** 2)))
            return 0.0
            
        except Exception:
            return 0.0
    
    def is_voice_currently_active(self) -> bool:
        """Check if voice is currently being detected"""
        return self.is_voice_active