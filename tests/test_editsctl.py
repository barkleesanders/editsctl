#!/usr/bin/env python3
"""Tests for editsctl against a mock Edits MCP server (stdlib only).

Covers: initialize + session id, tools/list pagination, tools/call,
SSE responses, auth rejection (401 -> exit 4), unreachable (exit 3),
doctor negative path, export settings trap fields, stage+import.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

EDITSCTL = Path(__file__).resolve().parent.parent / "editsctl"
CALLS = []


class MockEdits(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        CALLS.append(body)
        if self.headers.get("Authorization") != "Bearer test-token":
            self.send_response(401)
            self.end_headers()
            self.wfile.write(b'{"error":"unauthorized"}')
            return
        method = body.get("method")
        if method == "notifications/initialized":
            self.send_response(202)
            self.end_headers()
            return
        if method == "initialize":
            result = {"protocolVersion": "2025-03-26",
                      "serverInfo": {"name": "mock-edits", "version": "460.0"}}
            self._send(body, result, session="sess-123")
        elif method == "tools/list":
            cursor = (body.get("params") or {}).get("cursor")
            if not cursor:
                self._send(body, {"tools": [{"name": "appState"},
                                            {"name": "projects"}],
                                  "nextCursor": "page2"})
            else:
                self._send(body, {"tools": [{"name": "addMedia"},
                                            {"name": "export"},
                                            {"name": "exportStatus"},
                                            {"name": "setExportSettings"}]})
        elif method == "tools/call":
            name = body["params"]["name"]
            args = body["params"].get("arguments") or {}
            if name == "appState":
                payload = {"screen": "editor", "projectName": "mock"}
            elif name == "projects":
                payload = [{"id": 1, "name": "mock"}]
            elif name == "export":
                Path(args["path"]).write_bytes(b"\x00" * 2048)
                payload = {"started": True}
            elif name == "exportStatus":
                payload = {"status": "complete"}
            elif name == "boom":
                self._send(body, {"isError": True, "content": [
                    {"type": "text", "text": "kaboom"}]})
                return
            else:
                payload = {"ok": True, "tool": name, "args": args}
            # Exercise SSE framing on one path.
            if name == "projects":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                msg = {"jsonrpc": "2.0", "id": body["id"], "result": {
                    "content": [{"type": "text",
                                 "text": json.dumps(payload)}]}}
                self.wfile.write(f"event: message\ndata: {json.dumps(msg)}\n\n".encode())
                return
            self._send(body, {"content": [{"type": "text",
                                           "text": json.dumps(payload)}]})
        else:
            self._send(body, {}, error={"code": -32601, "message": "nope"})

    def _send(self, req, result, session=None, error=None):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        if session:
            self.send_header("Mcp-Session-Id", session)
        self.end_headers()
        msg = {"jsonrpc": "2.0", "id": req.get("id")}
        msg["error" if error else "result"] = error or result
        self.wfile.write(json.dumps(msg).encode())


def run(url, *argv, token="test-token"):
    env = dict(os.environ, EDITS_TOKEN=token, HOME=tempfile.mkdtemp())
    return subprocess.run(
        [sys.executable, str(EDITSCTL), "--url", url, *argv],
        capture_output=True, text=True, env=env, timeout=30)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), MockEdits)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/mcp"
    failures = []

    def check(label, cond, detail=""):
        print(("PASS " if cond else "FAIL ") + label + (f" {detail}" if detail and not cond else ""))
        if not cond:
            failures.append(label)

    r = run(url, "doctor")
    d = json.loads(r.stdout)
    check("doctor reachable", r.returncode == 0 and d["server_reachable"], r.stdout + r.stderr)
    check("doctor screen+tools", d["screen"] == "editor" and d["tool_count"] == 6, str(d))

    r = run(url, "tools", "--names")
    check("tools pagination", json.loads(r.stdout)["count"] == 6, r.stdout)

    r = run(url, "projects")
    check("SSE response parsed", json.loads(r.stdout)[0]["name"] == "mock", r.stdout)

    r = run(url, "status")
    check("status trimmed", json.loads(r.stdout)["screen"] == "editor", r.stdout)

    r = run(url, "call", "boom")
    check("tool error exit 5", r.returncode == 5, str(r.returncode))

    r = run(url, "doctor", token="wrong")
    check("auth exit 4 in report", json.loads(r.stdout)["server_reachable"] is False, r.stdout)
    r = run(url, "status", token="wrong")
    check("auth exit 4", r.returncode == 4, str(r.returncode) + r.stderr)

    r = run("http://127.0.0.1:1/mcp", "status")
    check("unreachable exit 3", r.returncode == 3, str(r.returncode) + r.stderr)

    # export: settings trap fields + file verification (HOME is temp, so
    # ~/Movies is inside it)
    home = Path(tempfile.mkdtemp())
    env = dict(os.environ, EDITS_TOKEN="test-token", HOME=str(home))
    r = subprocess.run([sys.executable, str(EDITSCTL), "--url", url,
                        "export", "out.mp4", "--wait", "10"],
                       capture_output=True, text=True, env=env, timeout=30)
    d = json.loads(r.stdout)
    check("export file verified", r.returncode == 0 and d["file_present"]
          and d["bytes"] == 2048, r.stdout + r.stderr)
    settings = [c for c in CALLS if c.get("method") == "tools/call"
                and c["params"]["name"] == "setExportSettings"][-1]["params"]["arguments"]
    check("export settings complete",
          all(k in settings for k in ("resolutionType", "aspectRatio", "quality")),
          str(settings))

    # import: stages into ~/Movies/edits-stage then addMedia with abs path
    src = home / "clip.mp4"
    src.write_bytes(b"x" * 100)
    r = subprocess.run([sys.executable, str(EDITSCTL), "--url", url,
                        "import", str(src)],
                       capture_output=True, text=True, env=env, timeout=30)
    check("import ok", r.returncode == 0, r.stdout + r.stderr)
    add = [c for c in CALLS if c.get("method") == "tools/call"
           and c["params"]["name"] == "addMedia"][-1]["params"]["arguments"]
    check("import staged under Movies",
          "/Movies/edits-stage/clip.mp4" in add["path"], str(add))

    server.shutdown()
    print(f"\n{len(failures)} failures" if failures else "\nALL PASS")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
