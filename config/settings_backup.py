"""# Configuration settings for Offline Voice Translator

Configuration Module

Settings and configurations for the offline language translator# Audio settings

"""AUDIO_CONFIG = {

import os    "sample_rate": 16000,

import logging    "chunk_size": 1024,

from dataclasses import dataclass, asdict    "channels": 1,

from typing import Dict, Optional    "format": "float32",

import json    "record_seconds": 5,  # Default recording duration

}



@dataclass# ASR Model settings

class ASRConfig:ASR_CONFIG = {

    """ASR (Automatic Speech Recognition) configuration"""    "model_name": "small",  # Whisper model size - small for better multilingual accuracy

    model_size: str = "small"  # tiny, base, small, medium, large    "device": "cpu",

    device: str = "auto"       # cpu, cuda, auto    "compute_type": "int8",  # Quantization

    compute_type: str = "int8" # int8, int4, float16, float32    "beam_size": 1,

    vad_aggressiveness: int = 1 # 0-3 (3 most aggressive)    "language": None,  # Auto-detect

    sample_rate: int = 16000    "task": "transcribe",

    chunk_duration: float = 1.0}

    silence_threshold: float = 0.5

    confidence_threshold: float = 0.6# Translation Model settings

MT_CONFIG = {

    "model_cache_dir": "./models/mt",

@dataclass     "max_length": 512,

class LanguageDetectionConfig:    "num_beams": 4,

    """Language detection configuration"""    "early_stopping": True,

    model_path: Optional[str] = None    "supported_pairs": {

    confidence_threshold: float = 0.5        "en-hi": "Helsinki-NLP/opus-mt-en-hi",

    fallback_enabled: bool = True        "en-es": "Helsinki-NLP/opus-mt-en-es", 

        "en-fr": "Helsinki-NLP/opus-mt-en-fr",

        "en-de": "Helsinki-NLP/opus-mt-en-de",

@dataclass        "hi-en": "Helsinki-NLP/opus-mt-hi-en",

class TranslationConfig:        "es-en": "Helsinki-NLP/opus-mt-es-en",

    """Translation configuration"""        "fr-en": "Helsinki-NLP/opus-mt-fr-en",

    model_cache_dir: str = "./models/translation/"        "de-en": "Helsinki-NLP/opus-mt-de-en",

    use_quantization: bool = True    }

    quantization_type: str = "int8"  # int8, int4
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

    use_neural_vocoder: bool = True        "de": "tts_models/de/thorsten/tacotron2-DDC",

    fallback_to_espeak: bool = True        "hi": "tts_models/en/ljspeech/tacotron2-DDC",  # Fallback to English

    max_text_length: int = 500    }

    speed: float = 1.0}

    pitch: float = 1.0

# Pipeline settings

