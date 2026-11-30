from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app import db
from app.models import Ticket
from app.schemas import TicketPage, TicketRead, TicketUpdate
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
    session: db.SessionDep,
    limit: Annotated[int, Query(ge=1, le=200)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TicketPage:
    tickets = (
        await session.scalars(
            select(Ticket)
            .order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()

    return TicketPage.model_validate(
        {"data": tickets, "limit": limit, "offset": offset}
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
