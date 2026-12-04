---
id: POL-001
type: policy
title: SLA, priority and escalation policy
team: All
version: 2
---

# POL-001 – SLA, priorities and escalation

## Priority definition
| Priority | Criteria | First response time | Resolution time (SLA) |
|---|---|---|---|
| Critical | System unavailable or many users unable to work; ongoing financial loss | 15 min | 2 h |
| High | Important feature with no workaround; wrongful charge | 1 h | 8 h |
| Medium | Feature with a workaround; question that blocks a process | 4 h | 24 h |
| Low | General question, suggestion, non-urgent sales request | 1 business day | 72 h |

## Rules
- A customer with clearly negative sentiment never gets **low** priority.
- Tickets mentioning "legal action", "lawyer", "consumer protection" (Procon) or "cancel immediately" go up one priority level.
- Recurrence (same customer, same problem within 7 days) goes up one priority level.

## Escalation
1. Critical: notify the on-call manager immediately and open a war room.
2. High with no response within 1 h: escalate to the team lead.
3. **Actions with external impact** (refunds above R$ 2,000, disabling a customer's integration, sending a mass communication) **require human approval before execution.**

## Closing
- Every closed ticket must have its *root cause* and *applied solution* filled in; these records feed the knowledge base.
