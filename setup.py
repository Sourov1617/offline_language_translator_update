#!/usr/bin/env python3
"""
Setup script for the Offline Language Translator
Installs dependencies and downloads required models
"""
import os
import sys
import subprocess
import logging
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def check_python_version():
    """Check Python version compatibility"""
    if sys.version_info < (3, 8):
        logger.error("Python 3.8 or higher is required")
        return False
    logger.info(f"Python version: {sys.version}")
    return True


def install_dependencies():
    """Install required Python packages"""
    try:
        logger.info("Installing Python dependencies...")
        
        # Install basic requirements
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-U", "pip", "setuptools", "wheel"
        ])
        
        # Install requirements from file
        if os.path.exists("requirements.txt"):
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
            ])
        else:
            # Install core packages directly
            packages = [
                "torch>=2.0.0",
                "transformers>=4.30.0", 
                "onnxruntime>=1.15.0",
                "faster-whisper>=0.9.0",
                "TTS>=0.22.0",
                "librosa>=0.10.0",
                "soundfile>=0.12.0",
                "scipy>=1.10.0",
                "numpy>=1.21.0",
                "requests>=2.31.0"
            ]
            
            for package in packages:
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install", package
                ])
                
        logger.info("Dependencies installed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to install dependencies: {e}")
        return False


def create_directories():
    """Create required directories"""
    try:
        directories = [
            "models/asr",
            "models/language_detection", 
            "models/translation",
            "models/tts",
            "output",
            "logs"
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
            logger.info(f"Created directory: {directory}")
            
        return True
        
    except Exception as e:
        logger.error(f"Failed to create directories: {e}")
        return False


def download_models():
    """Download basic models for quick start"""
    try:
        logger.info("Downloading basic models...")
        
        # This would typically download FastText language detection model
        # and other required models. For now, we'll create placeholders
        
        logger.info("Models will be downloaded automatically on first use")
        return True
        
    except Exception as e:
        logger.error(f"Failed to download models: {e}")
        return False


def verify_installation():
    """Verify the installation"""
    try:
        logger.info("Verifying installation...")
        
        # Test imports
        import torch
        import transformers
        import onnxruntime
        import librosa
        import soundfile
        
        logger.info("Core dependencies verified")
        
        # Test GPU availability
        if torch.cuda.is_available():
            logger.info(f"CUDA available with {torch.cuda.device_count()} GPU(s)")
        else:
            logger.info("CUDA not available, using CPU")
            
        return True
        
    except ImportError as e:
        logger.error(f"Import verification failed: {e}")
        return False


def main():
    """Main setup function"""
    logger.info("Setting up Offline Language Translator...")
    
    # Check Python version
    if not check_python_version():
        return 1
    
    # Create directories
    if not create_directories():
        return 1
    
    # Install dependencies
    if not install_dependencies():
        return 1
    
    # Download models
    if not download_models():
        return 1
    
    # Verify installation
    if not verify_installation():
        return 1
    
    logger.info("Setup completed successfully!")
    logger.info("You can now run the translator with: python main.py --help")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())