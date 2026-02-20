from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime


# --- Preference Schemas ---

class PreferenceCreate(BaseModel):
    name: str
    min_price: Optional[int] = None
    max_price: Optional[int] = None
    min_rooms: Optional[float] = None
    max_rooms: Optional[float] = None
    min_size: Optional[int] = None
    max_size: Optional[int] = None
    cities: List[str] = []
    neighborhoods: List[str] = []
    has_parking: Optional[bool] = None
    has_elevator: Optional[bool] = None
    pet_friendly: Optional[bool] = None
    min_floor: Optional[int] = None
    is_active: bool = True
    schedule_type: Optional[str] = None
    schedule_interval_min: Optional[int] = None
    schedule_cron: Optional[str] = None


class PreferenceUpdate(PreferenceCreate):
    pass


class PreferenceResponse(PreferenceCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Search Schemas ---

class SearchRequest(BaseModel):
    send_telegram: bool = False


class ApartmentResult(BaseModel):
    yad2_id: str
    title: Optional[str] = None
    price: Optional[int] = None
    rooms: Optional[float] = None
    size_sqm: Optional[int] = None
    floor: Optional[int] = None
    total_floors: Optional[int] = None
    address: Optional[str] = None
    city: Optional[str] = None
    neighborhood: Optional[str] = None
    has_parking: Optional[bool] = None
    has_elevator: Optional[bool] = None
    pet_friendly: Optional[bool] = None
    images: List[str] = []
    url: str
    description: Optional[str] = None
    status: str = "new"  # 'new' / 'changed' / 'existing'
    changes: Optional[dict] = None  # {field: {old, new}} for changed listings


class SearchRunResponse(BaseModel):
    id: int
    preference_id: int
    preference_name: Optional[str] = None
    triggered_by: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    total_found: int
    new_count: int
    changed_count: int
    status: str
    error_message: Optional[str] = None
    results: List[Any] = []

    model_config = {"from_attributes": True}


# --- Settings Schemas ---

class SettingsUpdate(BaseModel):
    brightdata_api_token: Optional[str] = None
    brightdata_web_unlocker_zone: Optional[str] = None
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None


class SettingsResponse(BaseModel):
    brightdata_api_token: str
    brightdata_web_unlocker_zone: str
    telegram_bot_token: str
    telegram_chat_id: str


class TelegramTestRequest(BaseModel):
    message: str = "Hello from Yad2 Bot! Your Telegram connection is working."
