"""
Offline Language Translator
Production-ready, mobile-optimized speech-to-speech translation pipeline
"""

__version__ = "2.0.0"
__author__ = "Offline Language Translator Team"

from src.asr import StreamingASR
from src.language_detection import LanguageDetector
from src.translation import QuantizedTranslator
from src.tts import CompactTTS
from src.pipeline import TranslationPipeline

__all__ = [
    "StreamingASR",
    "LanguageDetector", 
    "QuantizedTranslator",
    "CompactTTS",
    "TranslationPipeline"
]