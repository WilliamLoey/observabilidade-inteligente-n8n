---
id: PROC-001
type: procedure
title: Incident investigation procedure
team: Technical Support
version: 1
---

# PROC-001 – How to investigate an incident

1. **Confirm the impact**: how many customers/users, since when, is there a workaround?
2. **Look for similar occurrences** in the ticket history for the last 30 days (same category, similar keywords). If there are 3 or more, treat it as a *recurring failure* and open a problem (not just an incident).
3. **Check the matching runbook** (RB-001 to RB-005). If there is no runbook, record "no knowledge base" and bring in the specialist.
4. **Apply the documented fix**; if it involves an action with external impact, request approval (POL-001).
5. **Communicate** with the customer in plain language: what happened, what was done, next step.
6. **Record** the root cause, solution and resolution time. Update the runbook if something new was learned.

## Tracked indicators
- Success rate of the triage flow executions.
- Average processing time per ticket.
- Percentage of tickets that needed human review.
- Percentage of answers with no context in the knowledge base (a sign of missing documentation).
- Agreement between the AI classification and the human review.
