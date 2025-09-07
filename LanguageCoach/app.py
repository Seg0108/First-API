import tkinter as tk
from tkinter import scrolledtext, messagebox
import sounddevice as sd
import numpy as np
from scipy.io.wavfile import write
import threading
import google.generativeai as genai
import os
# YENİ KÜTÜPHANELER
from gtts import gTTS
from playsound import playsound

# --- SABİTLER ---
SAMPLE_RATE = 44100
INPUT_FILENAME = "output.wav"
RESPONSE_FILENAME = "response.mp3" # YENİ: AI'ın ses dosyası için bir isim

# !! ÖNEMLİ !!
# BURAYA KENDİ GOOGLE CLOUD API ANAHTARINI YAPIŞTIR
API_KEY = "YOUR API KEY " 

# --- GEMINI API YAPILANDIRMASI ---
try:
    genai.configure(api_key=API_KEY)
except Exception as e:
    messagebox.showerror("API Hatası", f"API Anahtarı yapılandırılamadı: {e}")
    exit()

SYSTEM_INSTRUCTION = """
You are an expert AI English language coach. Your user is a native Turkish speaker. 
Your primary goal is to analyze the user's sentence and provide guiding feedback.

Follow these rules:
1.  If the sentence is grammatically correct and sounds natural, praise the user and tell them it's a great sentence.
2.  If there is an error, identify the single most important error.
3.  DO NOT give the corrected sentence. Instead, ask a guiding question that helps the user fix their own mistake.
4.  Keep your response concise and encouraging.

Example:
User's audio says: "I go to the cinema yesterday."
Your response should be: "Good sentence! You used the word 'yesterday', which is in the past. What is the correct past-tense form of the verb 'go'?"
"""

class LanguageCoachApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Language Coach v2.0 - Now Talking!")
        # Sınıfın diğer başlatma kodları aynı...
        self.root.geometry("700x500")

        self.is_recording = False
        self.recording_thread = None
        self.audio_frames = []
        self.model = genai.GenerativeModel(model_name="gemini-1.5-flash-latest")

        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)

        self.start_button = tk.Button(button_frame, text="Start Recording", command=self.start_recording)
        self.start_button.pack(side=tk.LEFT, padx=10)

        self.stop_button = tk.Button(button_frame, text="Stop & Analyze", command=self.stop_and_analyze, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=10)

        self.status_label = tk.Label(self.root, text="Press 'Start Recording' to begin.", font=("Helvetica", 12))
        self.status_label.pack(pady=5)

        self.response_text = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, width=80, height=20, font=("Helvetica", 10))
        self.response_text.pack(pady=10, padx=10)
        
        self.response_text.insert(tk.END, "Welcome to your Language Coach!\n\n")
        self.response_text.config(state=tk.DISABLED)


    # start_recording ve stop_and_analyze fonksiyonları aynı kalıyor.
    def start_recording(self):
        self.is_recording = True
        self.audio_frames = []
        self.recording_thread = threading.Thread(target=self._record_audio_thread)
        self.recording_thread.start()
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.status_label.config(text="Recording... Speak now!", fg="red")

    def stop_and_analyze(self):
        self.is_recording = False
        self.recording_thread.join()
        self.status_label.config(text="Saving audio file...", fg="blue")
        self.root.update()
        file_path = self._save_audio_to_file()
        if not file_path:
            self.status_label.config(text="Recording failed. No audio data.", fg="red")
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            return
        self.status_label.config(text="Uploading and analyzing... Please wait.", fg="blue")
        self.root.update()
        threading.Thread(target=self._send_to_gemini, args=(file_path,)).start()

    def _send_to_gemini(self, file_path):
        # Bu fonksiyon da büyük ölçüde aynı.
        try:
            audio_file = genai.upload_file(path=file_path)
            response = self.model.generate_content([SYSTEM_INSTRUCTION, audio_file])
            self.add_ai_response(response.text) # Sadece bu satır önemli
        except Exception as e:
            messagebox.showerror("API Error", f"An error occurred: {e}")
            self.status_label.config(text="An error occurred. Check terminal.", fg="red")
        finally:
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            if os.path.exists(file_path):
                os.remove(file_path)

    # DEĞİŞTİ: add_ai_response artık konuşmayı da tetikliyor.
    def add_ai_response(self, text):
        self.response_text.config(state=tk.NORMAL)
        self.response_text.insert(tk.END, f"AI Coach:\n{text}\n\n")
        self.response_text.config(state=tk.DISABLED)
        self.response_text.see(tk.END)
        self.status_label.config(text="Press 'Start Recording' to begin.", fg="black")

        # YENİ: Metni sesli okumak için yeni bir thread başlat.
        threading.Thread(target=self._speak_text, args=(text,)).start()

    # YENİ FONKSİYON: Metni sesli okuyan fonksiyon.
    def _speak_text(self, text_to_speak):
        try:
            print(f"'{text_to_speak}' metni sese dönüştürülüyor...")
            # gTTS nesnesi oluşturuyoruz, dil olarak ingilizce ('en') seçiyoruz.
            tts = gTTS(text=text_to_speak, lang='en')
            # Sesi dosyaya kaydediyoruz.
            tts.save(RESPONSE_FILENAME)
            
            print(f"'{RESPONSE_FILENAME}' çalınıyor...")
            # Kaydedilen ses dosyasını çalıyoruz.
            playsound(RESPONSE_FILENAME)
            print("Ses çalma bitti.")

        except Exception as e:
            print(f"Ses çalınırken bir hata oluştu: {e}")
        finally:
            # İş bittikten veya hata oluştuktan sonra geçici mp3 dosyasını silelim.
            if os.path.exists(RESPONSE_FILENAME):
                os.remove(RESPONSE_FILENAME)
                print(f"Geçici ses dosyası '{RESPONSE_FILENAME}' silindi.")

    # Diğer yardımcı fonksiyonlar aynı kalıyor.
    def _record_audio_thread(self):
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, callback=self._audio_callback):
            while self.is_recording:
                sd.sleep(100)

    def _audio_callback(self, indata, frames, time, status):
        self.audio_frames.append(indata.copy())
    
    def _save_audio_to_file(self):
        if not self.audio_frames:
            return None
        audio_data = np.concatenate(self.audio_frames, axis=0)
        write(INPUT_FILENAME, SAMPLE_RATE, audio_data)
        return INPUT_FILENAME

# --- PROGRAMI BAŞLATMA ---
if __name__ == "__main__":
    root = tk.Tk()
    app = LanguageCoachApp(root)
    root.mainloop()