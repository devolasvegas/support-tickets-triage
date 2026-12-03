import base64

from pydantic import BaseModel, ConfigDict

from app.schemas import SortBy, SortDir


class Cursor(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sort_by: SortBy
    sort_dir: SortDir
    value: str
    id: int


def encode_cursor(cursor: Cursor) -> str:
    raw = cursor.model_dump_json()
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(raw: str) -> Cursor:
    try:
        json_str = base64.urlsafe_b64decode(raw.encode()).decode()
        return Cursor.model_validate_json(json_str)
    except ValueError as exc:
        raise ValueError("Invalid cursor format.") from exc
