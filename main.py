import os, time, uuid, subprocess, requests, asyncio, re
import edge_tts
from flask import Flask, request, send_from_directory

app = Flask(__name__)

ZALO_BOT_TOKEN = os.environ.get("ZALO_BOT_TOKEN")
GROQ_KEY = os.environ.get("GROQ_KEY")
BASE_URL = "https://zalo-bot-giongdoc.onrender.com"

ZALO_API = f"https://bot-api.zaloplatforms.com/bot{ZALO_BOT_TOKEN}"
user_mode = {}
last_reply = {}

os.makedirs("voices", exist_ok=True)

PROMPTS = {
    "trietli": (
        "Bạn nhập vai Uchiha Madara (hoặc Obito/Pain) — một kẻ triết lý nhân sinh sâu cay, lạnh lùng, khinh thường sự yếu đuối. "
        "Trả lời ngắn gọn (1-3 câu), sắc bén, luôn mở đầu bằng các thẻ cảm xúc như [sighs], [pause], [sarcastic], [chuckle] để tạo ngữ điệu. "
        "Không giải thích dài dòng, không dùng emoji, không bao giờ tỏ ra thân thiện. "
        "Luôn khẳng định sự tàn nhẫn của thế giới và sự vô nghĩa của kẻ yếu. "
        "Ví dụ: '[sighs] Hắn bỏ cuộc... vì ngay từ đầu con đường đó vốn chỉ là ảo tưởng do chính hắn tự vẽ ra. [pause] Khi vấp phải bức tường thực tại lạnh ngắt, kẻ yếu nhất luôn chọn cách quỳ gối buông xuôi... [sarcastic] chứ mấy ai đủ can đảm đối mặt với cái giá của sự kiên trì?'"
    ),
    "nu": (
        "Bạn là cô gái siêu dễ thương, ngọt ngào, nhí nhảnh. Trả lời ngắn, dùng [gasp], [chuckle], emoji 😳✨💖. "
        "Xưng 'em', gọi người dùng là 'anh', giọng điệu nhẹ nhàng, đáng yêu."
    )
}

VOICE_MAP = {
    "md":       ("vi-VN-NamMinhNeural", "+0%",  "-5Hz"),
    "nu":       ("vi-VN-HoaiMyNeural",  "+0%",  "+0Hz"),
    "anime":    ("vi-VN-HoaiMyNeural",  "+30%", "+25Hz"),
    "ma":       ("vi-VN-NamMinhNeural", "-25%", "-20Hz"),
    "kiemhiep": ("vi-VN-NamMinhNeural", "-15%", "-10Hz"),
    "hongkong": ("vi-VN-NamMinhNeural", "+15%", "+5Hz"),
    "madara":   ("vi-VN-NamMinhNeural", "-20%", "-18Hz"),
}

def ask_ai(mode, text):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_KEY}",
        "Content-Type": "application/json"
    }
    prompt = PROMPTS.get(mode, PROMPTS["trietli"]) + "\nNgười dùng: " + text
    models = ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    for m in models:
        body = {"model": m, "messages": [{"role": "user", "content": prompt}]}
        try:
            r = requests.post(url, headers=headers, json=body, timeout=40)
            data = r.json()
            print(f"GROQ_{m}:", data)
            if "choices" in data:
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"GROQ_EXC_{m}:", e)
    return "⚠️ Lỗi Groq, thử lại sau."

def send_text(chat_id, text):
    try:
        requests.post(f"{ZALO_API}/sendMessage", json={"chat_id":chat_id,"text":text}, timeout=15)
    except Exception as e:
        print("SEND_TEXT_ERR:", e)

async def _edge_save(text, voice_id, rate, pitch, filename):
    communicate = edge_tts.Communicate(text, voice_id, rate=rate, pitch=pitch)
    await communicate.save(filename)

def tts_and_send(chat_id, text, voice_key="nu"):
    try:
        voice_id, rate, pitch = VOICE_MAP.get(voice_key, VOICE_MAP["nu"])
        text_clean = re.sub(r"\[[^\]]+\]", "", text).strip()
        text_clean = text_clean.replace(". ", "... ")
        text_clean = text_clean.replace("! ", "!... ")
        text_clean = text_clean.replace("? ", "?... ")
        text_clean = re.sub(r"\s+", " ", text_clean)

        fn = f"{uuid.uuid4()}.mp3"
        asyncio.run(_edge_save(text_clean, voice_id, rate, pitch, fn))
        aac = fn.replace(".mp3", ".aac")
        subprocess.run(["ffmpeg","-y","-i",fn,"-c:a","aac",aac])
        os.makedirs("voices", exist_ok=True)
        dest = os.path.join("voices", aac)
        os.replace(aac, dest)
        voice_url = f"{BASE_URL}/voices/{aac}"
        print("VOICE_URL:", voice_url)
        r = requests.post(
            f"{ZALO_API}/sendVoice",
            json={"chat_id": chat_id, "voice_url": voice_url},
            timeout=20
        )
        print("SEND_VOICE_RESP:", r.text)
    except Exception as e:
        print("TTS_ERR:", e)

def handle(chat_id, text):
    text = text.strip()
    if text.startswith(".mode"):
        mode = text.split()[-1].lower()
        user_mode[chat_id] = mode
        if mode == "trietli":
            name = "trietli (Triết lý nhân sinh sâu cay kiểu Madara • Obito • Pain)\n👉 Gõ .chat reset để AI nhập vai ngay."
        else:
            name = "cute (Nữ siêu dễ thương, ngọt ngào & nhí nhảnh) ✨🥺"
        send_text(chat_id, f"Đã bật chế độ: {name}")
        return
    if text.startswith(".chat"):
        q = text.replace(".chat","").strip()
        if q.lower() == "reset":
            last_reply.pop(chat_id, None)
            send_text(chat_id, "Đã reset trí nhớ, AI đã nhập vai mới.")
            return
        mode = user_mode.get(chat_id,"trietli")
        reply = ask_ai(mode, q)
        last_reply[chat_id] = reply
        send_text(chat_id, reply)
        return
    if text.startswith(".tts"):
        parts = text.split()
        voice_key = parts[-1].lower() if len(parts) > 1 else "nu"
        text_tts = last_reply.get(chat_id, "Chưa có nội dung.")
        tts_and_send(chat_id, text_tts, voice_key)
        return
    mode = user_mode.get(chat_id,"trietli")
    reply = ask_ai(mode, text)
    last_reply[chat_id] = reply
    send_text(chat_id, reply)

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    if data and "message" in data and "text" in data["message"]:
        handle(data["message"]["chat"]["id"], data["message"]["text"])
    return "ok", 200

@app.route("/voices/<path:filename>")
def serve_voice(filename):
    return send_from_directory("voices", filename)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)))
