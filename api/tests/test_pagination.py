import base64
import json

import pytest

from app.pagination import Cursor, decode_cursor, encode_cursor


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
    ],
    ids=["missing-fields", "extra-field", "wrong-val-type", "invalid-sort_by"],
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
