# Triage

A review queue for support tickets. Agents filter and sort a large ticket queue, open a ticket, see an AI-suggested priority and routing with its reasoning, and accept, override, or escalate it.

> **Status:** In progress. See the [milestones](../../milestones) for the build plan.

## Features

- **Queue:** a virtualized table of ~10,000 seeded tickets with column sorting, multi-filter (status, priority, category, assignee, date), and **saved views** (named filter and sort combinations stored server-side).
- **Detail drawer:** the full ticket, its activity history, and the AI panel.
- **AI suggestions:** a suggested priority and team, a confidence level, and short reasons that each cite a specific ticket field. Agents accept or override (with a reason) in one click, and every decision is logged so the AI's agreement rate can be measured.
- **Optimistic updates:** status and assignee changes show in the table instantly and roll back with a toast if the API rejects them.

## Stack

| Layer    | Tools                                                                                                                                  |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Frontend | Next.js (App Router), TypeScript, TanStack Query, TanStack Table, TanStack Virtual, typed client generated from the API's OpenAPI spec |
| Backend  | Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic, PostgreSQL                                                        |
| AI       | Anthropic API with tool use for structured output                                                                                      |
| Tooling  | uv, Ruff, pytest, httpx, Docker Compose                                                                                                |
| Ops      | Sentry (frontend and backend, connected tracing), GitHub Actions                                                                       |

## Repository layout

```
api/    FastAPI service (managed with uv)
web/    Next.js frontend
```

## Running locally

_Setup instructions will be added as each part is built._

## Decisions and trade-offs

### Cursor-Based Pagination

This project implements cursor-based (keyset) pagination, which uses an opaque base64-encoded cursor and sorting on a chosen column with `id` as a tiebreaker.

With offset-based pagination, Postgres reads then discards preceding rows. Any rows inserted or deleted between requests shift every later page and clients can have missing or duplicated rows. A keyset query goes straight to its starting point in the index (once indexes are added).

Unassigned rows ("assignee" hasn't been set) sort with "" as the assignee, and will come first in ascending order.

Fetching `limit + 1` means that there is no empty page at the end of the results.

### Trade-Offs

- Clients can't jump straight to page N. They can only page forward.
- A ticket whose sort-by value gets changed in between requests can get missed or appear twice.
- Changing the sort invalidates the cursor (the API returns 422).

## Possible extensions

- Real-time collaboration (presence and live updates when two agents view the same ticket)
- Authentication (currently a hardcoded user picker by design)
