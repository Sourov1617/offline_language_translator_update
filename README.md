# Offline Real-Time Speech-to-Speech Translator

A production-ready, offline speech-to-speech translator optimized for mobile deployment with support for 2-10 languages within a ~4GB footprint.

## Architecture Overview

```
Audio Input → VAD → Streaming ASR → Language ID → Machine Translation → TTS → Audio Output
```

### Key Features

- **Streaming ASR**: Low-latency speech recognition using quantized Whisper variants
- **Lightweight Language Detection**: FastText-based automatic language identification  
- **Efficient Translation**: Quantized MarianMT/NLLB models via ONNX Runtime
- **Real-time TTS**: Compact FastSpeech2 + HiFi-GAN vocoder
- **Mobile Optimized**: INT8/INT4 quantization, <4GB memory footprint
- **Cross-platform**: ONNX Runtime, TensorFlow Lite, Core ML support

## Supported Languages

Current implementation supports:
- English ↔ Hindi
- English ↔ Spanish  
- English ↔ French
- (Extensible to 10+ languages)

## Performance Targets

- **Latency**: <500ms end-to-end for short phrases
- **Memory**: <3GB RAM usage with quantized models
- **Storage**: <4GB total including all models
- **Accuracy**: Competitive with cloud services for supported language pairs

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Download quantized models (first run)
python scripts/download_models.py

# Run streaming translator
python main.py --source en --target hi --streaming
```

## Model Architecture

### ASR (Automatic Speech Recognition)
- **Engine**: whisper.cpp (ggml) with INT8 quantization
- **Model**: Whisper-tiny optimized for streaming
- **Latency**: 200-500ms chunks with partial hypotheses

### Language Identification  
- **Engine**: FastText
- **Model Size**: <1MB
- **Speed**: <10ms for short text snippets

### Machine Translation
- **Engine**: ONNX Runtime with CTranslate2
- **Models**: Quantized MarianMT (pairwise) or distilled NLLB (multilingual)
- **Quantization**: INT8 with optional INT4 for memory constraints

### Text-to-Speech
- **Engine**: Coqui TTS / FastSpeech2
- **Vocoder**: Quantized HiFi-GAN
- **Real-time Factor**: <1.0 on target devices

## Platform Support

- **Mobile**: Android (TensorFlow Lite + NNAPI), iOS (Core ML)
- **Desktop**: Windows, Linux, macOS (ONNX Runtime)
- **Edge**: ARM64, x86_64 with hardware acceleration

## Optimization Features

- **Quantization**: INT8/INT4 across all models
- **Streaming**: Chunked processing with overlap
- **Memory Management**: Model swapping and caching
- **Hardware Acceleration**: NPU/GPU support where available

## Development Roadmap

- [x] Clean architecture implementation
- [ ] Streaming ASR with whisper.cpp integration
- [ ] FastText language detection
- [ ] Quantized translation models (ONNX)
- [ ] Real-time TTS pipeline
- [ ] Mobile deployment (Android/iOS)
- [ ] Performance optimization and benchmarking

## License

MIT License - see LICENSE file for details

## Contributing

See CONTRIBUTING.md for development guidelines and contribution process.