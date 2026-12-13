from media_delivery import ship_and_search
from infrai_client import MediaJob


class RecordingClient:
    def __init__(self):
        self.calls = []

    def call(self, method, path, payload=None, query=None):
        self.calls.append((method, path, payload, query))
        if path == "/v1/account/whoami":
            return {"key_id": "creator-key"}
        return {"items": ["event"]}


def test_job_events_are_searchable_under_one_trace():
    client = RecordingClient()
    job = MediaJob("asset-1", "creator-1", "job-1", "test", "trace-1")

    result = ship_and_search(job, client)

    ingest = client.calls[0]
    assert ingest[0:2] == ("POST", "/v1/logs/ingest")
    assert len(ingest[2]["entries"]) == 3
    assert ingest[2]["idempotency_key"] == "media-job:job-1"
    assert client.calls[2][3] == {"service": "media-streaming", "trace_id": "trace-1", "limit": 20}
    assert result["credential"]["key_id"] == "creator-key"
