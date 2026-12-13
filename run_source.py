"""Start the built web UI and source backend on one local port."""
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

root = Path(__file__).resolve().parent
dist = root / "BillNote_frontend" / "dist"
if not (root / "runtime-paths.json").is_file():
    sys.exit("Missing runtime-paths.json in the BiliNote source directory.")
os.chdir(root / "backend")
sys.path.insert(0, os.getcwd())
os.environ["BACKEND_PORT"] = "8484"
address = ("127.0.0.1", 8484)
url = "http://127.0.0.1:8484/"


def ready():
    try:
        with socket.create_connection(address, timeout=0.5):
            return True
    except OSError:
        return False


def open_when_ready():
    for _ in range(100):
        if ready():
            webbrowser.open(url)
            return
        time.sleep(0.5)


if __name__ == "__main__":
    show = "--no-browser" not in sys.argv
    if ready():
        print("Port 8484 already in use.", url)
        if show:
            webbrowser.open(url)
        sys.exit(0)
    if not (dist / "index.html").exists():
        sys.exit("Build BillNote_frontend first (pnpm run build).")
    import uvicorn
    from fastapi.responses import HTMLResponse
    from fastapi.staticfiles import StaticFiles
    from main import app

    @app.get("/", include_in_schema=False)
    @app.get("/onboarding", include_in_schema=False)
    @app.get("/settings", include_in_schema=False)
    @app.get("/settings/{path:path}", include_in_schema=False)
    def home():
        html = (dist / "index.html").read_text("utf8")
        return HTMLResponse(html.replace("<head>", '<head><base href="/">'))

    app.mount("/", StaticFiles(directory=dist), name="web")
    if show:
        threading.Thread(target=open_when_ready, daemon=True).start()
    uvicorn.run(app, host=address[0], port=address[1], access_log=False)
