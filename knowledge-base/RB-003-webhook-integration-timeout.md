---
id: RB-003
type: runbook
title: Integration/webhook error or timeout
team: Technical Support
default_severity: high
version: 1
---

# RB-003 – Integration or webhook error / timeout

## Symptoms
- Customer says "orders are not reaching the ERP", "the integration stopped", "webhook returning 504".
- Event queue backlog above 1,000 messages.

## Probable causes
1. Customer endpoint down or slow (> 10 s).
2. Authentication change (customer token expired).
3. Rate limit (429) on the partner API.
4. *Payload* change in a recent release.

## Diagnosis
1. Check the webhook delivery log (`/admin/webhooks/<id>/deliveries`): status and response time.
2. Test the customer endpoint with `curl -m 10`.
3. Check whether the customer token is valid on the *Integrations* screen.

## Corrective action
- Cause 1: pause deliveries, ask the customer to fix the endpoint, reprocess the queue with the *Resend failures* button.
- Cause 2: request a new token from the customer and update it.
- Cause 3: reduce the *batch* size and apply exponential *backoff*.
- Cause 4: *roll back* the release and open a bug for the product team.

## Prevention
- *Dead-letter queue* with an alert when it exceeds 100 events.
