from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, JSON, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Preference(Base):
    __tablename__ = "preferences"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)

    # Price filters (NIS)
    min_price = Column(Integer, nullable=True)
    max_price = Column(Integer, nullable=True)

    # Rooms (supports half-rooms like 2.5)
    min_rooms = Column(Float, nullable=True)
    max_rooms = Column(Float, nullable=True)

    # Size (sqm)
    min_size = Column(Integer, nullable=True)
    max_size = Column(Integer, nullable=True)

    # Location
    cities = Column(JSON, default=list)          # List of city names
    neighborhoods = Column(JSON, default=list)   # List of neighborhood names

    # Amenities (None = don't care, True = required, False = must NOT have)
    has_parking = Column(Boolean, nullable=True)
    has_elevator = Column(Boolean, nullable=True)
    pet_friendly = Column(Boolean, nullable=True)

    # Floor
    min_floor = Column(Integer, nullable=True)

    # Scheduling
    is_active = Column(Boolean, default=True)
    schedule_type = Column(String, nullable=True)       # null / 'interval' / 'cron'
    schedule_interval_min = Column(Integer, nullable=True)  # minutes
    schedule_cron = Column(String, nullable=True)       # cron expression

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    seen_apartments = relationship("SeenApartment", back_populates="preference", cascade="all, delete-orphan")
    search_runs = relationship("SearchRun", back_populates="preference", cascade="all, delete-orphan")


class SeenApartment(Base):
    __tablename__ = "seen_apartments"

    id = Column(Integer, primary_key=True, index=True)
    preference_id = Column(Integer, ForeignKey("preferences.id"), nullable=False)
    yad2_id = Column(String, nullable=False, index=True)
    first_seen_at = Column(DateTime, default=utcnow)
    last_seen_at = Column(DateTime, default=utcnow)
    data_hash = Column(String, nullable=False)
    last_data = Column(JSON, nullable=False)

    preference = relationship("Preference", back_populates="seen_apartments")


class SearchRun(Base):
    __tablename__ = "search_runs"

    id = Column(Integer, primary_key=True, index=True)
    preference_id = Column(Integer, ForeignKey("preferences.id"), nullable=False)
    triggered_by = Column(String, default="manual")  # 'manual' / 'schedule'
    started_at = Column(DateTime, default=utcnow)
    completed_at = Column(DateTime, nullable=True)
    total_found = Column(Integer, default=0)
    new_count = Column(Integer, default=0)
    changed_count = Column(Integer, default=0)
    status = Column(String, default="running")  # 'running' / 'done' / 'error'
    error_message = Column(Text, nullable=True)
    results = Column(JSON, default=list)  # Stored apartment results for display

    preference = relationship("Preference", back_populates="search_runs")


class AppSettings(Base):
    __tablename__ = "app_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False)
    value = Column(Text, nullable=True)
