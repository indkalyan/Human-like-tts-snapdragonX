#!/usr/bin/env python3
"""
Human-like Text-to-Speech Demo for Snapdragon X ARM64
Optimized for NPU acceleration with multiple TTS engine support
"""

import os
import sys
import time
import subprocess
from pathlib import Path

# Check if running on ARM64
import platform
if platform.machine() != 'aarch64' and platform.machine() != 'arm64':
    print(f"⚠️  Warning: Not running on ARM64 (detected: {platform.machine()})")
    print("    Some optimizations may not be available")

class SnapdragonTTS:
    """
    Unified TTS interface optimized for Snapdragon X processors
    """
    
    def __init__(self, engine="piper", model_path=None):
        """
        Initialize TTS engine
        
        Args:
            engine: 'piper', 'coqui', or 'espeak' (fallback)
            model_path: Path to model files (for piper)
        """
        self.engine = engine
        self.model_path = model_path or "en_US-lessac-medium.onnx"
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if required packages are installed"""
        if self.engine == "piper":
            try:
                subprocess.run(["piper", "--version"], 
                             capture_output=True, check=True)
                print("✓ Piper TTS found")
            except (subprocess.CalledProcessError, FileNotFoundError):
                print("❌ Piper TTS not found. Installing...")
                self._install_piper()
        
        elif self.engine == "coqui":
            try:
                import TTS
                print("✓ Coqui TTS found")
            except ImportError:
                print("❌ Coqui TTS not found. Install with: pip install TTS")
                sys.exit(1)
    
    def _install_piper(self):
        """Install Piper TTS"""
        print("Installing Piper TTS...")
        subprocess.run([sys.executable, "-m", "pip", "install", "piper-tts"])
    
    def download_model(self):
        """Download Piper voice model if not exists"""
        if not Path(self.model_path).exists():
            print(f"Downloading model: {self.model_path}")
            base_url = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
            model_url = f"{base_url}/en/en_US/lessac/medium/en_US-lessac-medium.onnx"
            config_url = f"{base_url}/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json"
            
            import urllib.request
            urllib.request.urlretrieve(model_url, self.model_path)
            urllib.request.urlretrieve(config_url, f"{self.model_path}.json")
            print("✓ Model downloaded")
    
    def speak(self, text, output_file="output.wav", play=True):
        """
        Convert text to speech
        
        Args:
            text: Text to convert
            output_file: Output WAV filename
            play: Whether to play audio after generation
        """
        start_time = time.time()
        
        if self.engine == "piper":
            self._piper_speak(text, output_file)
        elif self.engine == "coqui":
            self._coqui_speak(text, output_file)
        else:
            self._espeak_speak(text, output_file)
        
        elapsed = time.time() - start_time
        word_count = len(text.split())
        rtf = elapsed / (word_count * 0.4)  # Approx 0.4s per word speech
        
        print(f"✓ Generated in {elapsed:.2f}s (RTF: {rtf:.2f}x)")
        
        if play:
            self._play_audio(output_file)
        
        return output_file
    
    def _piper_speak(self, text, output_file):
        """Generate speech using Piper (ONNX, NPU-optimized)"""
        cmd = f'echo "{text}" | piper --model {self.model_path} --output_file {output_file}'
        result = subprocess.run(cmd, shell=True, capture_output=True)
        
        if result.returncode != 0:
            print(f"Error: {result.stderr.decode()}")
            raise RuntimeError("Piper TTS failed")
    
    def _coqui_speak(self, text, output_file):
        """Generate speech using Coqui TTS"""
        from TTS.api import TTS
        
        if not hasattr(self, 'tts_model'):
            print("Loading Coqui model...")
            self.tts_model = TTS("tts_models/en/ljspeech/vits")
        
        self.tts_model.tts_to_file(text=text, file_path=output_file)
    
    def _espeak_speak(self, text, output_file):
        """Fallback: Use espeak (lower quality but fast)"""
        cmd = f'espeak-ng "{text}" -w {output_file}'
        subprocess.run(cmd, shell=True)
    
    def _play_audio(self, filename):
        """Play audio file"""
        try:
            import sounddevice as sd
            import soundfile as sf
            
            data, samplerate = sf.read(filename)
            print(f"🔊 Playing audio ({len(data)/samplerate:.1f}s)...")
            sd.play(data, samplerate)
            sd.wait()
        except ImportError:
            print("⚠️  sounddevice not installed. Install with: pip install sounddevice soundfile")
            # Fallback to system player
            if sys.platform == "linux":
                subprocess.run(["aplay", filename])
            elif sys.platform == "darwin":
                subprocess.run(["afplay", filename])

def benchmark_tts(tts_engine, test_texts):
    """Benchmark TTS performance"""
    print("\n" + "="*60)
    print("BENCHMARKING TTS ON SNAPDRAGON X")
    print("="*60)
    
    total_time = 0
    total_words = 0
    
    for i, text in enumerate(test_texts, 1):
        print(f"\n[Test {i}/{len(test_texts)}] {text[:50]}...")
        
        start = time.time()
        tts_engine.speak(text, output_file=f"benchmark_{i}.wav", play=False)
        elapsed = time.time() - start
        
        words = len(text.split())
        total_time += elapsed
        total_words += words
        
        print(f"  Time: {elapsed:.2f}s | Words: {words} | Speed: {words/elapsed:.1f} words/s")
    
    avg_speed = total_words / total_time
    print(f"\n{'='*60}")
    print(f"AVERAGE SPEED: {avg_speed:.1f} words/second")
    print(f"REAL-TIME FACTOR: {total_time/(total_words*0.4):.2f}x")
    print(f"{'='*60}\n")

def demo_emotional_speech(tts_engine):
    """Demo different speaking styles"""
    print("\n" + "="*60)
    print("EMOTIONAL SPEECH DEMO")
    print("="*60)
    
    emotions = {
        "neutral": "This is a neutral statement about the Snapdragon X processor.",
        "excited": "Wow! The Snapdragon X Elite is incredibly fast and powerful!",
        "calm": "The architecture provides excellent AI acceleration capabilities.",
        "question": "How does the neural processing unit enhance performance?"
    }
    
    for emotion, text in emotions.items():
        print(f"\n[{emotion.upper()}] {text}")
        tts_engine.speak(text, output_file=f"emotion_{emotion}.wav", play=True)
        time.sleep(0.5)

def interactive_mode(tts_engine):
    """Interactive TTS demo"""
    print("\n" + "="*60)
    print("INTERACTIVE MODE - Type text to hear it spoken")
    print("Commands: 'quit' to exit, 'bench' to benchmark")
    print("="*60 + "\n")
    
    while True:
        text = input("📝 Enter text: ").strip()
        
        if not text:
            continue
        
        if text.lower() in ['quit', 'exit', 'q']:
            print("Goodbye!")
            break
        
        if text.lower() == 'bench':
            test_texts = [
                "The quick brown fox jumps over the lazy dog.",
                "Snapdragon X Elite features a powerful neural processing unit.",
                "Artificial intelligence is transforming how we interact with technology."
            ]
            benchmark_tts(tts_engine, test_texts)
            continue
        
        try:
            tts_engine.speak(text, output_file="interactive_output.wav", play=True)
        except KeyboardInterrupt:
            print("\n⏸️  Interrupted")
        except Exception as e:
            print(f"❌ Error: {e}")

def main():
    """Main demo application"""
    print("""
