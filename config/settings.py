"""
Configuration settings for offline language translator
"""
import os
from dataclasses import dataclass, field

# Base paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS_DIR = os.path.join(BASE_DIR, "models")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# Audio Configuration
AUDIO_CONFIG = {
    "sample_rate": 16000,
    "channels": 1,
    "chunk_size": 1024,
    "format": "int16",
    "device_index": None,
    "vad_aggressiveness": 2,
    "silence_threshold": 0.5,
    "min_silence_duration": 0.5,
    "max_recording_duration": 30.0
}

# ASR Model settings
ASR_CONFIG = {
    "model_size": "small",
    "device": "auto",
    "compute_type": "int8",
    "beam_size": 1,
    "language": None,
    "task": "transcribe",
    "vad_filter": True,
    "initial_prompt": None
}

@dataclass
class ASRConfig:
    """ASR configuration"""
    model_size: str = "small"
    device: str = "auto"
    compute_type: str = "int8"
    vad_aggressiveness: int = 1
    sample_rate: int = 16000
    beam_size: int = 1
    silence_threshold: float = 0.5

# Machine Translation settings
MT_CONFIG = {
    "model_cache_dir": "./models/mt",
    "max_length": 512,
    "num_beams": 4,
    "early_stopping": True,
    "use_onnx": True,
    "quantization": "int8",
    "supported_pairs": [
        ("en", "es"), ("en", "fr"), ("en", "hi"),
        ("es", "en"), ("fr", "en"), ("hi", "en")
    ]
}

@dataclass
class TranslationConfig:
    """Translation configuration"""
    model_cache_dir: str = "./models/mt/"
    use_onnx: bool = True
    quantization_type: str = "int8"
    fallback_enabled: bool = True
    confidence_threshold: float = 0.4
    max_text_length: int = 512

# TTS Model settings
TTS_CONFIG = {
    "model_cache_dir": "./models/tts",
    "default_model": "tts_models/en/ljspeech/tacotron2-DDC",
    "vocoder_model": "vocoder_models/en/ljspeech/hifigan_v2",
    "language_models": {
        "en": "tts_models/en/ljspeech/tacotron2-DDC",
        "es": "tts_models/es/mai/tacotron2-DDC",
        "fr": "tts_models/fr/mai/tacotron2-DDC",
        "hi": "tts_models/hi/male/tacotron2-DDC"
    },
    "sample_rate": 22050,
    "fallback_voice": "pyttsx3"
}

@dataclass
class TTSConfig:
    """Text-to-Speech configuration"""
    model_cache_dir: str = "./models/tts/"
    sample_rate: int = 22050
    use_neural: bool = True
    fallback_enabled: bool = True
    voice_speed: float = 1.0
    voice_volume: float = 0.9

# Language Detection settings
LANG_DETECT_CONFIG = {
    "model_path": "./models/lang_detect/lid.176.bin",
    "confidence_threshold": 0.7,
    "fallback_enabled": True,
    "supported_languages": [
        "en", "es", "fr", "de", "it", "pt", "ru", "zh", "ja", "ko", "hi", "ar"
    ]
}

@dataclass  
class LanguageDetectionConfig:
    """Language detection configuration"""
    model_path: str = "./models/lang_detect/lid.176.bin"
    confidence_threshold: float = 0.7
    fallback_enabled: bool = True

# Pipeline settings
PIPELINE_CONFIG = {
    "cache_dir": "./models/",
    "temp_dir": "./temp/",
    "max_workers": 2,
    "timeout": 30,
    "retry_attempts": 3,
    "confidence_threshold": 0.6
}

@dataclass
class PipelineConfig:
    """Pipeline configuration"""
    cache_dir: str = "./models/"
    temp_dir: str = "./temp/"
    max_workers: int = 2
    timeout: int = 30
    confidence_threshold: float = 0.6

# Model URLs for downloading
MODEL_URLS = {
    "fasttext_lid": "https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin",
    "whisper_small": "https://huggingface.co/openai/whisper-small",
    "mt_en_es": "https://huggingface.co/Helsinki-NLP/opus-mt-en-es",
    "mt_en_fr": "https://huggingface.co/Helsinki-NLP/opus-mt-en-fr",
    "mt_en_hi": "https://huggingface.co/Helsinki-NLP/opus-mt-en-hi"
}

# Logging configuration
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        },
    },
    "handlers": {
        "default": {
            "level": "INFO",
            "formatter": "standard",
            "class": "logging.StreamHandler",
        },
        "file": {
            "level": "DEBUG",
            "formatter": "standard",
            "class": "logging.FileHandler",
            "filename": "translation.log",
            "mode": "a",
        },
    },
    "loggers": {
        "": {
            "handlers": ["default", "file"],
            "level": "INFO",
            "propagate": False
        }
    }
}

@dataclass
class Config:
    """Main configuration class"""
    asr: ASRConfig = field(default_factory=ASRConfig)
    translation: TranslationConfig = field(default_factory=TranslationConfig)
    tts: TTSConfig = field(default_factory=TTSConfig)
    language_detection: LanguageDetectionConfig = field(default_factory=LanguageDetectionConfig)
    pipeline: PipelineConfig = field(default_factory=PipelineConfig)

class ConfigManager:
    """Configuration manager"""
    def __init__(self):
        self.config = Config()
        
    def get_asr_config(self) -> ASRConfig:
        return self.config.asr
        
    def get_translation_config(self) -> TranslationConfig:
        return self.config.translation
        
    def get_tts_config(self) -> TTSConfig:
        return self.config.tts
        
    def get_language_detection_config(self) -> LanguageDetectionConfig:
        return self.config.language_detection
        
    def get_pipeline_config(self) -> PipelineConfig:
        return self.config.pipeline

# Global configuration instance
config = ConfigManager().config