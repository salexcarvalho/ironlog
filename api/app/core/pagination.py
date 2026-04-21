"""IronLog API — Cursor-based Pagination.

Implements cursor-based pagination as specified in API_PLAN.
"""

import base64
import json
from typing import TypeVar, Generic, Type
from pydantic import BaseModel, Field

T = TypeVar("T")


class CursorPagination(BaseModel, Generic[T]):
    """Standard cursor-based pagination response."""

    has_next_page: bool = Field(..., description="Whether there are more items after this page")
    has_previous_page: bool = Field(..., description="Whether there are items before this page")
    cursor: str | None = Field(None, description="Cursor for the next page")
    limit: int = Field(..., description="Items per page")


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated response envelope."""

    data: list[T]
    pagination: CursorPagination[T]


def encode_cursor(id: str) -> str:
    """Encode an ID into a URL-safe cursor string."""
    return base64.urlsafe_b64encode(json.dumps({"id": id}).encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> dict:
    """Decode a cursor string back to its original data."""
    # Add padding if necessary
    padding = 4 - len(cursor) % 4
    if padding != 4:
        cursor += "=" * padding
    return json.loads(base64.urlsafe_b64decode(cursor.encode()).decode())


def paginate_query(
    items: list,
    limit: int,
    cursor: str | None = None,
    sort_key: str = "id",
) -> tuple[list, CursorPagination]:
    """
    Paginate a list of items using cursor-based pagination.

    Args:
        items: List of items (already sorted)
        limit: Maximum items per page
        cursor: Optional cursor from previous page
        sort_key: Key to sort by (default: "id")

    Returns:
        Tuple of (paginated_items, pagination_info)
    """
    # Find starting position
    start_index = 0
    has_previous = False

    if cursor:
        try:
            cursor_data = decode_cursor(cursor)
            cursor_id = cursor_data.get("id")

            # Find the item after the cursor
            for i, item in enumerate(items):
                item_id = item.get(sort_key) if isinstance(item, dict) else getattr(item, sort_key, None)
                if item_id == cursor_id:
                    start_index = i + 1
                    has_previous = True
                    break
        except (ValueError, KeyError, base64.binascii.Error):
            pass

    # Slice items
    end_index = start_index + limit
    paginated_items = items[start_index:end_index]
    has_next = end_index < len(items)

    # Generate next cursor
    next_cursor = None
    if has_next and paginated_items:
        last_item = paginated_items[-1]
        last_id = last_item.get(sort_key) if isinstance(last_item, dict) else getattr(last_item, sort_key, None)
        if last_id:
            next_cursor = encode_cursor(last_id)

    pagination = CursorPagination(
        has_next_page=has_next,
        has_previous_page=has_previous,
        cursor=next_cursor,
        limit=limit,
    )

    return paginated_items, pagination
