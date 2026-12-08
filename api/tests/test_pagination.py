import base64
import json
from datetime import UTC, date, datetime, timedelta, timezone
from typing import get_args

import pytest

from app.models.ticket import Priority, Status
from app.pagination import (
    SORT_VALUE_ADAPTERS,
    Cursor,
    decode_cursor,
    encode_cursor,
    restore_sort_by_value_type,
    serialize_sort_by_value_type,
)
from app.schemas import SortBy


@pytest.mark.parametrize(
    "cursor",
    [
        Cursor(
            sort_by="assignee",
            sort_dir="asc",
            value="Zoë",
            id=10007,
        ),
        Cursor(
            sort_by="assignee",
            sort_dir="desc",
            value="",
            id=10007,
        ),
        Cursor(
            sort_by="priority",
            sort_dir="asc",
            value="1",
            id=10008,
        ),
        Cursor(
            sort_by="created_at",
            sort_dir="asc",
            value="2026-11-01T11:39:00.123456+00:00",
            id=1234567,
        ),
    ],
    ids=["utf_8-encoding", "unassigned-ticket", "sort_by-priority", "datetime"],
)
def test_encode_decode_accepts(cursor: Cursor) -> None:
    assert decode_cursor(encode_cursor(cursor)) == cursor


def encode_payload(payload: dict[str, object]) -> str:
    return base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()


VALID: dict[str, object] = {
    "sort_by": "created_at",
    "sort_dir": "asc",
    "value": "2026-11-01T11:39:00.123456+00:00",
    "id": 1,
}


def test_valid_decodes() -> None:
    raw = encode_payload(VALID)

    assert decode_cursor(raw).model_dump() == VALID


@pytest.mark.parametrize(
    "payload",
    [
        {"sort_by": "created_at"},
        VALID | {"foo": "bar"},
        VALID | {"value": 47364827},
        VALID | {"sort_by": "bananas"},
        VALID | {"id": 2**31},
    ],
    ids=[
        "missing-fields",
        "extra-field",
        "wrong-val-type",
        "invalid-sort_by",
        "huge-id",
    ],
)
def test_decode_rejects(payload: dict[str, object]) -> None:
    raw = encode_payload(payload)

    with pytest.raises(ValueError, match="Invalid cursor"):
        decode_cursor(raw)


def test_decode_reject_not_base64() -> None:
    payload = "abc"

    with pytest.raises(ValueError, match="Invalid cursor"):
        decode_cursor(payload)


def test_decode_reject_not_json() -> None:
    payload = base64.urlsafe_b64encode(b"not json").decode()

    with pytest.raises(ValueError, match="Invalid cursor"):
        decode_cursor(payload)


def test_sort_value_adapters_completeness() -> None:
    assert set(SORT_VALUE_ADAPTERS) == set(get_args(SortBy.__value__))


@pytest.mark.parametrize(
    ("sort_by", "value", "expected"),
    [
        (
            "created_at",
            "2026-11-01T11:39:00.123456+00:00",
            datetime(2026, 11, 1, 11, 39, 0, 123456, tzinfo=UTC),
        ),
        ("priority", "1", Priority.URGENT),
        ("status", "pending", Status.PENDING),
    ],
    ids=["datetime", "priority", "status"],
)
def test_restore_sort_by_value_type(
    sort_by: SortBy, value: str, expected: datetime | int | str
) -> None:
    result = restore_sort_by_value_type(
        Cursor(sort_by=sort_by, sort_dir="asc", id=123456, value=value)
    )
    assert result == expected
    if not isinstance(expected, datetime):
        assert type(result) is type(expected)


@pytest.mark.parametrize(
    ("sort_by", "value"),
    [("created_at", "banana"), ("priority", "9"), ("status", "banana")],
    ids=["created_at", "priority", "status"],
)
def test_restore_sort_by_value_type_reject(sort_by: SortBy, value: str) -> None:
    cursor = Cursor(sort_by=sort_by, sort_dir="asc", id=123456, value=value)
    with pytest.raises(ValueError, match="Invalid cursor"):
        restore_sort_by_value_type(cursor)


@pytest.mark.parametrize(
    ("sort_by", "value", "expected"),
    [
        ("assignee", None, ""),
        (
            "created_at",
            datetime(2026, 11, 1, 11, 39, 0, 123456, tzinfo=UTC),
            datetime(2026, 11, 1, 11, 39, 0, 123456, tzinfo=UTC),
        ),
        (
            "created_at",
            datetime(
                2026, 11, 1, 11, 39, 0, 123456, tzinfo=timezone(timedelta(hours=-5))
            ),
            datetime(
                2026, 11, 1, 11, 39, 0, 123456, tzinfo=timezone(timedelta(hours=-5))
            ),
        ),
        ("priority", Priority.HIGH, Priority.HIGH),
        ("status", Status.PENDING, Status.PENDING),
        ("customer", "Zoë", "Zoë"),
    ],
    ids=[
        "unassigned",
        "datetime-utc",
        "datetime-non-utc",
        "priority",
        "status",
        "customer",
    ],
)
def test_serialize_restore_round_trip(
    sort_by: SortBy, value: datetime | int | str | None, expected: datetime | int | str
) -> None:
    raw = serialize_sort_by_value_type(value)
    result = restore_sort_by_value_type(
        Cursor(
            sort_by=sort_by,
            sort_dir="asc",
            value=raw,
            id=12345,
        )
    )
    assert result == expected
    assert type(result) is type(expected)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Priority.HIGH, "2"),
        (Status.PENDING, "pending"),
        (None, ""),
        (
            datetime(2026, 11, 1, 11, 39, 0, 123456, tzinfo=UTC),
            "2026-11-01T11:39:00.123456+00:00",
        ),
        (
            datetime(
                2026, 11, 1, 11, 39, 0, 123456, tzinfo=timezone(timedelta(hours=-5))
            ),
            "2026-11-01T11:39:00.123456-05:00",
        ),
    ],
    ids=["priority", "status", "none", "datetime", "datetime-non-utc"],
)
def test_serialize_sort_by_value_format(
    value: datetime | int | str | None, expected: str
) -> None:
    assert serialize_sort_by_value_type(value) == expected


def test_serialize_sort_by_value_reject() -> None:
    with pytest.raises(AssertionError):
        serialize_sort_by_value_type(date(2026, 11, 1))  # pyright: ignore[reportArgumentType]
