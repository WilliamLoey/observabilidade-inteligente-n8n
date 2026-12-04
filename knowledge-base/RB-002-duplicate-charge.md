---
id: RB-002
type: runbook
title: Duplicate charge or wrong amount on the invoice
team: Billing
default_severity: high
version: 1
---

# RB-002 – Duplicate charge or wrong amount

## Symptoms
- Customer says they were charged twice on their card or received two bank slips in the same month.
- Amount different from the subscribed plan.

## Probable causes
1. Payment gateway *retry* after a *timeout* (charge processed twice).
2. Plan change mid-cycle without the prorated adjustment.
3. Expired coupon or discount not renewed.

## Diagnosis
1. Find the customer in the billing dashboard by email.
2. Check the *Transactions* tab for two entries with the same `order_id` or less than 5 min apart (cause 1).
3. Review the plan change history (cause 2).

## Corrective action
- Cause 1: refund the second transaction from the gateway dashboard (5 to 10 business days for the customer to see the credit) and record the refund ID on the ticket.
- Cause 2: issue a prorated credit note.
- Cause 3: reapply the discount and state its validity.
- **Refunds above R$ 2,000 require approval from the billing manager.**

## Suggested reply
Apologize, confirm that the refund was requested, give the timeframe and the refund ID.

## Prevention
- Idempotency key on every gateway call.
