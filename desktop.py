"""ADU.EDU.ET Windows desktop launcher."""
import threading
import time
import webview
from app import app, init_db


def run_server():
    app.run(host="127.0.0.1", port=5187, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    init_db()
    threading.Thread(target=run_server, daemon=True).start()
    time.sleep(1.2)
    webview.create_window(
        "ADU.EDU.ET | Learning Platform",
        "http://127.0.0.1:5187",
        width=1280,
        height=820,
        min_size=(900, 600),
    )
    webview.start()
