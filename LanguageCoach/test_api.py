# Gerekli kütüphaneleri projemize dahil ediyoruz.
import google.generativeai as genai
import os

# !! ÖNEMLİ !!
# BURAYA KENDİ API ANAHTARINI YAPIŞTIR
# Tırnak işaretlerinin içinde olmalı.
API_KEY = "AIzaSyDh2-IufZwGRfjkb1QknzQAkO40Gi0AGU4" 

# API anahtarımızı Google kütüphanesine tanıtıyoruz.
try:
    genai.configure(api_key=API_KEY)
except Exception as e:
    print(f"API Anahtarı yapılandırılırken bir hata oluştu: {e}")
    print("Lütfen API_KEY değişkenini doğru girdiğinizden emin olun.")
    exit()

# Kullanacağımız modelin ayarlarını yapıyoruz.
generation_config = {
  "temperature": 0.3, 
}

# Modelimizi seçiyoruz.
model = genai.GenerativeModel(model_name="gemini-1.5-pro-latest",
                              generation_config=generation_config)

# Modeli sohbet için hazırlıyoruz.
convo = model.start_chat(history=[])

print("API Testi Başarıyla Başlatıldı.")
print("Sohbet etmek için bir şeyler yazın. Çıkmak için 'exit' yazın.")

# Kullanıcı 'exit' yazana kadar sonsuz bir döngüde sohbet et.
while True:
    try:
        # Kullanıcıdan bir giriş al.
        user_input = input("Sen: ") 

        # Eğer kullanıcı 'exit' yazarsa döngüyü kır ve programı bitir.
        if user_input.lower() == 'exit':
            break
        
        # Kullanıcının yazdığı mesajı API'ye gönder.
        response = convo.send_message(user_input)

        # API'den gelen cevabı yazdır.
        print(f"AI: {response.text}")

    except Exception as e:
        print(f"Bir hata oluştu: {e}")
        break

print("Program sonlandırıldı.")