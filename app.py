"""Start with python app.py, then open the printed address."""
import json
import os
import secrets
import threading
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TOKEN = secrets.token_urlsafe(32)
BUSY = threading.Lock()
ROLES = ["First-principles engineer", "Customer advocate", "Skeptical operator"]


def ask(role, brief):
    base = os.environ.get("MODEL_BASE_URL", "https://api.openai.com/v1")
    key = os.environ.get("MODEL_API_KEY", "")
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    body = {"model": os.environ.get("MODEL_NAME", "gpt-4o-mini"), "messages": [
        {"role": "system", "content": role}, {"role": "user", "content": brief}]}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
                                 json.dumps(body).encode(), headers)
    with urllib.request.urlopen(req, timeout=90) as res:
        return json.load(res)["choices"][0]["message"]["content"]


def run(mode, brief):
    if mode == "build":
        return ask("Build a complete single-file HTML prototype using inline CSS and JS. Return only HTML.", brief).strip().removeprefix("```html").removeprefix("```").removesuffix("```")
    roles = ROLES if mode == "council" else ["Early adopter", "Budget owner", "Reluctant user"]
    instruction = ("Give your recommendation, assumption and test." if mode == "council"
                   else "Roleplay this stakeholder in a hypothetical launch. Predict a reaction and explain your assumptions.")
    with ThreadPoolExecutor(3) as pool:
        answers = list(pool.map(lambda r: ask(r + ". " + instruction, brief), roles))
    notes = "\n\n".join(r + "\n" + a for r, a in zip(roles, answers))
    synthesis = ask("Review these perspectives. Identify disagreement and propose one real-world test.", brief + "\n" + notes)
    return notes + "\n\nNext experiment\n" + synthesis


class App(BaseHTTPRequestHandler):
    def reply(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != "127.0.0.1:8060":
            return self.send_error(404)
        page = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
        self.reply(200, page.replace("__TOKEN__", TOKEN), "text/html")

    def do_POST(self):
        if self.path != "/run" or self.headers.get("X-App-Token") != TOKEN:
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 100000:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            mode, brief = data["mode"], data["brief"]
            if mode not in ("council", "build", "simulate") or not isinstance(brief, str) or not brief.strip():
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        if not BUSY.acquire(False):
            return self.reply(409, "Another request is running.", "text/plain")
        try:
            result = run(mode, brief)
        except Exception:
            return self.reply(502, "Model request failed. Check endpoint, key, quota and model name.", "text/plain")
        finally:
            BUSY.release()
        self.reply(200, result, "text/plain")


if __name__ == "__main__":
    print("Open http://127.0.0.1:8060", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8060), App).serve_forever()
