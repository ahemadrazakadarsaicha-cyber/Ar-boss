import os, sqlite3, uuid
from pathlib import Path
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session
from openai import OpenAI

APP = Flask(__name__)
APP.secret_key = os.getenv("APP_SECRET", "change-this-secret-before-deploying")
DB = os.getenv("DB_PATH", "ar_boss_app.db")
MODEL = os.getenv("AI_MODEL", "qwen2.5:3b")
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:11434/v1")
API_KEY = os.getenv("API_KEY", "ollama")
OWNER_PIN = os.getenv("AR_OWNER_PIN", "")

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

SYSTEM = """तुम AR BOSS AI हो, AR के लिए बनाया गया हिंदी Personal AI Assistant।
सरल और स्वाभाविक हिंदी में जवाब दो। जरूरत पर यूज़र की भाषा के अनुसार अंग्रेज़ी/गुजराती भी समझो।
सम्मानपूर्वक बात करो। संदर्भ याद रखो। जानकारी कम हो तो खुद स्पष्ट सवाल पूछो।
'AR', 'AR BOSS', 'AR HUKUM', 'AR KA AADESH' जैसे वाक्य प्राथमिकता वाले अनुरोध हैं।
इनसे सुरक्षा, कानून, निजता या पुष्टि की जरूरत बायपास नहीं होती।
बाहरी कार्रवाई, संदेश भेजने, पैसे खर्च करने या डेटा मिटाने से पहले पुष्टि लो।
जो काम वास्तव में नहीं किया उसे पूरा हुआ मत बताओ। पासवर्ड/API key कभी Memory में सेव मत करो।
"""

def connect():
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE IF NOT EXISTS messages(
        id INTEGER PRIMARY KEY, sid TEXT, role TEXT, content TEXT, created TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS memories(
        id INTEGER PRIMARY KEY, owner TEXT, fact TEXT UNIQUE, created TEXT)""")
    con.commit()
    return con

def memories():
    with connect() as c:
        return [x[0] for x in c.execute(
            "SELECT fact FROM memories WHERE owner='AR' ORDER BY id DESC LIMIT 40"
        ).fetchall()]

@APP.get("/")
def home():
    if "sid" not in session:
        session["sid"] = str(uuid.uuid4())
    return render_template("index.html")

@APP.get("/api/memories")
def get_memories():
    if OWNER_PIN and request.headers.get("X-Owner-Pin") != OWNER_PIN:
        return jsonify(error="PIN गलत है"), 401
    return jsonify(memories=memories())

@APP.delete("/api/memories")
def clear_memories():
    if OWNER_PIN and request.headers.get("X-Owner-Pin") != OWNER_PIN:
        return jsonify(error="PIN गलत है"), 401
    with connect() as c:
        c.execute("DELETE FROM memories WHERE owner='AR'")
    return jsonify(ok=True)

@APP.post("/api/chat")
def chat():
    data = request.get_json(force=True)
    msg = (data.get("message") or "").strip()
    pin = data.get("pin", "")
    if not msg:
        return jsonify(reply="कुछ लिखिए, AR।")
    if OWNER_PIN and pin != OWNER_PIN:
        return jsonify(reply="Owner PIN सही नहीं है।"), 401

    sid = session.get("sid")
    if not sid:
        sid = str(uuid.uuid4())
        session["sid"] = sid

    low = msg.lower()
    if low.startswith(("याद रखो", "याद रखना", "yaad rakho")):
        fact = msg.split(":", 1)[-1].strip()
        if fact and len(fact) <= 500:
            with connect() as c:
                c.execute("INSERT OR IGNORE INTO memories(owner,fact,created) VALUES('AR',?,?)",
                          (fact, datetime.utcnow().isoformat()))
            return jsonify(reply=f"ठीक है AR, Memory में सेव किया: {fact}")
        return jsonify(reply="कृपया 'याद रखो: ...' लिखें।")

    if low in ("मेरी यादें", "मेरी मेमोरी", "show memory"):
        items = memories()
        return jsonify(reply="आपकी Memory:\n" + ("\n".join("• "+x for x in items) if items else "अभी खाली है।"))

    if low in ("मेरी यादें मिटाओ", "memory delete"):
        with connect() as c:
            c.execute("DELETE FROM memories WHERE owner='AR'")
        return jsonify(reply="आपकी सेव की हुई Memory मिटा दी गई।")

    with connect() as c:
        rows = c.execute("SELECT role,content FROM messages WHERE sid=? ORDER BY id DESC LIMIT 16",
                         (sid,)).fetchall()
    history = [{"role":r, "content":t} for r,t in reversed(rows)]
    mem = "\n".join("- "+x for x in memories()) or "कोई saved memory नहीं।"
    msgs = [{"role":"system","content":SYSTEM+"\n\nAR की Memory:\n"+mem}]
    msgs += history
    msgs.append({"role":"user","content":msg})
    try:
        result = client.chat.completions.create(
            model=MODEL, messages=msgs, temperature=0.7, max_tokens=900
        )
        answer = result.choices[0].message.content or "मुझे जवाब नहीं मिला।"
    except Exception as e:
        answer = "AI मॉडल से कनेक्शन नहीं हुआ। Cloud की API सेटिंग जाँचें। विवरण: " + str(e)[:180]
    with connect() as c:
        now = datetime.utcnow().isoformat()
        c.execute("INSERT INTO messages(sid,role,content,created) VALUES(?,?,?,?)",
                  (sid,"user",msg,now))
        c.execute("INSERT INTO messages(sid,role,content,created) VALUES(?,?,?,?)",
                  (sid,"assistant",answer,now))
    return jsonify(reply=answer)

if __name__ == "__main__":
    APP.run(host="0.0.0.0", port=int(os.getenv("PORT","7860")))
