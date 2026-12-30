def tts_and_send(chat_id, text):
    try:
        fn = f"{uuid.uuid4()}.mp3"
        tts = gTTS(text=text, lang="vi")
        tts.save(fn)
        aac = fn.replace(".mp3", ".aac")
        subprocess.run(["ffmpeg","-y","-i",fn,"-c:a","aac",aac])
        # Upload lên catbox.moe (miễn phí, trả link trực tiếp)
        with open(aac, "rb") as f:
            up = requests.post(
                "https://catbox.moe/user/api.php",
                data={"reqtype": "fileupload"},
                files={"fileToUpload": f},
                timeout=60
            ).text.strip()
        print("VOICE_URL:", up)
        r = requests.post(
            f"{ZALO_API}/sendVoice",
            json={"chat_id": chat_id, "voice_url": up},
            timeout=20
        )
        print("SEND_VOICE_RESP:", r.text)
    except Exception as e:
        print("TTS_ERR:", e)
