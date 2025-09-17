"""ASR Module - Whisper-based Speech Recognition"""
import logging
import os

logger = logging.getLogger(__name__)

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logger.warning("Whisper not available, using fallback")

try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    FASTER_WHISPER_AVAILABLE = False
    logger.warning("Faster-whisper not available")

class StreamingASR:
    def __init__(self, model_size="small", device="auto", compute_type="int8"):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.model = None
        self.whisper_model = None
        
        # Initialize the model
        self._initialize_model()
        
    def _initialize_model(self):
        """Initialize the Whisper model"""
        try:
            if FASTER_WHISPER_AVAILABLE:
                logger.info("Initializing faster-whisper model: %s", self.model_size)
                self.model = WhisperModel(
                    self.model_size, 
                    device=self.device,
                    compute_type=self.compute_type
                )
                logger.info("Faster-whisper model loaded successfully")
            elif WHISPER_AVAILABLE:
                logger.info("Initializing OpenAI Whisper model: %s", self.model_size)
                self.whisper_model = whisper.load_model(self.model_size)
                logger.info("OpenAI Whisper model loaded successfully")
            else:
                logger.error("No Whisper implementation available")
                
        except Exception as e:
            logger.error("Failed to initialize ASR model: %s", e)
            self.model = None
            self.whisper_model = None
        
    def transcribe_file(self, audio_file, language=None):
        """
        Transcribe audio file to text
        
        Args:
            audio_file: Path to audio file
            language: Target language hint (optional)
            
        Returns:
            tuple: (transcribed_text, detected_language, confidence)
        """
        if not os.path.exists(audio_file):
            logger.error("Audio file not found: %s", audio_file)
            return None, None, 0.0
            
        try:
            if self.model is not None:
                # Use faster-whisper
                segments, info = self.model.transcribe(
                    audio_file,
                    language=language,
                    beam_size=5,
                    best_of=5,
                    temperature=0.0
                )
                
                # Combine all segments
                transcribed_text = " ".join([segment.text for segment in segments])
                detected_language = info.language
                confidence = info.language_probability
                
                # Fix common misdetections for English speech
                if detected_language in ['nn', 'no', 'da', 'sv'] and confidence < 0.8:
                    # Re-transcribe with forced English if Nordic language detected with low confidence
                    logger.info("Retrying with forced English due to suspicious language detection: %s (conf: %.2f)", 
                               detected_language, confidence)
                    segments_en, info_en = self.model.transcribe(
                        audio_file,
                        language='en',
                        beam_size=5,
                        best_of=5,
                        temperature=0.0
                    )
                    transcribed_text_en = " ".join([segment.text for segment in segments_en])
                    
                    # Use English version if it produces better text
                    if len(transcribed_text_en.strip()) > len(transcribed_text.strip()) or '?' not in transcribed_text_en:
                        transcribed_text = transcribed_text_en
                        detected_language = 'en'
                        confidence = max(confidence, 0.7)  # Boost confidence for forced English
                        logger.info("Using forced English transcription")
                
                # Safely handle Unicode characters for logging
                safe_text = transcribed_text[:50].encode('ascii', 'replace').decode('ascii')
                logger.info("Transcription completed: '%s' (lang: %s, conf: %.2f)", 
                           safe_text, detected_language, confidence)
                
                return transcribed_text.strip(), detected_language, confidence
                
            elif self.whisper_model is not None:
                # Use OpenAI Whisper
                result = self.whisper_model.transcribe(
                    audio_file,
                    language=language,
                    fp16=False
                )
                
                transcribed_text = result["text"]
                detected_language = result.get("language", "en")
                confidence = 0.8  # OpenAI Whisper doesn't provide confidence
                
                logger.info("Transcription completed: '%s' (lang: %s)", 
                           transcribed_text[:50], detected_language)
                
                return transcribed_text.strip(), detected_language, confidence
                
            else:
                logger.warning("No ASR model available, using fallback")
                return "Transcription not available", "en", 0.0
                
        except Exception as e:
            logger.error("Transcription failed: %s", e)
            return None, None, 0.0
            
    def transcribe_audio_data(self, audio_data, sample_rate=16000, language=None):
        """
        Transcribe audio data (numpy array) to text
        
        Args:
            audio_data: numpy array of audio samples
            sample_rate: Sample rate of audio
            language: Target language hint (optional)
            
        Returns:
            tuple: (transcribed_text, detected_language, confidence)
        """
        import tempfile
        import soundfile as sf
        
        # Save audio data to temporary file
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
            try:
                sf.write(temp_file.name, audio_data, sample_rate)
                return self.transcribe_file(temp_file.name, language)
            except Exception as e:
                logger.error("Failed to process audio data: %s", e)
                return None, None, 0.0
            finally:
                # Cleanup
                try:
                    os.unlink(temp_file.name)
                except:
                    pass