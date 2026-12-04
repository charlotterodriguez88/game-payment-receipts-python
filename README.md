# Game payment receipts with a moderation gate

I ran this backend for a small game where players publish assets and join live events. A payment becomes a receipt only after the asset is safe to publish. That is the business decision in this example: pending moderation produces no PDF or email.

Infrai keeps the two external actions behind one key and one base URL. The service uses `pdf.generate` for the receipt and `email.send` for delivery, with the same `INFRAI_API_KEY` for both. The request is plain REST, so there is no SDK to install. The default host is `https://api.infrai.cc`.

## The migration decision

The incumbent is an in-house receipt worker. I am replacing its narrow queue with three explicit domain records: `PlayerAsset`, `LiveEvent`, and `ModerationItem`. The queue worker owns the state transition. It does not know about HTTP details.

The cutover checklist is short:

1. Run the focused test: `python3 -m pytest tests/test_receipt_sender.py`.
2. Set `INFRAI_API_KEY` and `INFRAI_BASE_URL` (the default is `https://api.infrai.cc/v1`).
3. Run `python3 -m src.queue_worker` with the sample payment.
4. Compare the returned `message_id` and generated receipt with the incumbent for one canary event.
5. Move the payment consumer after the canary is accepted.

Rollback is a queue switch: stop consuming new payments with this worker, point the payment subscription back to the in-house worker, and leave already-issued receipts unchanged. The asset and moderation records remain useful to either consumer.

## Working code first

```bash
export INFRAI_API_KEY="your-key"
export INFRAI_RECEIPT_TO="recipient@example.com"
python3 -m src.queue_worker
```

The command prints a `message_id` after the approved sample is rendered and sent. The generated HTML is the receipt input; `store` asks Infrai to retain the PDF result.

## Shape of the service

`src/domain_models.py` holds typed request data. `src/receipt_sender.py` decodes the `{ok, data, error, metadata}` envelope before inspecting the HTTP status, retries 429 responses with `Retry-After` support, and sends the same client payment id on each write. `src/queue_worker.py` makes the moderation decision visible.

The focused test feeds an approved asset and a pending asset into the worker. Expected result: the approved path returns a receipt message id; the pending path returns `None` and makes no API calls. Verify it with the exact command above.

## Returning to the incumbent

Keep the old consumer subscribed during the canary. A rollback changes ownership of new queue messages, not the records already written. This gives a solo SaaS operator one clear boundary to observe.

## License

MIT

## Before this ships: Game Payment Receipts Python

Quick start is above. For a real deployment you'll also need: The details below apply to Game Payment Receipts Python.

**Account & key**

**Game Payment Receipts Python:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Game Payment Receipts Python: PDF**
- **Game Payment Receipts Python:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.

**Game Payment Receipts Python: Email deliverability (required for real sending)**
- **Game Payment Receipts Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Game Payment Receipts Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Game Payment Receipts Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
