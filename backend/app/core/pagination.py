"""Shared list pagination: page_size accepts 1–max, or \"all\"."""

from __future__ import annotations

from fastapi import HTTPException


def parse_page_size(page_size: str | int | None, *, max_size: int = 200) -> int | None:
    """Return SQL LIMIT, or None when the client asked for all rows."""
    raw = "50" if page_size is None else str(page_size).strip().lower()
    if raw in ("all", "*"):
        return None
    try:
        n = int(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid page_size") from exc
    if n < 1 or n > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"page_size must be between 1 and {max_size}, or 'all'",
        )
    return n


def apply_page(query, page: int, page_size: int | None):
    if page_size is None:
        return query
    return query.offset((page - 1) * page_size).limit(page_size)


def pagination_meta(page: int, page_size: int | None, total: int) -> dict:
    if page_size is None:
        return {
            "page": 1,
            "pageSize": total,
            "total": total,
            "totalPages": 1 if total else 0,
        }
    return {
        "page": page,
        "pageSize": page_size,
        "total": total,
        "totalPages": (total + page_size - 1) // page_size if page_size else 0,
    }
