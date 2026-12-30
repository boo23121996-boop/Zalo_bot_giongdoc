import os, time, uuid, subprocess, requests
from flask import Flask, request
from gtts import gTTS

app = Flask(__name__)

ZALO_BOT_TOKEN = os.environ.get("ZALO_BOT_TOKEN")
GEMINI_KEY = os.environ.get("GEMINI_KEY")

ZALO_API = f"https://bot-api.zaloplatforms.com/bot{ZALO_BOT_TOKEN}"
user_mode = {}
last_reply = {}

PROMPTS = {
    "trietli": "Bạn là kẻ triết lý nhân sinh sâu cay kiểu Madara/Obito/Pain. Trả lời ngắn, lạnh lùng, dùng [sighs], [pause], [sarcastic], [chuckle]. Khinh thường sự yếu đuối.",
    "nu": "Bạn là cô gái siêu dễ thương, ngọt ngào. Trả lời ngắn, dùng [gasp], [chuckle], emoji 😳✨💖. Xưng em, gọi người dùng là anh."
}

def ask_gemini(mode, text):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_KEY}"
    prompt = PROMPTS.get(mode, PROMPTS["trietli"]) + "\nNgười dùng: " + text
    try:
        r = requests.post(url, json={"contents":[{"parts":[{"text":prompt}]}]}, timeout=30)
        data = r.json()
        print("GEMINI_RESPONSE:", data)
        if "candidates" not in data:
            return "⚠️ Lỗi Gemini: " + str(data.get("error", data))
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("GEMINI_EXCEPTION:", e)
        return "⚠️ Lỗi kết nối Gemini."

def send_text(chat_id, text):
    try:
        requests.post(f"{ZALO_API}/sendMessage", json={"chat_id":chat_id,"text":text}, timeout=15)
    except Exception as e:
        print("SEND_TEXT_ERR:", e)

def tts_and_send(chat_id, text):
    try:
        fn = f"{uuid.uuid4()}.mp3"
        tts = gTTS(text=text, lang="vi")
        tts.save(fn)
        aac = fn.replace(".mp3", ".aac")
        subprocess.run(["ffmpeg","-y","-i",fn,"-c:a","aac",aac])
        with open(aac,"rb") as f:
            up = requests.post("https://file.io", files={"file":f}, timeout=30).json()["link"]
        requests.post(f"{ZALO_API}/sendVoice", json={"chat_id":chat_id,"voice_url":up}, timeout=15)
    except Exception as e:
        print("TTS_ERR:", e)

def handle(chat_id, text):
    text = text.strip()
    if text.startswith(".mode"):
        mode = text.split()[-1].lower()
        user_mode[chat_id] = mode
        name = "trietli (Triết lý nhân sinh sâu cay)" if mode=="trietli" else "cute (Nữ siêu dễ thương)"
        send_text(chat_id, f"Đã bật chế độ: {name}")
        return
    if text.startswith(".chat"):
        q = text.replace(".chat","").strip()
        mode = user_mode.get(chat_id,"trietli")
        reply = ask_gemini(mode, q)
        last_reply[chat_id] = reply
        send_text(chat_id, reply)
        return
    if text.startswith(".tts"):
        text_tts = last_reply.get(chat_id, "Chưa có nội dung.")
        tts_and_send(chat_id, text_tts)
        return
    mode = user_mode.get(chat_id,"trietli")
    reply = ask_gemini(mode, text)
    last_reply[chat_id] = reply
    send_text(chat_id, reply)

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    if data and "message" in data and "text" in data["message"]:
        handle(data["message"]["chat"]["id"], data["message"]["text"])
    return "ok", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
