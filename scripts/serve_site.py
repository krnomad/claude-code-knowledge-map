from __future__ import annotations

import argparse
import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


def resolve_request_path(root: Path, request_path: str) -> Path:
    resolved_root = root.resolve(strict=True)
    clean_path = unquote(urlsplit(request_path).path).lstrip("/")
    candidate = (resolved_root / clean_path).resolve()

    if not candidate.is_relative_to(resolved_root):
        raise ValueError("request path resolves outside the site root")
    if candidate.is_file():
        return candidate
    if candidate.is_dir() and (candidate / "index.html").is_file():
        return candidate / "index.html"
    return resolved_root / "index.html"


def build_handler(root: Path) -> type[BaseHTTPRequestHandler]:
    class SiteHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self._serve(include_body=True)

        def do_HEAD(self) -> None:
            self._serve(include_body=False)

        def _serve(self, *, include_body: bool) -> None:
            if urlsplit(self.path).path == "/healthz":
                payload = json.dumps({"status": "ok"}).encode()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if include_body:
                    self.wfile.write(payload)
                return

            try:
                file_path = resolve_request_path(root, self.path)
                payload = file_path.read_bytes()
            except (FileNotFoundError, ValueError):
                self.send_error(HTTPStatus.NOT_FOUND)
                return

            content_type, _ = mimetypes.guess_type(file_path.name)
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", content_type or "application/octet-stream")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if include_body:
                self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            print(f"{self.address_string()} - {format % args}")

    return SiteHandler


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve the built Claude Code knowledge map")
    parser.add_argument("--root", type=Path, default=Path("web/dist"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=4174)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = args.root.resolve(strict=True)
    server = ThreadingHTTPServer((args.host, args.port), build_handler(root))
    print(f"Serving {root} on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
