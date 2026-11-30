from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app import db
from app.models import Ticket
from app.schemas import TicketPage, TicketRead, TicketUpdate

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

    for key, value in update.model_dump(exclude_unset=True).items():
        setattr(ticket, key, value)

    await session.commit()

    return ticket
