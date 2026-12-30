def ask_ai(mode, text):
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_KEY}",
        "Content-Type": "application/json"
    }
    prompt = PROMPTS.get(mode, PROMPTS["trietli"]) + "\nNgười dùng: " + text
    models = [
        "google/gemma-3-27b-it:free",
        "deepseek/deepseek-chat-v3-0324:free",
        "qwen/qwen-2.5-72b-instruct:free",
        "mistralai/mistral-7b-instruct:free",
        "meta-llama/llama-3.3-70b-instruct:free"
    ]
    for m in models:
        body = {"model": m, "messages": [{"role": "user", "content": prompt}]}
        try:
            r = requests.post(url, headers=headers, json=body, timeout=40)
            data = r.json()
            print(f"AI_RESPONSE_{m}:", data)
            if "choices" in data:
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"AI_EXC_{m}:", e)
    return "⚠️ Tất cả model đều lỗi, thử lại sau."

def send_text(chat_id, text):
    try:
        requests.post(f"{ZALO_API}/sendMessage", json={"chat_id":chat_id,"text":text}, timeout=15)
    except Exception as e:
        print("SEND_TEXT_ERR:", e)
