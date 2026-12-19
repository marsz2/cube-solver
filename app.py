import os
import time
from collections import defaultdict

from flask import Flask, jsonify, render_template, request

import cube
import vision

app = Flask(__name__, static_folder="public", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024

_hits = defaultdict(list)


def limited(limit=30, window=600):
    """Tiny in-memory rate limit for vision calls (per instance; add a real one for production)."""
    ip = (request.headers.get("x-forwarded-for", "").split(",")[0].strip()
          or request.remote_addr or "?")
    now = time.time()
    _hits[ip] = [t for t in _hits[ip] if now - t < window]
    if len(_hits[ip]) >= limit:
        return True
    _hits[ip].append(now)
    return False


def err(msg, code=422):
    return jsonify(error=msg), code


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/healthz")
def health():
    return "ok"


@app.post("/api/read")
def api_read():
    kind = request.form.get("kind")
    f = request.files.get("image")
    if kind not in vision.PROMPTS or not f:
        return err("Send an 'image' file and kind=corner|bottom.", 400)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return err("Server has no ANTHROPIC_API_KEY configured.", 503)
    if limited():
        return err("Too many requests, please try again in a few minutes.", 429)
    try:
        return jsonify(vision.read_photo(kind, f.read()))
    except Exception as e:  # noqa: BLE001
        return err(f"Could not read this photo: {e}")


@app.post("/api/assemble")
def api_assemble():
    try:
        p = request.get_json(force=True)["photos"]
        net, verified = cube.assemble(p[0], p[1], p[2])
    except cube.CubeError as e:
        return err(str(e))
    except Exception:  # noqa: BLE001
        return err("Invalid photo data.", 400)
    msg = "" if verified else cube.check(net)[1]
    return jsonify(net=net, verified=verified, message=msg)


@app.post("/api/solve")
def api_solve():
    try:
        net = request.get_json(force=True)["net"]
        return jsonify(moves=cube.solve(net))
    except cube.CubeError as e:
        return err(str(e))
    except Exception:  # noqa: BLE001
        return err("Invalid cube data.", 400)


if __name__ == "__main__":
    app.run(debug=True)
