"""
Language Detection Module
Lightweight language identification using FastText and langdetect fallback
"""
import logging
import os
import requests
from typing import Optional, Tuple
try:
    import fasttext
except ImportError:
    fasttext = None

try:
    from langdetect import detect, detect_langs
    from langdetect.lang_detect_exception import LangDetectException
except ImportError:
    detect = None
    detect_langs = None
    LangDetectException = Exception

logger = logging.getLogger(__name__)


class LanguageDetector:
    """
    Fast language detection using FastText
    Optimized for mobile deployment with compact models
    """
    
    def __init__(self, model_path: Optional[str] = None, threshold: float = 0.5):
        """
        Initialize LanguageDetector
        
        Args:
            model_path: Path to FastText language detection model
            threshold: Minimum confidence threshold for language detection
        """
        self.threshold = threshold
        self.model_path = model_path or "./models/language_detection/lid.176.bin"
        self.model = None
        
        # Language code mapping (FastText -> ISO 639-1)
        self.language_mapping = {
            "__label__en": "en",
            "__label__es": "es", 
            "__label__fr": "fr",
            "__label__de": "de",
            "__label__it": "it",
            "__label__pt": "pt",
            "__label__ru": "ru",
            "__label__ja": "ja",
            "__label__ko": "ko",
            "__label__zh": "zh",
            "__label__ar": "ar",
            "__label__hi": "hi",
            "__label__bn": "bn",
            "__label__ur": "ur",
            "__label__ta": "ta",
            "__label__te": "te",
            "__label__ml": "ml",
            "__label__kn": "kn",
            "__label__gu": "gu",
            "__label__pa": "pa",
            "__label__mr": "mr",
            "__label__ne": "ne",
            "__label__si": "si",
            "__label__my": "my",
            "__label__th": "th",
            "__label__vi": "vi",
            "__label__id": "id",
            "__label__ms": "ms",
            "__label__tl": "tl",
            "__label__sw": "sw",
            "__label__am": "am",
            "__label__ha": "ha",
            "__label__yo": "yo",
            "__label__ig": "ig",
        }
        
        self._load_model()
        
    def _download_model(self):
        """Download FastText language detection model if not present"""
        try:
            os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
            
            if not os.path.exists(self.model_path):
                logger.info("Downloading FastText language detection model...")
                url = "https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin"
                
                response = requests.get(url, stream=True, timeout=30)
                response.raise_for_status()
                
                with open(self.model_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                        
                logger.info("FastText model downloaded successfully")
                
        except Exception as e:
            logger.error("Failed to download FastText model: %s", e)
            raise
            
    def _load_model(self):
        """Load FastText language detection model"""
        try:
            if fasttext is None:
                logger.warning("FastText not available, using fallback detection")
                self.model = None
                return
                
            # Download model if needed
            if not os.path.exists(self.model_path):
                self._download_model()
                
            logger.info("Loading FastText language detection model from %s", self.model_path)
            self.model = fasttext.load_model(self.model_path)
            logger.info("FastText model loaded successfully")
            
        except (IOError, OSError, ValueError) as e:
            logger.error("Failed to load FastText model: %s", e)
            # Use fallback detection if FastText fails
            self.model = None
            
    def detect_language(self, text: str) -> Tuple[str, float]:
        """
        Detect language of input text
        
        Args:
            text: Input text for language detection
            
        Returns:
            Tuple of (language_code, confidence)
        """
        if not text or not text.strip():
            return "unknown", 0.0
            
        try:
            if self.model is None:
                return self._fallback_detection(text)
                
            # Preprocess text
            cleaned_text = self._preprocess_text(text)
            
            if not cleaned_text:
                return "unknown", 0.0
                
            # Predict language
            predictions = self.model.predict(cleaned_text, k=1)
            
            if predictions and len(predictions[0]) > 0:
                fasttext_label = predictions[0][0]
                confidence = float(predictions[1][0])
                
                # Map to standard language code
                language_code = self.language_mapping.get(fasttext_label, "unknown")
                
                # Apply confidence threshold
                if confidence < self.threshold:
                    language_code = "unknown"
                    confidence = 0.0
                    
                return language_code, confidence
            else:
                return "unknown", 0.0
                
        except (AttributeError, ValueError, RuntimeError) as e:
            logger.warning("Language detection failed: %s", e)
            return self._fallback_detection(text)
            
    def _preprocess_text(self, text: str) -> str:
        """
        Preprocess text for language detection
        
        Args:
            text: Input text
            
        Returns:
            Cleaned text
        """
        # Remove extra whitespace and normalize
        cleaned = " ".join(text.strip().split())
        
        # Remove URLs, email addresses, and special patterns
        import re
        cleaned = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', cleaned)
        cleaned = re.sub(r'\S+@\S+', '', cleaned)
        cleaned = re.sub(r'[^\w\s]', ' ', cleaned)
        
        return cleaned.strip()
        
    def _fallback_detection(self, text: str) -> Tuple[str, float]:
        """
        Fallback language detection using langdetect and simple heuristics
        
        Args:
            text: Input text
            
        Returns:
            Tuple of (language_code, confidence)
        """
        # Try langdetect first if available
        if detect and detect_langs:
            try:
                lang_probs = detect_langs(text)
                if lang_probs:
                    best_lang = lang_probs[0]
                    return best_lang.lang, best_lang.prob
            except (LangDetectException, ValueError, RuntimeError):
                logger.debug("Langdetect failed, using character-based detection")
        
        # Simple character-based detection as final fallback
        import re
        
        # Hindi/Devanagari detection
        if re.search(r'[\u0900-\u097F]', text):
            return "hi", 0.8
            
        # Arabic detection
        if re.search(r'[\u0600-\u06FF]', text):
            return "ar", 0.8
            
        # Chinese detection
        if re.search(r'[\u4e00-\u9fff]', text):
            return "zh", 0.8
            
        # Japanese detection (Hiragana/Katakana)
        if re.search(r'[\u3040-\u309F\u30A0-\u30FF]', text):
            return "ja", 0.8
            
        # Korean detection
        if re.search(r'[\uAC00-\uD7AF]', text):
            return "ko", 0.8
            
        # Russian/Cyrillic detection
        if re.search(r'[\u0400-\u04FF]', text):
            return "ru", 0.8
            
        # Default to English for Latin script
        if re.search(r'[a-zA-Z]', text):
            return "en", 0.6
            
        return "unknown", 0.0
        
    def get_supported_languages(self) -> list:
        """
        Get list of supported language codes
        
        Returns:
            List of supported language codes
        """
        return list(set(self.language_mapping.values()))