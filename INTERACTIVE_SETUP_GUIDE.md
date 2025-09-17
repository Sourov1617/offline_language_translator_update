# 🎤 Interactive Translation Setup & Usage Guide

## 🚀 Quick Setup Instructions

### 1. **Environment Setup**
```bash
# Navigate to project directory
cd C:\Users\KIIT\Desktop\Projects\offline_language_translator\offline_language_translator

# Activate virtual environment (if not already active)
.\.venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt
```

### 2. **Verify Installation**
```bash
# Test main application
python main.py --help

# Test interactive mode
python main.py interactive --help
```

---

## 🎯 Interactive Translation Modes

### **🤖 Automatic Mode (Recommended)**
- **Continuous listening** with voice activity detection
- **Natural conversation flow** - just speak normally
- **Automatic start/stop** detection
- **Smart interruption** handling

### **🎮 Manual Mode**
- **Push-to-talk** with spacebar control
- **Precise timing** control
- **Manual recording** trigger
- **Better for noisy environments**

---

## 🎮 How to Run Interactive Translation

### **Basic Usage:**
```bash
# Start interactive mode in English (default)
python main.py interactive

# Start with specific target language
python main.py interactive --target es    # Spanish
python main.py interactive --target fr    # French
python main.py interactive --target hi    # Hindi
python main.py interactive --target de    # German

# Use different ASR model size
python main.py interactive --target es --asr-model small  # Faster
python main.py interactive --target es --asr-model large  # More accurate
```

### **Step-by-Step Interactive Flow:**

1. **Launch the application:**
   ```bash
   python main.py interactive --target es
   ```

2. **Main Menu Controls:**
   - Press `Enter` → Start translation session
   - Type `auto` → Switch to automatic mode
   - Type `manual` → Switch to manual mode
   - Type `help` → Show detailed help
   - Type `q` → Quit application

3. **During Translation Session:**

   **For AUTOMATIC Mode:**
   - 🗣️ **Just speak naturally** into microphone
   - 🛑 **System detects** when you start/stop talking
   - 🔄 **Translation happens** automatically when you finish
   - 🔊 **TTS plays** the translated audio
   - 🚫 **Interrupt TTS** by speaking or pressing `i`

   **For MANUAL Mode:**
   - 🎤 **Hold SPACEBAR** to start recording
   - 🗣️ **Speak while holding** spacebar
   - 🔓 **Release SPACEBAR** to stop and translate
   - 🔊 **Translation plays** automatically

4. **Session Controls:**
   - Press `i` → Interrupt current translation/TTS
   - Press `q` → Quit session immediately
   - **Voice interruption:** Speak during TTS to interrupt (auto mode)

---

## 🎛️ Advanced Configuration

### **ASR Model Sizes:**
- `tiny` - Fastest, less accurate (~39 MB)
- `small` - Balanced speed/accuracy (~244 MB) [Default]
- `medium` - Better accuracy (~769 MB)
- `large` - Best accuracy (~1550 MB)

### **Supported Languages:**
```bash
# See all supported languages
python main.py list-languages
```

**Common language codes:**
- `en` - English
- `es` - Spanish  
- `fr` - French
- `de` - German
- `hi` - Hindi
- `zh` - Chinese
- `ja` - Japanese
- `ko` - Korean
- `ar` - Arabic
- `ru` - Russian

---

## 🔧 Troubleshooting

### **Common Issues:**

**1. "Unable to import" errors:**
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

**2. Microphone not detected:**
- Check Windows microphone permissions
- Ensure microphone is set as default recording device
- Run as administrator if needed

**3. Audio playback issues:**
- Check Windows audio output settings
- Ensure speakers/headphones are working
- Try different TTS engines in settings

**4. Poor voice detection:**
- Use manual mode in noisy environments
- Adjust microphone levels in Windows
- Speak closer to microphone

**5. Translation accuracy:**
- Use larger ASR models (medium/large)
- Speak clearly and at moderate pace
- Ensure good audio quality

### **Advanced Debugging:**
```bash
# Run with debug logging
python main.py interactive --target es --log-level DEBUG

# Test individual components
python -c "from src.realtime_audio import RealTimeAudioProcessor; print('Audio: OK')"
python -c "from src.interactive_manager import InteractiveTranslationManager; print('Manager: OK')"
python -c "from src.pipeline import TranslationPipeline; print('Pipeline: OK')"
```

---

## 📋 Translation Workflow

```
🎤 Raw Audio Input
    ↓
🔧 Noise Filtering & VAD
    ↓  
📝 Speech-to-Text (Whisper)
    ↓
🌐 Language Detection
    ↓
🔄 Translation (MarianMT/NLLB)
    ↓
🔊 Text-to-Speech (pyttsx3)
    ↓
🎧 Audio Output
```

---

## 🚀 Performance Tips

1. **First run:** Models will download automatically (may take time)
2. **Faster startup:** Use `tiny` or `small` ASR models
3. **Better accuracy:** Use `medium` or `large` ASR models
4. **Stable connection:** Ensure internet for initial model downloads
5. **Audio quality:** Use good microphone for better recognition

---

## 🎉 Example Session

```bash
C:\...\offline_language_translator> python main.py interactive --target es

Initializing Interactive Translation System...
Loading ASR model: small
Loading translation model: en->es
Loading TTS system...

Starting interactive translation...
Press Enter to begin, or 'q' to quit

[Press Enter]

======================================================================
  INTERACTIVE TRANSLATION SESSION ACTIVE
======================================================================
Mode: AUTOMATIC (continuous listening with VAD)
Target Language: Spanish (es)
ASR Model: small

CONTROLS:
  • Speak naturally - system detects start/stop automatically
  • Press 'i' to interrupt translation/TTS
  • Press 'q' to quit session
  • Voice interruption: speak during TTS to interrupt
======================================================================

[User speaks: "Hello, how are you today?"]

🎤 Voice detected, processing...
📝 Transcription: "Hello, how are you today?"
🔄 Translation: "Hola, ¿cómo estás hoy?"
🔊 Playing translated audio...

[User can interrupt by speaking or continue conversation]
```

---

## 📞 Support

If you encounter issues:
1. Check this troubleshooting guide
2. Verify all dependencies are installed
3. Try different ASR model sizes
4. Check Windows audio permissions
5. Run with debug logging for detailed output

Happy translating! 🌍✨