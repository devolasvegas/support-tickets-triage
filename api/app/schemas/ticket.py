from datetime import datetime
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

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


class TicketQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(20, ge=1, le=200)
    offset: int = Field(0, ge=0)
    status: Status | None
    priority: Priority | None
    plan_tier: PlanTier | None
    category: Category | None
    subject: str | None
    body: str | None
    customer: str | None
    assignee: str | None
    created_before: datetime | None
    created_after: datetime | None
    sla_due_before: datetime | None
    sla_due_after: datetime | None
    sort_by: Literal[
        "status",
        "priority",
        "plan_tier",
        "category",
        "customer",
        "assignee",
        "created_at",
        "sla_due_at",
    ] = "created_at"
    sort_dir: Literal["asc", "desc"] = "desc"

    @model_validator(mode="after")
    def is_valid_date_range(self) -> Self:
        if (
            self.created_after
            and self.created_before
            and self.created_after > self.created_before
        ):
            raise ValueError(
                "Value of 'created_after' cannot be later than 'created_before'."
            )

        if (
            self.sla_due_after
            and self.sla_due_before
            and self.sla_due_after > self.sla_due_before
        ):
            raise ValueError(
                "Value of 'sla_due_after' cannot be later than 'sla_due_before'."
            )
        return self