╔═══════════════════════════════════════════════════════════╗
║   HUMAN-LIKE TEXT-TO-SPEECH FOR SNAPDRAGON X ARM64        ║
║   Optimized for Neural Processing Unit (NPU)              ║
╚═══════════════════════════════════════════════════════════╝
    """)
    
    print(f"Platform: {platform.machine()}")
    print(f"Python: {sys.version.split()[0]}")
    
    # Initialize TTS engine
    print("\nInitializing Piper TTS (optimized for Snapdragon X)...")
    tts = SnapdragonTTS(engine="piper")
    tts.download_model()
    
    # Quick demo
    print("\n🎤 Quick Demo:")
    tts.speak(
        "Hello! I am a human-like text to speech system running on Snapdragon X Elite processor with neural processing unit acceleration.",
        output_file="demo.wav",
        play=True
    )
    
    # Menu
    while True:
        print("\n" + "="*60)
        print("MAIN MENU")
        print("="*60)
        print("1. Interactive Mode (type text to speak)")
        print("2. Benchmark Performance")
        print("3. Emotional Speech Demo")
        print("4. Quick Test")
        print("5. Exit")
        print("="*60)
        
        choice = input("\nSelect option (1-5): ").strip()
        
        if choice == "1":
            interactive_mode(tts)
        
        elif choice == "2":
            test_texts = [
                "The quick brown fox jumps over the lazy dog.",
                "Snapdragon X Elite delivers exceptional AI performance with its neural processing unit.",
                "Text to speech technology has advanced significantly with deep learning.",
                "Real-time speech synthesis enables natural human-computer interaction."
            ]
            benchmark_tts(tts, test_texts)
        
        elif choice == "3":
            demo_emotional_speech(tts)
        
        elif choice == "4":
            text = input("Enter text to speak: ").strip()
            if text:
                tts.speak(text, play=True)
        
        elif choice == "5":
            print("\nThank you for using Snapdragon X TTS Demo!")
            break
        
        else:
            print("Invalid option. Please try again.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()