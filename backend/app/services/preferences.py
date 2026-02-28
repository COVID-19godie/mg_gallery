from __future__ import annotations

from sqlalchemy.orm import Session

from app.constants import DEFAULT_MEDIUM
from app.models import UserPreference


def get_or_create_preferences(db: Session) -> UserPreference:
    pref = db.get(UserPreference, "default")
    if pref:
        return pref

    pref = UserPreference(id="default", default_medium=DEFAULT_MEDIUM, last_film_preset="kodak_gold_200")
    db.add(pref)
    db.commit()
    db.refresh(pref)
    return pref
