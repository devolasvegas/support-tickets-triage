from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.schemas.ticket import TicketQuery


@pytest.mark.parametrize(
    "query",
    [
        {"sort_by": "priority", "sort_dir": "asc"},
        {"sort_by": "priority", "sort_dir": "desc"},
        {"status": ["open", "pending"], "priority": [1]},
        {
            "created_after": "2026-11-01T11:39:00Z",
            "created_before": "2026-12-02T11:39:00Z",
        },
    ],
    ids=["sort-asc", "sort-desc", "multi-status", "created_at-filter"],
)
def test_ticket_query_accepts(query: dict[str, object]) -> None:
    TicketQuery.model_validate(query)


@pytest.mark.parametrize(
    ("query", "error"),
    [
        (
            {
                "created_after": "2026-11-02T11:39:00Z",
                "created_before": "2026-11-01T11:39:00Z",
            },
            "must be earlier than",
        ),
        ({"stauts": "open"}, "Extra inputs"),
        ({"sort_by": "body"}, "'created_at' or 'sla_due_at"),
        (
            {
                "created_after": "2026-11-02T11:39:00",
            },
            "timezone",
        ),
        (
            {
                "created_after": "2026-11-01T11:39:00Z",
                "created_before": "2026-11-01T11:39:00Z",
            },
            "must be earlier than",
        ),
        (
            {
                "sla_due_after": "2026-11-02T11:39:00Z",
                "sla_due_before": "2026-11-01T11:39:00Z",
            },
            "must be earlier than",
        ),
    ],
    ids=[
        "invalid-created_at-filter",
        "typo",
        "invalid-sort_by-value",
        "naive-datetime",
        "equal-datetime",
        "invalid-sla_due_at-filter",
    ],
)
def test_ticket_query_rejects(query: dict[str, object], error: str) -> None:
    with pytest.raises(ValidationError, match=error):
        TicketQuery.model_validate(query)


def test_ticket_query_default_sort_dir() -> None:
    assert TicketQuery.model_validate({}).sort_dir == "desc"


def test_ticket_query_parses_aware_datetime() -> None:
    query = TicketQuery.model_validate({"created_after": "2026-11-01T00:00:00Z"})

    assert query.created_after is not None
    assert query.created_after.tzinfo is not None
    assert query.created_after == datetime(2026, 11, 1, tzinfo=UTC)
