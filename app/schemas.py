from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, HttpUrl, Field

class ShortenRequest(BaseModel):
    url: HttpUrl = Field(..., description="Original destination URL to shorten")
    custom_code: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=32,
        pattern="^[a-zA-Z0-9-_]+$",
        description="Optional custom alphanumeric alias",
    )

class ShortenResponse(BaseModel):
    code: str
    short_url: str
    original_url: str
    clicks: int
    created_at: str
    qr_code_url: str

class ClickLog(BaseModel):
    id: int
    clicked_at: str
    referrer: Optional[str]
    user_agent: Optional[str]

class StatsResponse(BaseModel):
    code: str
    original_url: str
    clicks: int
    created_at: str
    last_accessed: Optional[str]
    recent_clicks: List[ClickLog]
