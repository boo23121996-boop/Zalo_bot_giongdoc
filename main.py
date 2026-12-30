def ask_gemini(mode, text):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_KEY}"
    prompt = PROMPTS.get(mode, PROMPTS["trietli"]) + "\nNgười dùng: " + text
    r = requests.post(url, json={"contents":[{"parts":[{"text":prompt}]}]})
    data = r.json()
    print("GEMINI_RESPONSE:", data)
    if "candidates" not in data:
        return "⚠️ Lỗi Gemini: " + str(data.get("error", data))
    return data["candidates"][0]["content"]["parts"][0]["text"]
