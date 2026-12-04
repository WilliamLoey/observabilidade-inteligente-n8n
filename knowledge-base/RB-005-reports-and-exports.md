---
id: RB-005
type: runbook
title: Report not generated / empty export
team: Technical Support
default_severity: medium
version: 1
---

# RB-005 – Report not generated or empty export

## Symptoms
- "I exported the report and it came out blank", "the PDF never arrives by email".

## Probable causes
1. Date filter outside the range that has data.
2. Reports *worker* stopped (`reports` queue with no consumers).
3. User permission without access to the module.

## Diagnosis
1. Reproduce with the same filter on a support account.
2. Check the `reports` queue (consumers > 0?).
3. Check the user's access profile.

## Corrective action
- Cause 1: explain the filter to the customer.
- Cause 2: restart the *worker* (`kubectl rollout restart deploy/reports-worker`) and reprocess.
- Cause 3: adjust the permission with approval from the account administrator.
