"""The observable media workflow: ingest processing events, then search them."""

from __future__ import annotations

from typing import Any

from infrai_client import InfraiClient, MediaJob, media_log_entry


def ship_and_search(job: MediaJob, client: InfraiClient) -> dict[str, Any]:
    entries = [
        media_log_entry(job, "asset_ingested"),
        media_log_entry(job, "transcode_finished"),
        media_log_entry(job, "creator_delivery_ready"),
    ]
    client.call(
        "POST",
        "/v1/logs/ingest",
        {"entries": entries, "idempotency_key": f"media-job:{job.job_id}"},
    )  # logs.ingest
    identity = client.call("GET", "/v1/account/whoami")
    found = client.call(
        "GET",
        "/v1/logs/search",
        query={"service": "media-streaming", "trace_id": job.trace_id, "limit": 20},
    )
    return {"credential": identity, "events": found}


if __name__ == "__main__":
    job = MediaJob("asset-104", "creator-7", "job-104", "demo", "trace-104")
    result = ship_and_search(job, InfraiClient())
    print(f"found media events for {job.asset_id}: {result['events']}")
