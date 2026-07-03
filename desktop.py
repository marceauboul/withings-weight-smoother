"""Desktop entry point for the packaged Mac app.

Starts the Flask server on a fixed local port, opens the dashboard in the
user's default browser, and shows a small menu-bar icon (Open / Quit).

The fixed port matters: the Withings OAuth redirect URL is registered against
it, so it must stay stable (http://localhost:8080/callback).

Set WWS_NO_MENUBAR=1 to run headless (used for build verification / CI).
"""

import os
import signal
import subprocess
import threading
import time
import webbrowser

PORT = int(os.environ.get("PORT", 8080))
# Use "localhost" (not 127.0.0.1) so the browser host matches the OAuth
# redirect_uri (http://localhost:8080/callback). They are different cookie
# hosts, and a mismatch drops the session cookie -> OAuth "state mismatch".
URL = f"http://localhost:{PORT}"

# Marker in our process command line so we can recognize our own instances.
APP_MARKER = "withingsweightsmoother"


def _quit_stale_instances():
    """Quit any other running instance of this app and free the port.

    Launching a second copy used to leave the old one squatting on the port,
    so the browser kept getting served the old build. Now a fresh launch takes
    over: we SIGTERM any *other* process whose command line looks like this app.
    Only our own app is matched, so unrelated servers are never touched.
    """
    me = os.getpid()
    try:
        out = subprocess.check_output(["ps", "-Ao", "pid=,command="],
                                      text=True, stderr=subprocess.DEVNULL)
    except Exception:
        return
    killed = False
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        pid_s, cmd = parts
        try:
            pid = int(pid_s)
        except ValueError:
            continue
        if pid == me:
            continue
        if APP_MARKER in cmd.lower().replace(" ", ""):
            try:
                os.kill(pid, signal.SIGTERM)
                killed = True
            except OSError:
                pass
    if killed:
        time.sleep(1.5)  # let the OS release the port before we bind it


def _serve():
    from app import app
    # use_reloader=False: never fork a second process inside a bundle.
    app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False)


def _open_browser():
    time.sleep(1.5)  # give the server a moment to bind the port
    webbrowser.open(URL)


def main():
    _quit_stale_instances()  # take over the port from any older copy
    threading.Thread(target=_serve, daemon=True).start()
    _open_browser()

    if os.environ.get("WWS_NO_MENUBAR"):
        # Headless mode: keep the process alive so the server stays up.
        while True:
            time.sleep(3600)

    try:
        import rumps
    except Exception:
        # No menu bar available — fall back to staying alive silently.
        while True:
            time.sleep(3600)

    class MenuBarApp(rumps.App):
        def __init__(self):
            super().__init__("⚖︎", quit_button=None)
            self.menu = [
                rumps.MenuItem("Open Dashboard", callback=self._open),
                None,
                rumps.MenuItem("Quit", callback=self._quit),
            ]

        def _open(self, _):
            webbrowser.open(URL)

        def _quit(self, _):
            rumps.quit_application()

    MenuBarApp().run()


if __name__ == "__main__":
    main()
