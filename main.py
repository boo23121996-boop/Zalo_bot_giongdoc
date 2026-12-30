import os, time, uuid, subprocess, requests
from flask import Flask, request

app = Flask(__name__)

ZALO_BOT_TOKEN = os.environ.get("ZALO_BOT_TOKEN")
ZALO_SECRET = os.environ.get("ZALO_SECRET")
GEMINI_KEY = os.environ.get("GEMINI_KEY")
FPT_KEY = os.environ.get("FPT_KEY")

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
    r = requests.post(url, json={"contents":[{"parts":[{"text":prompt}]}]})
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]

def send_text(chat_id, text):
    requests.post(f"{ZALO_API}/sendMessage", json={"chat_id":chat_id,"text":text})

def tts_and_send(chat_id, text, voice):
    url = "https://api.fpt.ai/hmi/tts/v5"
    r = requests.post(url, headers={"api-key":FPT_KEY,"speed":"1","voice":voice}, data=text.encode("utf-8"))
    mp3 = r.json()["async"]
    time.sleep(4)
    fn = f"{uuid.uuid4()}.mp3"
    subprocess.run(["wget", mp3, "-O", fn])
    aac = fn.replace(".mp3",".aac")
    subprocess.run(["ffmpeg","-y","-i",fn,"-c:a","aac",aac])
    with open(aac,"rb") as f:
        up = requests.post("https://file.io", files={"file":f}).json()["link"]
    requests.post(f"{ZALO_API}/sendVoice", json={"chat_id":chat_id,"voice_url":up})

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
        mode = user_mode.get(chat_id,"trietli")
        voice = "banmai" if mode=="nu" else "leminh"
        text_tts = last_reply.get(chat_id, "Chưa có nội dung.")
        tts_and_send(chat_id, text_tts, voice)
        return
    mode = user_mode.get(chat_id,"trietli")
    reply = ask_gemini(mode, text)
    last_reply[chat_id] = reply
    send_text(chat_id, reply)

@app.route("/webhook", methods=["POST"])
def webhook():
    if request.headers.get("X-Zalo-Secret-Token") != ZALO_SECRET:
        return "unauthorized", 403
    data = request.json
    if data and "message" in data and "text" in data["message"]:
        handle(data["message"]["chat"]["id"], data["message"]["text"])
    return "ok", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
