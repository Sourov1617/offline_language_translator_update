"""
Translation Module
Quantized machine translation using MarianMT/NLLB via ONNX Runtime
"""
import logging
import os
from typing import Optional, Dict, List, Tuple
import numpy as np

try:
    import onnxruntime as ort
except ImportError:
    ort = None

try:
    from transformers import AutoTokenizer
except ImportError:
    AutoTokenizer = None

logger = logging.getLogger(__name__)


class QuantizedTranslator:
    """
    Efficient machine translation using quantized ONNX models
    Optimized for mobile deployment with INT8/INT4 quantization
    """
    
    def __init__(self, model_cache_dir: str = "./models/translation/"):
        """
        Initialize QuantizedTranslator
        
        Args:
            model_cache_dir: Directory to cache translation models
        """
        self.model_cache_dir = model_cache_dir
        self.loaded_models = {}  # Cache for loaded models
        self.tokenizers = {}     # Cache for tokenizers
        
        # Check for required dependencies
        if ort is None:
            logger.warning("ONNX Runtime not available, using fallback translation")
        if AutoTokenizer is None:
            logger.warning("Transformers not available, translation may be limited")
        
        # Ensure model directory exists
        os.makedirs(model_cache_dir, exist_ok=True)
        
        # Supported language pairs and their model paths
        self.model_configs = {
            "en-es": {
                "model_name": "Helsinki-NLP/opus-mt-en-es",
                "onnx_path": "opus-mt-en-es-quantized.onnx",
                "max_length": 512
            },
            "en-fr": {
                "model_name": "Helsinki-NLP/opus-mt-en-fr", 
                "onnx_path": "opus-mt-en-fr-quantized.onnx",
                "max_length": 512
            },
            "en-de": {
                "model_name": "Helsinki-NLP/opus-mt-en-de",
                "onnx_path": "opus-mt-en-de-quantized.onnx", 
                "max_length": 512
            },
            "en-hi": {
                "model_name": "Helsinki-NLP/opus-mt-en-hi",
                "onnx_path": "opus-mt-en-hi-quantized.onnx",
                "max_length": 512
            },
            "hi-en": {
                "model_name": "Helsinki-NLP/opus-mt-hi-en",
                "onnx_path": "opus-mt-hi-en-quantized.onnx", 
                "max_length": 512
            },
            "es-en": {
                "model_name": "Helsinki-NLP/opus-mt-es-en",
                "onnx_path": "opus-mt-es-en-quantized.onnx",
                "max_length": 512
            },
            "fr-en": {
                "model_name": "Helsinki-NLP/opus-mt-fr-en",
                "onnx_path": "opus-mt-fr-en-quantized.onnx",
                "max_length": 512
            }
        }
        
        # NLLB model for better quality (larger but more accurate)
        self.nllb_config = {
            "model_name": "facebook/nllb-200-distilled-600M",
            "onnx_path": "nllb-200-distilled-quantized.onnx",
            "max_length": 1024
        }
        
        # Initialize ONNX Runtime session options if available
        if ort is not None:
            self.session_options = ort.SessionOptions()
            self.session_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            self.session_options.intra_op_num_threads = 2  # Optimize for mobile
        else:
            self.session_options = None
        
        os.makedirs(self.model_cache_dir, exist_ok=True)
        
    def _get_language_pair_key(self, source_lang: str, target_lang: str) -> str:
        """Generate key for language pair"""
        return f"{source_lang}-{target_lang}"
        
    def _download_onnx_model(self, model_config: Dict) -> str:
        """
        Download or convert model to ONNX format
        
        Args:
            model_config: Model configuration dictionary
            
        Returns:
            Path to ONNX model file
        """
        onnx_path = os.path.join(self.model_cache_dir, model_config["onnx_path"])
        
        if os.path.exists(onnx_path):
            return onnx_path
            
        try:
            logger.info("Converting model to ONNX format...")
            
            # For now, use pre-converted models from Hugging Face Hub
            # In production, implement model conversion pipeline
            
            # Placeholder for ONNX model download/conversion
            # This would typically involve:
            # 1. Loading the PyTorch model
            # 2. Converting to ONNX with quantization
            # 3. Optimizing for inference
            
            # For demo, create a placeholder
            logger.warning("ONNX model conversion not implemented - using fallback")
            return None
            
        except (IOError, OSError, RuntimeError, ValueError) as e:
            logger.error("Failed to download/convert ONNX model: %s", e)
            return None
            
    def _load_model(self, source_lang: str, target_lang: str) -> Tuple[Optional[object], Optional[object]]:
        """
        Load translation model for language pair
        
        Args:
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            Tuple of (ONNX session, tokenizer)
        """
        pair_key = self._get_language_pair_key(source_lang, target_lang)
        
        # Check cache first
        if pair_key in self.loaded_models:
            return self.loaded_models[pair_key], self.tokenizers[pair_key]
            
        # Get model config
        model_config = self.model_configs.get(pair_key)
        if not model_config:
            logger.warning("No model available for language pair: %s", pair_key)
            return None, None
            
        try:
            # Load tokenizer
            tokenizer = AutoTokenizer.from_pretrained(
                model_config["model_name"],
                cache_dir=self.model_cache_dir
            )
            
            # Try to load ONNX model
            onnx_path = self._download_onnx_model(model_config)
            
            if onnx_path and os.path.exists(onnx_path):
                # Load ONNX model
                providers = ['CPUExecutionProvider']  # Mobile-optimized
                session = ort.InferenceSession(onnx_path, providers=providers, sess_options=self.session_options)
                
                # Cache models
                self.loaded_models[pair_key] = session
                self.tokenizers[pair_key] = tokenizer
                
                logger.info("Loaded ONNX model for %s", pair_key)
                return session, tokenizer
            else:
                # Fallback to PyTorch model (for development)
                logger.warning("Using PyTorch fallback for %s", pair_key)
                return None, tokenizer
                
        except (IOError, OSError, RuntimeError, ValueError) as e:
            logger.error("Failed to load model for %s: %s", pair_key, e)
            return None, None
            
    def translate(
        self, 
        text: str, 
        source_lang: str, 
        target_lang: str,
        use_fallback: bool = True
    ) -> Tuple[str, float]:
        """
        Translate text from source to target language
        
        Args:
            text: Input text to translate
            source_lang: Source language code (ISO 639-1)
            target_lang: Target language code (ISO 639-1)
            use_fallback: Whether to use fallback translation methods
            
        Returns:
            Tuple of (translated_text, confidence)
        """
        if not text or not text.strip():
            return "", 0.0
            
        # Normalize language codes
        source_lang = source_lang.lower()
        target_lang = target_lang.lower()
        
        # Skip translation if same language
        if source_lang == target_lang:
            return text, 1.0
            
        try:
            # Load model for language pair
            model_session, tokenizer = self._load_model(source_lang, target_lang)
            
            if model_session is None or tokenizer is None:
                # Try PyTorch fallback with the tokenizer if available
                if tokenizer is not None:
                    try:
                        return self._pytorch_translate(text, source_lang, target_lang, tokenizer)
                    except Exception as e:
                        logger.error("PyTorch translation failed: %s", e)
                
                if use_fallback:
                    return self._fallback_translate(text, source_lang, target_lang)
                else:
                    return text, 0.0
                    
            # Preprocess text
            processed_text = self._preprocess_text(text)
            
            # Tokenize input
            pair_key = self._get_language_pair_key(source_lang, target_lang)
            max_length = self.model_configs[pair_key]["max_length"]
            
            inputs = tokenizer(
                processed_text,
                return_tensors="np",
                padding=True,
                truncation=True,
                max_length=max_length
            )
            
            # Run ONNX inference
            input_ids = inputs["input_ids"].astype(np.int64)
            attention_mask = inputs["attention_mask"].astype(np.int64)
            
            ort_inputs = {
                "input_ids": input_ids,
                "attention_mask": attention_mask
            }
            
            outputs = model_session.run(None, ort_inputs)
            predicted_ids = outputs[0]
            
            # Decode output
            translated_text = tokenizer.decode(predicted_ids[0], skip_special_tokens=True)
            
            # Simple confidence estimation (placeholder)
            confidence = 0.85  # In practice, use model confidence scores
            
            return translated_text.strip(), confidence
            
        except (RuntimeError, ValueError, KeyError) as e:
            logger.error("Translation failed for %s->%s: %s", source_lang, target_lang, e)
            if use_fallback:
                return self._fallback_translate(text, source_lang, target_lang)
            return text, 0.0
            
    def _pytorch_translate(self, text: str, source_lang: str, target_lang: str, tokenizer) -> Tuple[str, float]:
        """
        Translate using PyTorch model (fallback)
        
        Args:
            text: Input text
            source_lang: Source language
            target_lang: Target language  
            tokenizer: Loaded tokenizer
            
        Returns:
            Tuple of (translated_text, confidence)
        """
        try:
            from transformers import MarianMTModel
            import torch
            
            # Get model config
            pair_key = self._get_language_pair_key(source_lang, target_lang)
            model_config = self.model_configs.get(pair_key)
            
            if not model_config:
                return text, 0.0
                
            # Load PyTorch model
            model = MarianMTModel.from_pretrained(
                model_config["model_name"],
                cache_dir=self.model_cache_dir
            )
            
            # Preprocess text
            processed_text = self._preprocess_text(text)
            
            # Tokenize
            inputs = tokenizer(processed_text, return_tensors="pt", padding=True, truncation=True)
            
            # Generate translation
            with torch.no_grad():
                outputs = model.generate(**inputs, max_length=150, num_beams=4)
                
            # Decode
            translated = tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            # Safely handle Unicode characters for logging
            safe_source = text[:50].encode('ascii', 'replace').decode('ascii')
            safe_translation = translated[:50].encode('ascii', 'replace').decode('ascii')
            logger.info("PyTorch translation successful: %s -> %s", safe_source, safe_translation)
            return translated, 0.8  # Good confidence for PyTorch model
            
        except Exception as e:
            logger.error("PyTorch translation failed: %s", e)
            return text, 0.1
            
    def _preprocess_text(self, text: str) -> str:
        """
        Preprocess text for translation
        
        Args:
            text: Input text
            
        Returns:
            Preprocessed text
        """
        # Basic text cleaning
        text = text.strip()
        
        # Remove excessive whitespace
        import re
        text = re.sub(r'\s+', ' ', text)
        
        # Handle common punctuation
        text = text.replace('...', '.')
        text = text.replace('!!', '!')
        text = text.replace('??', '?')
        
        return text
        
    def _fallback_translate(self, text: str, source_lang: str, target_lang: str) -> Tuple[str, float]:
        """
        Fallback translation using simple rules or external services
        
        Args:
            text: Input text
            source_lang: Source language
            target_lang: Target language
            
        Returns:
            Tuple of (translated_text, confidence)
        """
        # Simple rule-based translations for common phrases
        common_translations = {
            ("en", "hi"): {
                "hello": "नमस्ते",
                "goodbye": "अलविदा", 
                "thank you": "धन्यवाद",
                "yes": "हाँ",
                "no": "नहीं"
            },
            ("hi", "en"): {
                "नमस्ते": "hello",
                "अलविदा": "goodbye",
                "धन्यवाद": "thank you", 
                "हाँ": "yes",
                "नहीं": "no"
            }
        }
        
        pair_translations = common_translations.get((source_lang, target_lang), {})
        text_lower = text.lower().strip()
        
        if text_lower in pair_translations:
            return pair_translations[text_lower], 0.6
            
        # Return original text with low confidence
        logger.warning("No fallback translation available for %s->%s", source_lang, target_lang)
        return text, 0.1
        
    def get_supported_pairs(self) -> List[Tuple[str, str]]:
        """
        Get list of supported language pairs
        
        Returns:
            List of (source_lang, target_lang) tuples
        """
        pairs = []
        for pair_key in self.model_configs.keys():
            source, target = pair_key.split('-')
            pairs.append((source, target))
        return pairs
        
    def is_pair_supported(self, source_lang: str, target_lang: str) -> bool:
        """
        Check if language pair is supported
        
        Args:
            source_lang: Source language code
            target_lang: Target language code
            
        Returns:
            True if supported, False otherwise
        """
        pair_key = self._get_language_pair_key(source_lang, target_lang)
        return pair_key in self.model_configs