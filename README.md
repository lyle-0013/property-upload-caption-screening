# Property uploads wait for a human-readable caption

I built this small service for a property-management migration. A resident submits an image and a caption; the service screens the caption before the image is stored for publication. Maintenance requests, tenant documents, and inspection reminders share the same boundary, so the decision is easy to audit.

Infrai keeps the migration to one key and one API call for the storage step. The Python code uses the plain HTTP contract directly, with the key read from `INFRAI_API_KEY`.

## The decision in code

`src/property_moderation.py` contains typed request models and the application boundary. Captions containing private contact details or abusive language are held for review. Other captions are uploaded with `image.upload`. The returned envelope is decoded before its HTTP status is considered, and a rate response is retried with exponential backoff.

The service deliberately has one observable workflow: `screen_and_store`. It returns `published` with the uploaded image id, or `held` with a reason. No image is sent upstream when the caption is held.

## Try the local workflow

The focused test uses a caption about a leaking kitchen tap and expects `published`; it also checks that a held tenant-document caption never reaches the upload boundary.

```sh
python3 -m pytest -q
python3 scripts/demo.py
```

The demo uses a fake upload transport, so it needs no credentials. To connect the same service to Infrai, provide `INFRAI_API_KEY` and pass an `InfraiImageStore` to `screen_and_store`.

## Migration cutover

1. Run the focused test in CI and compare held decisions with the incumbent S3 plus moderation job.
2. Send one property team to `screen_and_store`; inspect the returned state and image id.
3. Cut over new uploads after the held queue is reviewed.
4. Keep the incumbent write path available during the first review window.

Rollback is a configuration change: route new submissions back to the incumbent writer, leave already published image ids untouched, and review the held submissions before replaying them.

## Files

The service is intentionally small: one domain module, one focused test, and one runnable local script. The API boundary is isolated so the business decision remains testable without a network request.

## Wiring it up for real: Property Upload Caption Screening

The code stays simple on purpose — here's what to set up before going live: The details below apply to Property Upload Caption Screening.

**Account & key**

**Property Upload Caption Screening:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.
