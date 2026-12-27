import base64
import logging
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

import jarvis

# Inicijalizacija logovanja (Seniori ne koriste samo print, nego logging)
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

app = Flask(__name__)
CORS(app)

# Istorija razgovora na nivou modula
_history = jarvis.conversation_history


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/status", methods=["GET"])
def status():
    return jsonify({"status": "ready"})


@app.route("/chat", methods=["POST"])
def chat_voice():
    """
    Prima base64 webm/wav audio, transkribuje, generiše LLM odgovor i izgovara ga.
    """
    data = request.get_json(force=True)
    if not data or "audio" not in data:
        return jsonify({"error": "Nedostaje 'audio' polje u zahtevu."}), 400

    try:
        audio_bytes = base64.b64decode(data["audio"])
    except Exception as exc:
        logging.error(f"Greska pri dekodiranju audio b64: {exc}")
        return jsonify({"error": "Nevalidan audio format."}), 400

    # 1. Prekini prethodni govor ako JARVIS vec prica
    if hasattr(jarvis, "stop_speaking"):
        jarvis.stop_speaking()

    # 2. Transkripcija zvuka
    try:
        user_text = jarvis.transcribe(audio_bytes)
    except Exception as exc:
        logging.error(f"Whisper greska: {exc}")
        return jsonify({"error": "Neuspesna transkripcija zvuka."}), 500

    if not user_text or not user_text.strip():
        return jsonify({"error": "Govor nije detektovan."}), 422

    logging.info(f"Korisnik (Glas): {user_text}")

    # 3. LLM Generisanje odgovora
    try:
        assistant_text = jarvis.chat(user_text, _history)
    except Exception as exc:
        logging.error(f"LLM greska: {exc}")
        return jsonify({"error": "Greska prilikom generisanja odgovora."}), 500

    # 4. Asinhroni izgovor
    jarvis.speak_async(assistant_text)

    return jsonify({"user": user_text, "assistant": assistant_text})


@app.route("/text", methods=["POST"])
def chat_text():
    """
    Prima tekstualnu poruku, generiše LLM odgovor i izgovara ga.
    """
    data = request.get_json(force=True)
    if not data or "message" not in data:
        return jsonify({"error": "Nedostaje 'message' polje."}), 400

    user_text = data["message"].strip()
    if not user_text:
        return jsonify({"error": "Poruka ne moze biti prazna."}), 400

    # Prekini prethodni govor
    if hasattr(jarvis, "stop_speaking"):
        jarvis.stop_speaking()

    logging.info(f"Korisnik (Tekst): {user_text}")

    try:
        assistant_text = jarvis.chat(user_text, _history)
    except Exception as exc:
        logging.error(f"LLM greska: {exc}")
        return jsonify({"error": "Greska prilikom generisanja odgovora."}), 500

    jarvis.speak_async(assistant_text)

    return jsonify({"user": user_text, "assistant": assistant_text})


@app.route("/clear", methods=["POST"])
def clear_history():
    """Brisanje istorije razgovora."""
    _history.clear()
    logging.info("Istorija razgovora je obrisana.")
    return jsonify({"status": "cleared"})


if __name__ == "__main__":
    # debug=False je super za produkciju, ali dok razvijas stavi True da ti se kod sam osvezava
    app.run(host="0.0.0.0", port=5001, debug=True)