---
id: RB-001
type: runbook
title: Login failure / authentication unavailable
team: Technical Support
default_severity: critical
version: 2
---

# RB-001 – Login failure / authentication unavailable

## Symptoms
- Customers report "I can't log in", "the system is down", "error 500 on the login screen".
- Several users from the same company affected at the same time.
- Status dashboard shows a rise in 5xx errors on the `auth-api` service.

## Probable causes (by frequency)
1. Expired certificate or secret of the identity provider (OAuth/SSO).
2. Redis session store full (`maxmemory` reached).
3. Recent `auth-api` deploy with a pending database migration.
4. Lockout due to too many attempts (rate limit) after a mass password change.

## Diagnosis (10 minutes)
1. Check the status dashboard and the `auth-api 5xx > 5%` alert.
2. Run `kubectl logs deploy/auth-api --since=15m | grep -i error`.
3. Check `redis-cli info memory` → if `used_memory` ≥ `maxmemory`, it is cause 2.
4. Confirm the date of the last deploy in the pipeline.

## Corrective action
- Cause 1: renew the secret at the provider and update the `AUTH_CLIENT_SECRET` secret; restart `auth-api`.
- Cause 2: temporarily raise `maxmemory` and clear expired sessions (`SCAN` + `DEL sess:*` with expired TTL).
- Cause 3: run the pending migration or *roll back* the deploy.
- Cause 4: allowlist the IP/company in the WAF and guide the customer.

## Communication
- Critical incident: open a war room, update the status page every 30 min.
- Suggested reply to the customer: acknowledge the problem, say the technical team is working on it and give an estimated recovery time.

## Prevention
- Certificate expiry alert 15 days in advance.
- Monitor Redis memory (alert at 80%).

## History
- 2026-03-12: incident INC-0412, cause 1, 1h40 of downtime.
- 2026-07-03: incident INC-0587, cause 2, 25 min.
