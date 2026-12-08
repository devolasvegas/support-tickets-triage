from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import ColumnElement, func, select, tuple_

from app import db
from app.models import Ticket
from app.pagination import (
    Cursor,
    decode_cursor,
    encode_cursor,
    restore_sort_by_value_type,
    serialize_sort_by_value_type,
)
from app.schemas import TicketPage, TicketQuery, TicketRead, TicketUpdate
from app.sla import recompute_sla_due_at

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("/{ticket_id}", response_model=TicketRead)
async def read_ticket(session: db.SessionDep, ticket_id: int) -> Ticket:
    ticket = await session.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")

    return ticket


@router.get("")
async def read_tickets(
    query: Annotated[TicketQuery, Query()],
    session: db.SessionDep,
) -> TicketPage:
    conditions: list[ColumnElement[bool]] = []

    if query.status is not None:
        conditions.append(Ticket.status.in_(query.status))

    if query.priority is not None:
        conditions.append(Ticket.priority.in_(query.priority))

    if query.plan_tier is not None:
        conditions.append(Ticket.plan_tier.in_(query.plan_tier))

    if query.category is not None:
        conditions.append(Ticket.category.in_(query.category))

    if query.assignee is not None:
        conditions.append(Ticket.assignee == query.assignee)

    if query.created_before is not None:
        conditions.append(Ticket.created_at < query.created_before)

    if query.created_after is not None:
        conditions.append(Ticket.created_at >= query.created_after)

    if query.sla_due_before is not None:
        conditions.append(Ticket.sla_due_at < query.sla_due_before)

    if query.sla_due_after is not None:
        conditions.append(Ticket.sla_due_at >= query.sla_due_after)

    sort_expr = (
        func.coalesce(Ticket.assignee, "")
        if query.sort_by == "assignee"
        else getattr(Ticket, query.sort_by)
    )
    sort_clause = sort_expr.desc() if query.sort_dir == "desc" else sort_expr.asc()
    tie_breaker_clause = (
        Ticket.id.desc() if query.sort_dir == "desc" else Ticket.id.asc()
    )

    stmt = select(Ticket).where(*conditions).order_by(sort_clause, tie_breaker_clause)

    if query.cursor is not None:
        try:
            cursor = decode_cursor(query.cursor)
            restored_cursor_value = restore_sort_by_value_type(cursor)
        except ValueError as exc:
            raise HTTPException(
                status_code=422, detail="Invalid cursor format."
            ) from exc

        if cursor.sort_by != query.sort_by or cursor.sort_dir != query.sort_dir:
            raise HTTPException(
                status_code=422, detail="Cursor does not match sort_by/sort_dir."
            )

        keyset = (
            tuple_(sort_expr, Ticket.id) < (restored_cursor_value, cursor.id)
            if query.sort_dir == "desc"
            else tuple_(sort_expr, Ticket.id) > (restored_cursor_value, cursor.id)
        )

        stmt = stmt.where(keyset)

    results = (await session.scalars(stmt.limit(query.limit + 1))).all()

    has_next = len(results) > query.limit
    items = results[: query.limit]
    next_cursor: str | None = None

    if has_next:
        last_item = items[-1]

        next_cursor = encode_cursor(
            Cursor(
                sort_by=query.sort_by,
                sort_dir=query.sort_dir,
                value=serialize_sort_by_value_type(getattr(last_item, query.sort_by)),
                id=last_item.id,
            )
        )

    return TicketPage.model_validate(
        {
            "data": items,
            "limit": query.limit,
            "next_cursor": next_cursor,
        }
    )


@router.patch("/{ticket_id}", response_model=TicketRead)
async def patch_ticket(
    session: db.SessionDep, ticket_id: int, update: TicketUpdate
) -> Ticket:
    ticket = await session.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")

    prev_priority = ticket.priority

    for key, value in update.model_dump(exclude_unset=True).items():
        setattr(ticket, key, value)

    if prev_priority != ticket.priority:
        # Escalation can't extend the deadline; de-escalation can't shorten it.
        new_sla_due_at = recompute_sla_due_at(
            current_due_at=ticket.sla_due_at,
            prev_priority=prev_priority,
            new_priority=ticket.priority,
            plan_tier=ticket.plan_tier,
            created_at=ticket.created_at,
            now=datetime.now(UTC),
        )

        ticket.sla_due_at = new_sla_due_at

    await session.commit()

    return ticket
