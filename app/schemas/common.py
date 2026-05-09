from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class Page(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int