PIPELINE_CONFIG = {

@dataclass    "enable_streaming": False,

class PipelineConfig:    "chunk_duration": 2.0,  # seconds

    """Main pipeline configuration"""    "silence_threshold": 0.01,

    cache_dir: str = "./models/"    "min_audio_length": 0.5,  # seconds

    target_language: str = "en"}

    confidence_threshold: float = 0.5

    max_audio_duration: float = 30.0  # seconds# Output settings

    enable_streaming: bool = TrueOUTPUT_CONFIG = {

    log_level: str = "INFO"    "save_audio": True,

    log_file: str = "translation.log"    "output_dir": "./output",

    "audio_format": "wav",

    "verbose": True,

class ConfigManager:}

    """
    Configuration manager for the offline language translator
    """
    
    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize ConfigManager
        
        Args:
            config_file: Path to configuration file (JSON)
        """
        self.config_file = config_file or os.path.join(
            os.path.dirname(__file__), "..", "config", "settings.json"
        )
        
        # Default configurations
        self.asr = ASRConfig()
        self.language_detection = LanguageDetectionConfig()
        self.translation = TranslationConfig()
        self.tts = TTSConfig()
        self.pipeline = PipelineConfig()
        
        # Load from file if exists
        self.load_config()
        
        # Setup logging
        self._setup_logging()
        
    def load_config(self):
        """Load configuration from file"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                    
                # Update configurations
                if 'asr' in config_data:
                    self.asr = ASRConfig(**config_data['asr'])
                    
                if 'language_detection' in config_data:
                    self.language_detection = LanguageDetectionConfig(**config_data['language_detection'])
                    
                if 'translation' in config_data:
                    self.translation = TranslationConfig(**config_data['translation'])
                    
                if 'tts' in config_data:
                    self.tts = TTSConfig(**config_data['tts'])
                    
                if 'pipeline' in config_data:
                    self.pipeline = PipelineConfig(**config_data['pipeline'])
                    
                logging.info("Configuration loaded from %s", self.config_file)
                
            except Exception as e:
                logging.warning("Failed to load config file %s: %s", self.config_file, e)
                logging.info("Using default configuration")
        else:
            logging.info("Config file not found, using defaults")
            
    def save_config(self):
        """Save current configuration to file"""
        try:
            # Create config directory if needed
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            
            # Prepare config data
            config_data = {
                'asr': asdict(self.asr),
                'language_detection': asdict(self.language_detection),
                'translation': asdict(self.translation),
                'tts': asdict(self.tts),
                'pipeline': asdict(self.pipeline)
            }
            
            # Save to file
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
                
            logging.info("Configuration saved to %s", self.config_file)
            
        except Exception as e:
            logging.error("Failed to save config file: %s", e)
            
    def get_model_paths(self) -> Dict[str, str]:
        """Get model paths for all components"""
        base_dir = self.pipeline.cache_dir
        
        return {
            'asr': os.path.join(base_dir, 'asr'),
            'language_detection': os.path.join(base_dir, 'language_detection'),
            'translation': self.translation.model_cache_dir,
            'tts': self.tts.model_cache_dir
        }
        
    def update_asr_config(self, **kwargs):
        """Update ASR configuration"""
        for key, value in kwargs.items():
            if hasattr(self.asr, key):
                setattr(self.asr, key, value)
                
    def update_translation_config(self, **kwargs):
        """Update translation configuration"""
        for key, value in kwargs.items():
            if hasattr(self.translation, key):
                setattr(self.translation, key, value)
                
    def update_tts_config(self, **kwargs):
        """Update TTS configuration"""
        for key, value in kwargs.items():
            if hasattr(self.tts, key):
                setattr(self.tts, key, value)
                
    def update_pipeline_config(self, **kwargs):
        """Update pipeline configuration"""
        for key, value in kwargs.items():
            if hasattr(self.pipeline, key):
                setattr(self.pipeline, key, value)
                
        # Update logging if log level changed
        if 'log_level' in kwargs:
            self._setup_logging()
            
    def _setup_logging(self):
        """Setup logging configuration"""
        log_level = getattr(logging, self.pipeline.log_level.upper(), logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Setup root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        
        # Clear existing handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
            
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
        
        # File handler
        if self.pipeline.log_file:
            try:
                file_handler = logging.FileHandler(self.pipeline.log_file)
                file_handler.setLevel(log_level)
                file_handler.setFormatter(formatter)
                root_logger.addHandler(file_handler)
            except Exception as e:
                logging.warning("Failed to setup file logging: %s", e)
                
    def get_device_config(self) -> Dict[str, str]:
        """Get optimal device configuration based on system"""
        import torch
        
        config = {
            'asr_device': 'cpu',
            'translation_device': 'cpu',
            'tts_device': 'cpu'
        }
        
        # Check for CUDA availability
        if torch.cuda.is_available():
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1e9  # GB
            
            # Use GPU for larger models if enough memory
            if gpu_memory > 4:
                config['asr_device'] = 'cuda'
                config['translation_device'] = 'cuda'
                config['tts_device'] = 'cuda'
            elif gpu_memory > 2:
                # Use GPU selectively
                config['asr_device'] = 'cuda'
                
        # Override with user settings
        if self.asr.device != 'auto':
            config['asr_device'] = self.asr.device
            
        return config
        
    def validate_config(self) -> bool:
        """Validate current configuration"""
        try:
            # Check model sizes
            valid_asr_sizes = ['tiny', 'base', 'small', 'medium', 'large']
            if self.asr.model_size not in valid_asr_sizes:
                logging.error("Invalid ASR model size: %s", self.asr.model_size)
                return False
                
            # Check compute types
            valid_compute_types = ['int8', 'int4', 'float16', 'float32']
            if self.asr.compute_type not in valid_compute_types:
                logging.error("Invalid ASR compute type: %s", self.asr.compute_type)
                return False
                
            # Check directories
            for path in self.get_model_paths().values():
                try:
                    os.makedirs(path, exist_ok=True)
                except Exception as e:
                    logging.error("Cannot create model directory %s: %s", path, e)
                    return False
                    
            # Check thresholds
            if not (0.0 <= self.pipeline.confidence_threshold <= 1.0):
                logging.error("Invalid confidence threshold: %s", self.pipeline.confidence_threshold)
                return False
                
            logging.info("Configuration validation passed")
            return True
            
        except Exception as e:
            logging.error("Configuration validation failed: %s", e)
            return False


# Global configuration instance
config = ConfigManager()