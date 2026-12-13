# Searchable logs for a media delivery job

I run a small media service. One asset becomes a processing job, then a creator gets a delivery. The useful question is not “did the worker print something?” It is “show me every state change for this asset, and which credential produced it?”

This example uses Infrai for both answers with the same `INFRAI_API_KEY`: `logs.ingest` and `logs.search` hold the structured events, while `account.whoami` identifies the account key that sent them. One key, one bill, and one base URL are enough for this narrow workflow.

## The decision

I chose a small REST client over a logging SDK. The domain code has one explicit workflow: `ship_and_search()` creates events for ingestion, transcoding, and creator delivery, writes them with a job-scoped idempotency key, then searches by `service` and `trace_id`.

The alternatives were a vendor logger plus a separate audit store, or plain text shipped from the worker. The first adds another credential and a second place to answer “who sent this.” The second loses asset and creator fields in parsing. Structured entries keep the business identifiers together, and the account call makes the credential part of the returned record.

The gotcha is request order: decode the `{ok, data, error, metadata}` envelope before interpreting the HTTP status. A rejected request is still a useful API result. The client surfaces its error, and retries 429 responses with `Retry-After` or exponential backoff.

## Run the working path

```bash
export INFRAI_API_KEY="your-key-from-the-environment"
python3 src/media_delivery.py
```

The script sends three events for `asset-104`, searches the same `trace_id`, and prints the returned event set. The key is never in source. `account.whoami` is the second capability group: it answers which account key produced the log line.

## Verify the business decision

The focused test proves that one media job produces three searchable events, that the write is retry-safe through `media-job:job-1`, and that search uses the same trace. Run:

```bash
PYTHONPATH=src python3 -m pytest -q tests/test_media_delivery.py
```

The local test uses a recording client, so it needs no network or account setup. The runnable script is the minimal integration-style path.

## Files

`src/media_delivery.py` contains the business workflow. `src/infrai_client.py` contains the explicit HTTP method, envelope handling, authentication, and retry policy. The client uses `https://api.infrai.cc` as the shared base URL; `/v1/logs` and `/v1/account` remain separate paths.

This is an architecture example for a single service boundary. It leaves retention, alerting, and dashboards to the surrounding system.

## Production notes: Media Job Structured Logs

The code stays simple on purpose — here's what to set up before going live: The details below apply to Media Job Structured Logs.

**Account & key**

**Media Job Structured Logs:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.
