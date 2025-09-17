#!/usr/bin/env python3
"""
Main entry point for the Offline Language Translator
Production-ready, mobile-optimized speech-to-speech translation
"""
import sys
import os
import argparse
import logging

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.pipeline import TranslationPipeline
from src.interactive_manager import InteractiveTranslationManager, TranslationMode
from config.settings import config


def setup_environment():
    """Setup environment and validate dependencies"""
    try:
        # Create necessary directories
        os.makedirs("models", exist_ok=True)
        os.makedirs("output", exist_ok=True)
        os.makedirs("temp", exist_ok=True)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler('translation.log')
            ]
        )
        
        return True
        
    except (IOError, OSError) as e:
        logging.error("Failed to setup environment: %s", e)
        return False


def translate_file(args):
    """Translate audio file to target language"""
    try:
        # Initialize pipeline
        pipeline = TranslationPipeline(
            asr_model_size=config.asr.model_size,
            asr_compute_type=config.asr.compute_type,
            cache_dir=config.pipeline.cache_dir,
            target_language=args.target_language or "en",
            confidence_threshold=config.pipeline.confidence_threshold
        )
        
        # Process the file
        result = pipeline.translate_file(
            args.input_file,
            target_language=args.target_language,
            source_language=args.source_language
        )
        
        if result.get('success'):
            print("\\nTranslation Results:")
            print(f"Input: {args.input_file}")
            print(f"Target Language: {args.target_language}")
            print(f"Text: {result.get('translated_text', 'No text available')}")
            
            print("\\nConfidence Scores:")
            print(f"Overall: {result.get('confidence', 0.0):.2f}")
            
            # Save output if requested
            if args.output_file:
                if pipeline.save_output_audio(result, args.output_file):
                    print(f"Audio saved to: {args.output_file}")
                else:
                    print("Warning: Could not save output audio")
        else:
            print(f"Translation failed: {result.get('message', 'Unknown error')}")
            
    except (RuntimeError, ValueError, FileNotFoundError) as e:
        logging.error("Translation failed: %s", e)
        return False
        
    return True


def interactive_mode(args):
    """Run in interactive mode for real-time translation"""
    try:
        print("Initializing Interactive Translation System...")
        
        # Initialize pipeline
        pipeline = TranslationPipeline(
            asr_model_size=config.asr.model_size,
            asr_compute_type=config.asr.compute_type,
            cache_dir=config.pipeline.cache_dir,
            target_language=args.target_language or "en",
            confidence_threshold=config.pipeline.confidence_threshold
        )
        
        # Initialize interactive manager
        manager = InteractiveTranslationManager(
            pipeline=pipeline,
            target_language=args.target_language or "en"
        )
        
        # Determine mode
        mode = TranslationMode.AUTOMATIC
        if hasattr(args, 'mode') and args.mode == 'manual':
            mode = TranslationMode.MANUAL
        
        print("\\nStarting interactive translation...")
        print("Press Enter to begin, or 'q' to quit")
        
        while True:
            try:
                user_input = input().strip().lower()
                
                if user_input in ['q', 'quit', 'exit']:
                    break
                elif user_input == '':
                    # Start session
                    if manager.start_session(mode):
                        print("\\nSession started! Use controls shown above.")
                        print("Press Enter to stop session...")
                        
                        # Wait for session to end
                        while manager.is_running:
                            try:
                                session_input = input()
                                if session_input.strip().lower() in ['q', 'quit', 'stop']:
                                    manager.stop_session()
                                    break
                            except KeyboardInterrupt:
                                manager.stop_session()
                                break
                    else:
                        print("Failed to start session. Check audio permissions.")
                        break
                elif user_input == 'auto':
                    mode = TranslationMode.AUTOMATIC
                    print("Switched to AUTOMATIC mode")
                elif user_input == 'manual':
                    mode = TranslationMode.MANUAL
                    print("Switched to MANUAL mode")
                elif user_input == 'help':
                    print_interactive_help()
                else:
                    print("Commands: [Enter]=start, 'auto'=auto mode, 'manual'=manual mode, 'q'=quit, 'help'=help")
                    
            except KeyboardInterrupt:
                print("\\nExiting...")
                break
        
        # Ensure session is stopped
        if manager.is_running:
            manager.stop_session()
            
    except (RuntimeError, ValueError) as e:
        logging.error("Interactive mode failed: %s", e)
        return False
        
    return True


