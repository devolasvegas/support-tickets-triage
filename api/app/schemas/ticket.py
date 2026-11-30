from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.ticket import Category, PlanTier, Priority, Status


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: Status
    priority: Priority
    plan_tier: PlanTier
    category: Category
    subject: str
    body: str
    customer: str
    assignee: str | None
    created_at: datetime
    updated_at: datetime
    sla_due_at: datetime
