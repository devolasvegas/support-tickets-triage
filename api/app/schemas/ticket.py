from datetime import datetime
from typing import Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from app.models.ticket import Category, PlanTier, Priority, Status

type SortBy = Literal[
    "status",
    "priority",
    "plan_tier",
    "category",
    "customer",
    "assignee",
    "created_at",
    "sla_due_at",
]

type SortDir = Literal["asc", "desc"]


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

    cursor: str | None = None
    limit: int = Field(20, ge=1, le=200)
    offset: int = Field(0, ge=0)
    status: list[Status] | None = None
    priority: list[Priority] | None = None
    plan_tier: list[PlanTier] | None = None
    category: list[Category] | None = None
    assignee: str | None = None
    created_before: AwareDatetime | None = None
    created_after: AwareDatetime | None = None
    sla_due_before: AwareDatetime | None = None
    sla_due_after: AwareDatetime | None = None
    sort_by: SortBy = "created_at"
    sort_dir: SortDir = "desc"

    @model_validator(mode="after")
    def is_valid_date_range(self) -> Self:
        if (
            self.created_after is not None
            and self.created_before is not None
            and self.created_after >= self.created_before
        ):
            raise ValueError(
                "Value of 'created_after' must be earlier than 'created_before'."
            )

        if (
            self.sla_due_after is not None
            and self.sla_due_before is not None
            and self.sla_due_after >= self.sla_due_before
        ):
            raise ValueError(
                "Value of 'sla_due_after' must be earlier than 'sla_due_before'."
            )
        return self