def print_interactive_help():
    """Print detailed help for interactive mode"""
    print("\\n" + "="*70)
    print("  INTERACTIVE TRANSLATION HELP")
    print("="*70)
    print()
    print("MODES:")
    print("  • AUTOMATIC: Continuous listening with voice activity detection")
    print("    - Speaks naturally, system detects start/end automatically")
    print("    - Translation happens when you stop speaking")
    print("    - Can interrupt TTS by speaking or pressing 'i'")
    print()
    print("  • MANUAL: Push-to-talk with spacebar control")
    print("    - Hold SPACEBAR to record")
    print("    - Release SPACEBAR to translate")
    print("    - More control over when recording happens")
    print()
    print("CONTROLS (during session):")
    print("  • 'i' key: Interrupt current translation/TTS")
    print("  • 'q' key: Quit session immediately")
    print("  • Voice interruption: Speak during TTS to interrupt (auto mode)")
    print()
    print("WORKFLOW:")
    print("  1. Raw audio → Noise filtering")
    print("  2. Audio → Speech-to-text (transcription)")
    print("  3. Source text → Target text (translation)")
    print("  4. Target text → Speech (TTS output)")
    print()
    print("COMMANDS (main menu):")
    print("  • [Enter]: Start translation session")
    print("  • 'auto': Switch to automatic mode")
    print("  • 'manual': Switch to manual mode")
    print("  • 'help': Show this help")
    print("  • 'q': Quit application")
    print("="*70)


def create_parser():
    """Create command line argument parser"""
    parser = argparse.ArgumentParser(
        description="Offline Language Translator - Production-ready speech-to-speech translation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py translate audio.wav --target es --output translated.wav
  python main.py interactive --target fr
  python main.py list-languages
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Translate command
    translate_parser = subparsers.add_parser('translate', help='Translate audio file')
    translate_parser.add_argument('input_file', help='Input audio file path')
    translate_parser.add_argument('--target', dest='target_language', default='en',
                                help='Target language code (default: en)')
    translate_parser.add_argument('--source', dest='source_language',
                                help='Source language code (auto-detect if not specified)')
    translate_parser.add_argument('--output', dest='output_file',
                                help='Output audio file path')
    translate_parser.add_argument('--asr-model', default='small',
                                choices=['tiny', 'small', 'medium', 'large'],
                                help='ASR model size (default: small)')
    translate_parser.add_argument('--compute-type', default='int8',
                                choices=['int8', 'int4', 'float16', 'float32'],
                                help='Compute type for models (default: int8)')
    
    # Interactive command  
    interactive_parser = subparsers.add_parser('interactive', help='Interactive translation mode')
    interactive_parser.add_argument('--target', dest='target_language', default='en',
                                   help='Target language code - what language to translate TO (source language is auto-detected from your speech). Examples: en, es, fr, hi, de (default: en)')
    interactive_parser.add_argument('--asr-model', default='small',
                                   choices=['tiny', 'small', 'medium', 'large'],
                                   help='ASR model size (default: small)')
    
    # List languages command
    subparsers.add_parser('list-languages', help='List supported languages')
    
    # Logging options
    parser.add_argument('--log-level', default='INFO',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='Logging level (default: INFO)')
    
    return parser


def list_languages():
    """List supported languages"""
    try:
        pipeline = TranslationPipeline()
        languages = pipeline.get_supported_languages()
        
        print("Supported Languages:")
        print("=" * 50)
        for lang in languages:
            print(f"  {lang}")
            
    except (RuntimeError, ValueError) as e:
        logging.error("Failed to list languages: %s", e)
        return False
        
    return True


def main():
    """Main entry point"""
    try:
        # Setup environment
        if not setup_environment():
            sys.exit(1)
            
        # Parse arguments
        parser = create_parser()
        args = parser.parse_args()
        
        # Set logging level
        logging.getLogger().setLevel(getattr(logging, args.log_level))
        
        # Route to appropriate handler
        if args.command == 'translate':
            if not translate_file(args):
                sys.exit(1)
        elif args.command == 'interactive':
            if not interactive_mode(args):
                sys.exit(1)
        elif args.command == 'list-languages':
            if not list_languages():
                sys.exit(1)
        else:
            parser.print_help()
            
    except KeyboardInterrupt:
        print("\\nInterrupted by user")
        sys.exit(1)
    except (RuntimeError, ValueError) as e:
        logging.error("Application error: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()