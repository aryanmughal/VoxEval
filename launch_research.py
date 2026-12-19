"""Windows-friendly launcher for this checkout. Never starts the original project."""
from pathlib import Path
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
WEB = "http://127.0.0.1:3157"
API = "http://127.0.0.1:8157"
FRONT = ROOT / "frontend"


def busy(port):
    with socket.socket() as sock:
        sock.settimeout(.2)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def healthy():
    try:
        with urllib.request.urlopen(WEB+"/backend-api/api/v1/drive/cases",timeout=12) as res:
            return json.load(res).get("protocol")=="drive-1.0"
    except (ValueError, OSError):
        return False


def show():
    print("VoxEval Research ready at",WEB+"/drive",flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(WEB+"/drive")


def main():
    if busy(3157) and healthy():
        show()
        return
    if busy(3157) or busy(8157):
        raise RuntimeError("A research port is occupied. Close the other research launcher first.")
    node=shutil.which("node")
    if not node or not (FRONT / "node_modules/next/dist/bin/next").exists():
        raise RuntimeError("Install Node and run npm ci in frontend. See README.md.")
    env=dict(os.environ, NEXT_TELEMETRY_DISABLED="1", BACKEND_API_BASE_URL=API,
             NEXT_PUBLIC_API_BASE_URL=API, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    command=[node,"node_modules/next/dist/bin/next"]
    if not (FRONT / ".next/BUILD_ID").is_file() or "--build" in sys.argv:
        subprocess.run(command+["build"],cwd=FRONT,env=env,check=True)
    children=[]
    try:
        children.append(subprocess.Popen([sys.executable,"-B","research_server.py"],cwd=ROOT,env=env))
        children.append(subprocess.Popen(command+["start","--hostname","127.0.0.1","--port","3157"],cwd=FRONT,env=env))
        for _ in range(200):
            if any(p.poll() is not None for p in children):
                raise RuntimeError("One of the local servers stopped. See its output above.")
            if busy(3157) and busy(8157) and healthy():
                break
            time.sleep(.6)
        else:
            raise RuntimeError("Startup timed out.")
        show()
        print("Keep this window open. Ctrl+C stops both research servers.",flush=True)
        while all(p.poll() is None for p in children):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in children:
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=15)


if __name__=="__main__":
    main()
