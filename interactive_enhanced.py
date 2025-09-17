#!/usr/bin/env python3
"""
Interactive Translation with Sensitivity Settings
Allows runtime adjustment of VAD sensitivity for different environments
"""

import sys
import os
sys.path.append('src')

from interactive_manager import InteractiveTranslationManager, TranslationMode
from pipeline import TranslationPipeline

def print_sensitivity_help():
    """Print sensitivity adjustment help"""
    print("\n" + "="*70)
    print("  VAD SENSITIVITY SETTINGS")
    print("="*70)
    print()
    print("SENSITIVITY LEVELS:")
    print("  1. VERY_LOW    - Only very clear, loud speech")
    print("  2. LOW         - Clear speech, minimal background noise")
    print("  3. MEDIUM      - Balanced (default)")
    print("  4. HIGH        - More sensitive, some background tolerance")
    print("  5. VERY_HIGH   - Maximum sensitivity, may pick up noise")
    print()
    print("ENVIRONMENT RECOMMENDATIONS:")
    print("  • Quiet office/home: MEDIUM or HIGH")
    print("  • Background music: LOW or MEDIUM") 
    print("  • Noisy environment: VERY_LOW or LOW")
    print("  • Whisper/quiet speech: HIGH or VERY_HIGH")
    print()
    print("COMMANDS (during session):")
    print("  • 'sens1' to 'sens5': Change sensitivity level")
    print("  • 'status': Show current settings")
    print("  • 'help': Show this help")
    print("="*70)

def apply_sensitivity_settings(audio_processor, level):
    """Apply sensitivity settings to audio processor"""
    vad = audio_processor.vad
    
    if level == 1:  # VERY_LOW
        vad.energy_threshold = 0.08
        vad.background_energy = 0.005
        audio_processor.min_voice_duration = 1.2
        audio_processor.max_silence_duration = 1.5
        print("🔇 Applied VERY_LOW sensitivity - only clear, loud speech")
        
    elif level == 2:  # LOW
        vad.energy_threshold = 0.05
        vad.background_energy = 0.003
        audio_processor.min_voice_duration = 1.0
        audio_processor.max_silence_duration = 2.0
        print("🔉 Applied LOW sensitivity - clear speech, minimal noise")
        
    elif level == 3:  # MEDIUM (default)
        vad.energy_threshold = 0.02
        vad.background_energy = 0.002
        audio_processor.min_voice_duration = 0.8
        audio_processor.max_silence_duration = 2.0
        print("🔊 Applied MEDIUM sensitivity - balanced detection")
        
    elif level == 4:  # HIGH
        vad.energy_threshold = 0.015
        vad.background_energy = 0.001
        audio_processor.min_voice_duration = 0.6
        audio_processor.max_silence_duration = 2.5
        print("📢 Applied HIGH sensitivity - more responsive")
        
    elif level == 5:  # VERY_HIGH
        vad.energy_threshold = 0.01
        vad.background_energy = 0.0005
        audio_processor.min_voice_duration = 0.4
        audio_processor.max_silence_duration = 3.0
        print("📣 Applied VERY_HIGH sensitivity - maximum responsiveness")
        
    else:
        print("❌ Invalid sensitivity level. Use 1-5.")
        return False
        
    return True

def enhanced_interactive_mode(target_language="hi", asr_model="small"):
    """Enhanced interactive mode with sensitivity controls"""
    try:
        print("🎤 Enhanced Interactive Translation with Sensitivity Control")
        print("=" * 70)
        
        # Initialize pipeline
        pipeline = TranslationPipeline(
            target_language=target_language,
            asr_model_size=asr_model
        )
        
        # Initialize interactive manager
        manager = InteractiveTranslationManager(
            pipeline=pipeline,
            target_language=target_language
        )
        
        print(f"Target Language: {target_language}")
        print(f"ASR Model: {asr_model}")
        
        # Main control loop
        current_sensitivity = 3  # Default MEDIUM
        mode = TranslationMode.AUTOMATIC
        
        print("\\nCOMMANDS:")
        print("• [Enter] - Start translation session")
        print("• 'sens1' to 'sens5' - Set sensitivity level")
        print("• 'auto' / 'manual' - Change translation mode")
        print("• 'help' - Show sensitivity help")
        print("• 'q' - Quit")
        
        while True:
            try:
                print(f"\\n[{mode.value.upper()} MODE | SENSITIVITY: {current_sensitivity}]")
                user_input = input("Command: ").strip().lower()
                
                if user_input in ['q', 'quit', 'exit']:
                    break
                    
                elif user_input.startswith('sens'):
                    try:
                        level = int(user_input[4:])
                        if 1 <= level <= 5:
                            current_sensitivity = level
                            # Apply settings if session is running
                            if manager.is_running and hasattr(manager, 'audio_processor'):
                                apply_sensitivity_settings(manager.audio_processor, level)
                        else:
                            print("❌ Use sens1 to sens5")
                    except ValueError:
                        print("❌ Use sens1 to sens5")
                        
                elif user_input == 'auto':
                    mode = TranslationMode.AUTOMATIC
                    print("🤖 Switched to AUTOMATIC mode")
                    
                elif user_input == 'manual':
                    mode = TranslationMode.MANUAL
                    print("🎮 Switched to MANUAL mode")
                    
                elif user_input == 'help':
                    print_sensitivity_help()
                    
                elif user_input == 'status':
                    print(f"\\n📊 Current Settings:")
                    print(f"   Mode: {mode.value.upper()}")
                    print(f"   Sensitivity: {current_sensitivity}")
                    print(f"   Target Language: {target_language}")
                    
                elif user_input == '':
                    # Start session with current settings
                    print(f"\\n🚀 Starting {mode.value} session with sensitivity {current_sensitivity}...")
                    
                    if manager.start_session(mode):
                        # Apply sensitivity settings
                        if hasattr(manager, 'audio_processor'):
                            apply_sensitivity_settings(manager.audio_processor, current_sensitivity)
                            
                        print("\\nSession active! Controls:")
                        print("• Press Enter to stop")
                        print("• Use 'sens1'-'sens5' to adjust sensitivity during session")
                        
                        # Session control loop
                        while manager.is_running:
                            try:
                                session_input = input().strip().lower()
                                
                                if session_input in ['', 'stop', 'q']:
                                    manager.stop_session()
                                    break
                                    
                                elif session_input.startswith('sens'):
                                    try:
                                        level = int(session_input[4:])
                                        if 1 <= level <= 5:
                                            current_sensitivity = level
                                            if hasattr(manager, 'audio_processor'):
                                                apply_sensitivity_settings(manager.audio_processor, level)
                                    except ValueError:
                                        print("❌ Use sens1 to sens5")
                                        
                            except KeyboardInterrupt:
                                manager.stop_session()
                                break
                    else:
                        print("❌ Failed to start session. Check audio permissions.")
                        
                else:
                    print("❌ Unknown command. Type 'help' for sensitivity help or 'q' to quit.")
                    
            except KeyboardInterrupt:
                print("\\n👋 Exiting...")
                break
        
        # Cleanup
        if manager.is_running:
            manager.stop_session()
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
        
    return True

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced Interactive Translation")
    parser.add_argument('--target', default='hi', help='Target language (default: hi)')
    parser.add_argument('--asr-model', default='small', choices=['tiny', 'small', 'medium', 'large'],
                       help='ASR model size (default: small)')
    
    args = parser.parse_args()
    
    enhanced_interactive_mode(args.target, args.asr_model)

if __name__ == "__main__":
    main()