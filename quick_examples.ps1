# Quick Examples for Offline Language Translator

# Example 1: Translate a single audio file
python main.py --input "audio_input.wav" --target "hi" --output "translated_output.wav"

# Example 2: Interactive mode for multiple translations
python main.py --interactive --target "es"

# Example 3: Specify source language explicitly
python main.py --input "hindi_speech.wav" --source "hi" --target "en" --output "english_output.wav"

# Example 4: Use different ASR model sizes
python main.py --input "speech.wav" --target "fr" --asr-model "base" --output "french_output.wav"

# Example 5: List all supported languages
python main.py --list-languages

# Example 6: Enable debug logging
python main.py --input "test.wav" --target "de" --log-level "DEBUG"

# Example 7: Use quantized models for faster inference
python main.py --input "audio.wav" --target "ja" --compute-type "int8"

Write-Host "Offline Language Translator - Quick Examples"
Write-Host "================================================"
Write-Host ""

Write-Host "1. Basic file translation:"
Write-Host "python main.py --input audio.wav --target hi --output output.wav"
Write-Host ""

Write-Host "2. Interactive mode:"
Write-Host "python main.py --interactive --target es"
Write-Host ""

Write-Host "3. With source language specified:"
Write-Host "python main.py --input hindi_speech.wav --source hi --target en"
Write-Host ""

Write-Host "4. List supported languages:"
Write-Host "python main.py --list-languages"
Write-Host ""

Write-Host "5. Using different model sizes:"
Write-Host "python main.py --input speech.wav --target fr --asr-model small"
Write-Host ""

Write-Host "6. Enable debug mode:"
Write-Host "python main.py --input test.wav --target de --log-level DEBUG"
Write-Host ""

Write-Host "Note: Run setup.py first to install dependencies and download models"