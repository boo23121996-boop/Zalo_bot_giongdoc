@app.route("/webhook", methods=["POST"])
def webhook():
    print("HEADERS:", dict(request.headers))
    print("BODY:", request.get_json())
    # tạm thời bỏ kiểm tra secret để test
    data = request.json
    if data and "message" in data and "text" in data["message"]:
        handle(data["message"]["chat"]["id"], data["message"]["text"])
    return "ok", 200
