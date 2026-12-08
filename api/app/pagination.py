import base64
from collections.abc import Mapping
from datetime import datetime
from types import MappingProxyType
from typing import Any, assert_never

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, TypeAdapter

from app.models.ticket import Category, PlanTier, Priority, Status
from app.schemas import SortBy, SortDir


class Cursor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sort_by: SortBy
    sort_dir: SortDir
    value: str
    id: int = Field(ge=1, le=2**31 - 1)


def encode_cursor(cursor: Cursor) -> str:
    raw = cursor.model_dump_json()
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(raw: str) -> Cursor:
    try:
        json_str = base64.urlsafe_b64decode(raw.encode()).decode()
        return Cursor.model_validate_json(json_str)
    except ValueError as exc:
        raise ValueError("Invalid cursor format.") from exc


SORT_VALUE_ADAPTERS: Mapping[SortBy, TypeAdapter[Any]] = MappingProxyType(
    {
        "created_at": TypeAdapter(AwareDatetime),
        "sla_due_at": TypeAdapter(AwareDatetime),
        "priority": TypeAdapter(Priority),
        "status": TypeAdapter(Status),
        "plan_tier": TypeAdapter(PlanTier),
        "category": TypeAdapter(Category),
        "customer": TypeAdapter(str),
        "assignee": TypeAdapter(str),
    }
)


def restore_sort_by_value_type(cursor: Cursor) -> datetime | int | str:
    try:
        return SORT_VALUE_ADAPTERS[cursor.sort_by].validate_python(cursor.value)
    except ValueError as exc:
        raise ValueError("Invalid cursor format.") from exc


def serialize_sort_by_value_type(value: datetime | int | str | None) -> str:
    match value:
        case str():
            return str(value)
        case int():
            return str(int(value))
        case datetime():
            return value.isoformat()
        case None:
            return ""
        case _:
            assert_never(value)
