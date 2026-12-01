from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import ColumnElement, select

from app import db
from app.models import Ticket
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

    sort_column = getattr(Ticket, query.sort_by)
    sort_clause = sort_column.desc() if query.sort_dir == "desc" else sort_column.asc()
    tie_breaker_clause = (
        Ticket.id.desc() if query.sort_dir == "desc" else Ticket.id.asc()
    )

    tickets = (
        await session.scalars(
            select(Ticket)
            .where(*conditions)
            .order_by(sort_clause, tie_breaker_clause)
            .limit(query.limit)
            .offset(query.offset)
        )
    ).all()

    return TicketPage.model_validate(
        {"data": tickets, "limit": query.limit, "offset": query.offset}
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
