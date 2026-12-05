import sys, os
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

import socket
import threading
import time

import webview
from app import app

PORT = 5000


def run_server():
    app.run(host="0.0.0.0", port=PORT, debug=False, use_reloader=False)


def wait_for_server():
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", PORT), timeout=0.2):
                return
        except OSError:
            time.sleep(0.1)


if __name__ == "__main__":
    threading.Thread(target=run_server, daemon=True).start()
    wait_for_server()
    webview.create_window("Pickle Flow", f"http://127.0.0.1:{PORT}", width=1280, height=800)
    webview.start()