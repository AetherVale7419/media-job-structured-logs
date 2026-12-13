"""Small, typed-enough HTTP client for the two calls used by this example."""

from __future__ import annotations

import json
import os
import time
import urllib.parse
import urllib.error
import urllib.request
from typing import Any


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None):
        self.key = key or os.environ["INFRAI_API_KEY"]

    def call(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{BASE_URL}{path}"
        if query:
            url += "?" + urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
        body = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(
            url,
            data=body,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            method=method,
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status = response.status
                    raw = response.read()
                    retry_after = response.headers.get("Retry-After")
            except urllib.error.HTTPError as response:
                status = response.code
                raw = response.read()
                retry_after = response.headers.get("Retry-After")
            except urllib.error.URLError as exc:
                raise RuntimeError(f"transport error: {exc.reason}") from exc

            envelope = json.loads(raw.decode())
            if status == 429 and attempt < 3:
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "INFRAI_ERROR")), error, status)
            if status >= 500:
                raise RuntimeError(f"Infrai server response: {status}")
            return envelope.get("data") or {}
        raise RuntimeError("request retry limit reached")


def media_log_entry(job: "MediaJob", event: str, level: str = "info") -> dict[str, Any]:
    return {
        "level": level,
        "message": event,
        "service": "media-streaming",
        "environment": job.environment,
        "trace_id": job.trace_id,
        "context": {"asset_id": job.asset_id, "creator_id": job.creator_id, "job_id": job.job_id},
    }


class MediaJob:
    def __init__(self, asset_id: str, creator_id: str, job_id: str, environment: str, trace_id: str):
        self.asset_id = asset_id
        self.creator_id = creator_id
        self.job_id = job_id
        self.environment = environment
        self.trace_id = trace_id
