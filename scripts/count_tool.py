"""Count crossings by hand, in the browser. Needs only Python, no packages.

py scripts/count_tool.py          (Windows)
python3 scripts/count_tool.py     (Linux)

The tool shows the video and your own marks. It cannot show results: it never opens the boxes, the
paths or the published data. Marks are saved after every change. Stop it with Ctrl+C.
"""

import argparse
import csv
import hashlib
import io
import json
import re
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDER = ["B_D1", "C_D1", "A_D1", "M_D8"]  # practice first, then smallest download first
LINES = ["free_1", "queue"]
COLUMNS = ["line", "frame", "along_px", "direction", "motorcycle", "unsure"]


class Store:
    """Where views, drafts and locked counts live."""

    def __init__(self, root):
        self.work = Path(root) / "data" / "work"
        self.drafts = self.work / "human"
        self.locked = Path(root) / "results" / "human"

    def view(self, clip, line):
        path = self.work / clip / "views" / f"{line}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def draft(self, clip, line):
        path = self.drafts / f"{clip}_{line}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        return {"marks": [], "seen": 0, "seconds": 0}

    def is_locked(self, clip):
        return (self.locked / f"{clip}.lock.json").exists()

    def save(self, clip, line, draft):
        if self.is_locked(clip):
            raise PermissionError("This clip is locked.")
        info = self.view(clip, line)
        if info is None:
            raise ValueError("no such line")
        length = ((info["b"][0] - info["a"][0]) ** 2 + (info["b"][1] - info["a"][1]) ** 2) ** 0.5
        marks = [
            {
                "frame": min(max(int(m["frame"]), 0), info["frames"] - 1),
                "along_px": round(min(max(float(m["along_px"]), 0), length), 1),
                "direction": 1 if int(m["direction"]) >= 0 else -1,
                "motorcycle": bool(m["motorcycle"]),
                "unsure": bool(m["unsure"]),
            }
            for m in draft["marks"]
        ]
        clean = {
            "marks": sorted(marks, key=lambda m: m["frame"]),
            "seen": int(draft["seen"]),
            "seconds": int(draft["seconds"]),
        }
        self.drafts.mkdir(parents=True, exist_ok=True)
        path = self.drafts / f"{clip}_{line}.json"
        fresh = path.with_suffix(".tmp")
        fresh.write_text(json.dumps(clean, indent=1), encoding="utf-8")
        fresh.replace(path)  # never leaves a half-written file

    def lock(self, clip):
        """Write the CSV once, with a fingerprint. After that nothing can change it unnoticed."""
        if self.is_locked(clip):
            raise PermissionError("This clip is already locked.")
        views = {line: self.view(clip, line) for line in LINES}
        if None in views.values():
            raise ValueError("This clip is not ready.")
        if any(v["practice"] for v in views.values()):
            raise ValueError("Practice is not locked. Nothing is kept from it.")
        drafts = {line: self.draft(clip, line) for line in LINES}
        for line in LINES:
            if drafts[line]["seen"] < views[line]["frames"] - 1:
                raise ValueError(f"Watch {line} to the last frame first.")
        text = io.StringIO()
        table = csv.DictWriter(text, COLUMNS, lineterminator="\n")
        table.writeheader()
        for line in LINES:
            for m in drafts[line]["marks"]:
                row = {k: int(v) if isinstance(v, bool) else v for k, v in m.items()}
                table.writerow({"line": line, **row})
        data = text.getvalue().encode()
        self.locked.mkdir(parents=True, exist_ok=True)
        (self.locked / f"{clip}.csv").write_bytes(data)
        note = {
            "clip": clip,
            "locked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "sha256": hashlib.sha256(data).hexdigest(),
            "video_sha256": {line: views[line]["sha256"] for line in LINES},
            "minutes": {line: round(drafts[line]["seconds"] / 60, 1) for line in LINES},
        }
        (self.locked / f"{clip}.lock.json").write_text(json.dumps(note, indent=1), "utf-8")
        return note

    def tasks(self):
        found = []
        for clip in ORDER:
            for line in LINES:
                view, draft = self.view(clip, line), self.draft(clip, line)
                found.append(
                    {
                        "clip": clip,
                        "line": line,
                        "ready": view is not None,
                        "practice": clip == ORDER[0],
                        "locked": self.is_locked(clip),
                        "done": view is not None and draft["seen"] >= view["frames"] - 1,
                        "marks": len(draft["marks"]),
                    }
                )
        return found


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def answer(self, body, kind="application/json", status=200):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def known(self):
            """Only this computer, and only the clips and lines of this project."""
            host = self.headers.get("Host", "").split(":")[0]
            parts = self.path.strip("/").split("/")
            place_ok = len(parts) < 2 or parts[1] in ORDER
            place_ok = place_ok and (len(parts) < 3 or parts[2] in LINES)
            return parts if host in ("127.0.0.1", "localhost") and place_ok else None

        def do_GET(self):
            parts = self.known()
            if parts is None:
                self.answer({"error": "not allowed"}, status=403)
            elif parts == [""]:
                page = (ROOT / "web" / "count.html").read_bytes()
                self.answer(page, "text/html; charset=utf-8")
            elif parts == ["tasks"]:
                self.answer(store.tasks())
            elif parts[0] == "line" and len(parts) == 3 and store.view(*parts[1:]):
                view, draft = store.view(*parts[1:]), store.draft(*parts[1:])
                self.answer({**view, **draft, "locked": store.is_locked(parts[1])})
            elif parts[0] == "video" and len(parts) == 3 and store.view(*parts[1:]):
                path = store.work / parts[1] / "views" / f"{parts[2]}.mp4"
                self.answer(path.read_bytes(), "video/mp4")
            else:
                self.answer({"error": "not found"}, status=404)

        def do_POST(self):
            parts = self.known()
            if parts is None or self.headers.get("Content-Type") != "application/json":
                self.answer({"error": "not allowed"}, status=403)
                return
            try:
                size = min(int(self.headers.get("Content-Length", 0)), 2_000_000)
                body = json.loads(self.rfile.read(size) or b"{}")
                if parts[0] == "save" and len(parts) == 3:
                    store.save(parts[1], parts[2], body)
                    self.answer({"saved": True})
                elif parts[0] == "lock" and len(parts) == 2:
                    self.answer(store.lock(parts[1]))
                else:
                    self.answer({"error": "not found"}, status=404)
            except PermissionError as problem:
                self.answer({"error": str(problem)}, status=409)
            except (ValueError, KeyError, TypeError) as problem:
                self.answer({"error": str(problem)}, status=400)

        def log_message(self, *_):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser(description="Count crossings by hand")
    parser.add_argument("--port", type=int, default=8137)
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"\d+", str(args.port)) or args.port == 3000:
        raise SystemExit("Choose another port.")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(Store(args.root)))
    address = f"http://127.0.0.1:{args.port}"
    print(f"Counting tool: {address}   (stop with Ctrl+C, your marks are already saved)")
    if not args.no_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
