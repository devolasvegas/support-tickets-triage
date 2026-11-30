from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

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


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Status | None = None
    priority: Priority | None = None
    category: Category | None = None
    assignee: str | None = Field(default=None, min_length=1)

    @field_validator("status", "priority", "category")
    @classmethod
    def is_not_none(
        cls, value: Status | Priority | Category | None, info: ValidationInfo
    ) -> Status | Priority | Category | None:
        if value is None:
            raise ValueError(f"Value of {info.field_name} cannot be null.")
        return value


class TicketPage(BaseModel):
    data: list[TicketRead]
    limit: int
    offset: int
