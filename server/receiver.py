#!/usr/bin/env python3
"""Receive niwface JSON recording batches and store one JSON file per record."""

from __future__ import annotations

import hmac
import json
import os
import tempfile
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse


MAX_BODY_BYTES = 2 * 1024 * 1024
MAX_RECORDS_PER_BATCH = 30
WRITE_LOCK = Lock()


class Receiver(BaseHTTPRequestHandler):
    server_version = "NiwfaceReceiver/1.0"

    @property
    def output_directory(self) -> Path:
        return self.server.output_directory  # type: ignore[attr-defined]

    @property
    def configured_token(self) -> str:
        return self.server.configured_token  # type: ignore[attr-defined]

    def do_GET(self) -> None:
        if urlparse(self.path).path != "/health":
            self.send_error(404, "Not found")
            return
        self._send_json(200, {"status": "ok"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/recordings":
            self.send_error(404, "Not found")
            return
        supplied_token = self.headers.get("Authorization", "")
        expected_token = f"Bearer {self.configured_token}"
        if not hmac.compare_digest(supplied_token.encode("utf-8"), expected_token.encode("utf-8")):
            self.send_error(401, "Unauthorized")
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415, "Content-Type must be application/json")
            return
        try:
            content_length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            content_length = -1
        if content_length < 0 or content_length > MAX_BODY_BYTES:
            self.send_error(413, "Invalid or oversized request body")
            return

        try:
            payload = json.loads(self.rfile.read(content_length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_error(400, "Malformed JSON")
            return
        records = payload.get("records") if isinstance(payload, dict) else None
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            self.send_error(400, "Unsupported schema version")
            return
        if not isinstance(records, list) or not 1 <= len(records) <= MAX_RECORDS_PER_BATCH:
            self.send_error(400, "Expected 1 to 30 records")
            return
        if any(not isinstance(record, dict) for record in records):
            self.send_error(400, "Each record must be a JSON object")
            return

        try:
            record_ids = [str(uuid.UUID(str(record.get("uuid", "")))) for record in records]
        except (ValueError, AttributeError):
            self.send_error(400, "Each record must contain a valid uuid")
            return
        if len(set(record_ids)) != len(record_ids):
            self.send_error(400, "Duplicate record IDs in batch")
            return

        try:
            with WRITE_LOCK:
                self.output_directory.mkdir(parents=True, exist_ok=True)
                for record_id, record in zip(record_ids, records):
                    self._write_record(record_id, record)
        except OSError:
            self.send_error(500, "Could not store recordings")
            return

        self._send_json(200, {"accepted": len(records)})

    def _write_record(self, record_id: str, record: dict) -> None:
        destination = self.output_directory / f"{record_id}.json"
        descriptor, temporary_name = tempfile.mkstemp(prefix=".record-", suffix=".tmp", dir=self.output_directory)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as temporary_file:
                json.dump(record, temporary_file, ensure_ascii=False, separators=(",", ":"))
                temporary_file.write("\n")
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_name, destination)
        finally:
            try:
                os.unlink(temporary_name)
            except FileNotFoundError:
                pass

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string: str, *args: object) -> None:
        # Keep logs free of payloads, subject IDs, and authorization headers.
        super().log_message(format_string, *args)


def main() -> None:
    token = os.environ.get("NIWFACE_TOKEN", "")
    if len(token) < 16:
        raise SystemExit("Set NIWFACE_TOKEN to a random secret of at least 16 characters.")
    output_directory = Path(os.environ.get("NIWFACE_OUTPUT_DIR", "received-recordings")).resolve()
    host = os.environ.get("NIWFACE_HOST", "0.0.0.0")
    port = int(os.environ.get("NIWFACE_PORT", "8080"))

    server = ThreadingHTTPServer((host, port), Receiver)
    server.output_directory = output_directory  # type: ignore[attr-defined]
    server.configured_token = token  # type: ignore[attr-defined]
    print(f"Receiving niwface recordings on http://{host}:{port}/recordings")
    print(f"Writing JSON files to {output_directory}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping receiver.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
