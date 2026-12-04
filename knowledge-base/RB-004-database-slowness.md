---
id: RB-004
type: runbook
title: Widespread slowness / saturated database
team: Technical Support
default_severity: high
version: 1
---

# RB-004 – Widespread slowness / saturated database

## Symptoms
- "The system is very slow", "reports take minutes", "the screen freezes when saving".
- p95 latency above 2 s; PostgreSQL CPU above 85%.

## Probable causes
1. Heavy query without an index triggered by a new report.
2. Delayed *vacuum* on large tables (`orders`, `events`).
3. Usage peak (e.g. Black Friday, month-end closing).
4. Exhausted connections in the *pool* (`too many connections`).

## Diagnosis
1. `select * from pg_stat_activity where state <> 'idle' order by query_start;` → long-running queries.
2. `select relname, n_dead_tup from pg_stat_user_tables order by 2 desc limit 10;`
3. Check the active connections chart.

## Corrective action
- Cause 1: cancel the query (`pg_cancel_backend`), create the missing index.
- Cause 2: `vacuum analyze` the table.
- Cause 3: temporarily scale out read replicas.
- Cause 4: increase the PgBouncer pool and look for leaked connections.

## Prevention
- Query review for every new report before deploy.
