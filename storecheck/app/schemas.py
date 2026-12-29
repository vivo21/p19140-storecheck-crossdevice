from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=120)


class InspectionCreate(BaseModel):
    store_id: str = Field(min_length=1, max_length=8)
    category_id: str = Field(min_length=1, max_length=8)
    title: str = Field(min_length=2, max_length=140)
    priority: Literal["high", "normal", "low"] = "normal"
    assignee: str = Field(default="值班店长", min_length=1, max_length=40)
    scheduled_at: datetime
    notes: str = Field(default="", max_length=500)
