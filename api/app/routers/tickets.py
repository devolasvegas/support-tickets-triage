from fastapi import APIRouter, HTTPException

from app import db
from app.models import Ticket
from app.schemas import TicketRead

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("/{ticket_id}", response_model=TicketRead)
async def read_ticket(ticket_id: int, session: db.SessionDep) -> Ticket:
    ticket = await session.get(Ticket, ticket_id)

    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")

    return ticket
