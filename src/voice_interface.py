import threading

try:
    import speech_recognition as sr
    import pyttsx3
    VOICE_LIBS_AVAILABLE = True
except ImportError:
    VOICE_LIBS_AVAILABLE = False

class VoiceInterface:
    """Handles speech-to-text and text-to-speech conversions."""
    
    def __init__(self):
        if not VOICE_LIBS_AVAILABLE:
            raise ImportError("Speech recognition libraries not installed. Install with: pip install SpeechRecognition pyttsx3 pyaudio")
        
        self.recognizer = sr.Recognizer()
        self.speech_rate = 150
        self.speech_volume = 0.9
    
    def listen_to_speech(self, timeout=10):
        """
        Capture and transcribe speech from microphone.
        
        Args:
            timeout: Maximum seconds to listen
            
        Returns:
            str: Transcribed text or empty string if failed
        """
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source)
                audio = self.recognizer.listen(source, timeout=timeout)
            
            text = self.recognizer.recognize_google(audio)
            return text
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            raise Exception("Speech recognition service unavailable")
        except Exception as e:
            raise Exception(f"Microphone error: {str(e)}")
    
    def speak_text(self, text):
        """
        Convert text to speech and play it.
        
        Args:
            text: Text to speak
        """
        try:
            # Run in background thread to avoid blocking UI
            thread = threading.Thread(target=self._speak_blocking, args=(text,))
            thread.daemon = False  # Changed to False so it completes
            thread.start()
        except Exception as e:
            raise Exception(f"Text-to-speech error: {str(e)}")
    
    def _speak_blocking(self, text):
        """Internal method to handle TTS - creates fresh engine for each call."""
        try:
            # Create fresh engine instance for this speak operation
            engine = pyttsx3.init()
            engine.setProperty("rate", self.speech_rate)
            engine.setProperty("volume", self.speech_volume)
            engine.say(text)
            engine.runAndWait()
            # Properly cleanup
            engine.stop()
            del engine
        except Exception as e:
            print(f"TTS playback error: {e}")
    
    def set_voice_speed(self, speed):
        """
        Set speech rate (lower = slower, higher = faster).
        
        Args:
            speed: Rate in range 50-300 (default 150)
        """
        self.speech_rate = max(50, min(300, speed))
    
    def set_voice_volume(self, volume):
        """
        Set volume level.
        
        Args:
            volume: Volume in range 0-1 (default 0.9)
        """
        self.speech_volume = max(0, min(1, volume))
