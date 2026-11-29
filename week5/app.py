import json
import os
import re
import secrets
from pathlib import Path

import pymysql
import requests
from flask import (
    Flask,
    Response,
    jsonify,
    render_template,
    request,
    stream_with_context,
)
from werkzeug.middleware.proxy_fix import ProxyFix

import db

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_prefix=1)
app.config["MAX_CONTENT_LENGTH"] = 16000
MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
COOKIE = "jobbot_session"
REVISION = Path(__file__).with_name("REVISION")


def browser_id():
    value = request.cookies.get(COOKIE, "")
    return value if re.fullmatch(r"[0-9a-f]{64}", value) else None


@app.get("/")
def index():
    response = app.make_response(render_template("index.html", model=MODEL))
    response.headers["Cache-Control"] = "no-store"
    if not browser_id():
        response.set_cookie(
            COOKIE, secrets.token_hex(32), httponly=True, samesite="Lax",
            path=f"{request.script_root}/",
        )
    return response


@app.get("/documentation")
def documentation():
    return render_template("documentation.html")


@app.get("/health")
def health():
    revision = REVISION.read_text().strip() if REVISION.is_file() else "local"
    return Response(revision + "\n", mimetype="text/plain", headers={"Cache-Control": "no-store"})


@app.get("/api/history")
def history():
    session_id = browser_id()
    try:
        response = jsonify(db.history(session_id, 100) if session_id else [])
    except pymysql.MySQLError:
        return jsonify(error="Conversation history is unavailable."), 503
    response.headers["Cache-Control"] = "no-store"
    return response


def event(**values):
    return json.dumps(values, ensure_ascii=False) + "\n"


def reply(session_id, message, context):
    chunks = []
    try:
        with requests.post(
            "http://127.0.0.1:11434/api/chat",
            json={
                "model": MODEL,
                "messages": [*context, {"role": "user", "content": message}],
                "stream": True,
                "options": {"num_predict": 384},
            },
            stream=True,
            timeout=(5, 120),
        ) as result:
            result.raise_for_status()
            for line in result.iter_lines():
                if not line:
                    continue
                part = json.loads(line)
                if part.get("error"):
                    break
                token = part.get("message", {}).get("content", "")
                if token:
                    chunks.append(token)
                    yield event(token=token)
                if part.get("done") and chunks:
                    db.save_turn(session_id, message, "".join(chunks))
                    yield event(done=True)
                    return
    except (requests.RequestException, ValueError, pymysql.MySQLError):
        app.logger.warning("The chat request could not be completed.")
    yield event(error="The reply could not be saved. Please try again.")


@app.post("/api/chat")
def chat():
    session_id = browser_id()
    payload = request.get_json(silent=True)
    message = payload.get("message") if isinstance(payload, dict) else None
    if not session_id or not isinstance(message, str) or not 1 <= len(message.strip()) <= 2000:
        return jsonify(error="Reload the page and enter a message of 1–2000 characters."), 400
    try:
        context = db.history(session_id, 10)
    except pymysql.MySQLError:
        return jsonify(error="Conversation history is unavailable."), 503
    return Response(
        stream_with_context(reply(session_id, message.strip(), context)),
        mimetype="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
