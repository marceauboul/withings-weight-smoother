"""Withings Body Composition Smoother — a tiny local web app.

Run from source:  python app.py   (then open http://localhost:8080)
Packaged app:     launched by desktop.py, which starts this and opens a browser.
"""

import os
import secrets

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session

import config
import withings
from demo_data import generate_demo_data

load_dotenv()

# template_folder is resolved so it works both from source and inside a bundle.
def _load_or_create_secret_key():
    """Stable key for signing the session cookie that carries the OAuth `state`.

    Persisted so restarting the app mid-login doesn't invalidate the session
    cookie (which would surface as an OAuth "state mismatch")."""
    env = os.environ.get("FLASK_SECRET_KEY")
    if env:
        return env
    path = os.path.join(config.config_dir(), "secret_key")
    try:
        if os.path.exists(path):
            with open(path) as f:
                key = f.read().strip()
                if key:
                    return key
        key = secrets.token_hex(32)
        with open(path, "w") as f:
            f.write(key)
        return key
    except OSError:
        return secrets.token_hex(32)  # fall back to an in-memory key


app = Flask(__name__, template_folder=config.resource_path("templates"))
app.secret_key = _load_or_create_secret_key()

# Set WITHINGS_DEMO=1 to explore the dashboard with synthetic data (no account).
DEMO = os.environ.get("WITHINGS_DEMO") == "1"


@app.route("/")
def index():
    return render_template(
        "index.html",
        authenticated=(DEMO or withings.is_authenticated()),
        configured=withings.has_credentials(),
        redirect_uri=withings.get_redirect_uri(),
        demo=DEMO,
    )


@app.route("/settings", methods=["POST"])
def settings():
    """Save the Withings API keys entered on the first-time setup screen."""
    client_id = request.form.get("client_id", "").strip()
    client_secret = request.form.get("client_secret", "").strip()
    if not client_id or not client_secret:
        return "Both Client ID and Client Secret are required.", 400
    withings.save_credentials(client_id, client_secret)
    return redirect("/")


@app.route("/login")
def login():
    state = secrets.token_urlsafe(16)
    session["oauth_state"] = state
    return redirect(withings.get_authorize_url(state))


@app.route("/callback")
def callback():
    # CSRF protection: the state we get back must match the one we sent.
    if request.args.get("state") != session.get("oauth_state"):
        return "State mismatch — please start the connection again.", 400

    error = request.args.get("error")
    if error:
        return f"Authorization failed: {error}", 400

    code = request.args.get("code")
    if not code:
        return "No authorization code was returned by Withings.", 400

    try:
        withings.exchange_code(code)
    except Exception as exc:  # noqa: BLE001 - surface any setup error to the user
        return f"Could not exchange the code for a token: {exc}", 500

    return redirect("/")


@app.route("/logout")
def logout():
    withings.clear_tokens()
    session.clear()
    return redirect("/")


@app.route("/api/data")
def api_data():
    if DEMO:
        return jsonify({"measurements": generate_demo_data(), "demo": True})
    if not withings.is_authenticated():
        return jsonify({"error": "not_authenticated"}), 401
    try:
        measurements = withings.get_measurements()
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": str(exc)}), 500
    return jsonify({"measurements": measurements})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"\n  Withings Body Composition Smoother running at http://localhost:{port}\n")
    # host=127.0.0.1 keeps this bound to your own machine only.
    app.run(host="127.0.0.1", port=port, debug=False)
