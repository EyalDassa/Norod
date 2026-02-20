from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Preference
from schemas import PreferenceCreate, PreferenceUpdate, PreferenceResponse
from services.scheduler_service import schedule_preference, unschedule_preference

router = APIRouter(prefix="/api/preferences", tags=["preferences"])


@router.get("", response_model=list[PreferenceResponse])
def list_preferences(db: Session = Depends(get_db)):
    return db.query(Preference).order_by(Preference.created_at.desc()).all()


@router.get("/{preference_id}", response_model=PreferenceResponse)
def get_preference(preference_id: int, db: Session = Depends(get_db)):
    pref = db.query(Preference).filter(Preference.id == preference_id).first()
    if not pref:
        raise HTTPException(status_code=404, detail="Preference not found")
    return pref


@router.post("", response_model=PreferenceResponse, status_code=201)
def create_preference(body: PreferenceCreate, db: Session = Depends(get_db)):
    pref = Preference(**body.model_dump())
    db.add(pref)
    db.commit()
    db.refresh(pref)
    schedule_preference(pref)
    return pref


@router.put("/{preference_id}", response_model=PreferenceResponse)
def update_preference(preference_id: int, body: PreferenceUpdate, db: Session = Depends(get_db)):
    pref = db.query(Preference).filter(Preference.id == preference_id).first()
    if not pref:
        raise HTTPException(status_code=404, detail="Preference not found")
    for field, value in body.model_dump().items():
        setattr(pref, field, value)
    db.commit()
    db.refresh(pref)
    schedule_preference(pref)  # Re-registers the scheduler job
    return pref


@router.delete("/{preference_id}", status_code=204)
def delete_preference(preference_id: int, db: Session = Depends(get_db)):
    pref = db.query(Preference).filter(Preference.id == preference_id).first()
    if not pref:
        raise HTTPException(status_code=404, detail="Preference not found")
    unschedule_preference(preference_id)
    db.delete(pref)
    db.commit()
