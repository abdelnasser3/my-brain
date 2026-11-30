from typing import Any, TypeVar

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings

T = TypeVar("T")

# Fields that may be explicitly cleared (set to null) through an update.
CLEARABLE = {
    "deadline", "start_date", "finish_date", "price", "plan_id", "category_id",
    "parent_id", "start_time", "end_time",
}


class NotFound(Exception):
    def __init__(self, entity: str, id_: int):
        super().__init__(f"{entity} #{id_} not found")
        self.entity = entity
        self.id = id_


class ValidationProblem(Exception):
    pass


def get_or_404(db: Session, model: type[T], id_: int) -> T:
    obj = db.get(model, id_)
    if obj is None:
        raise NotFound(model.__name__, id_)
    return obj


def update_fields(obj: Any, data: BaseModel, skip: set[str] | None = None) -> dict[str, Any]:
    changes = data.model_dump(exclude_unset=True)
    applied = {}
    for key, value in changes.items():
        if skip and key in skip:
            continue
        if value is None and key not in CLEARABLE:
            continue
        if not hasattr(obj, key):
            continue
        setattr(obj, key, value)
        applied[key] = value
    return applied


def get_setting(db: Session, key: str, default: Any = None) -> Any:
    from app.models import AppSetting

    row = db.get(AppSetting, key)
    return row.value if row else default


def set_setting(db: Session, key: str, value: Any) -> None:
    from app.models import AppSetting

    row = db.get(AppSetting, key)
    if row:
        row.value = value
    else:
        db.add(AppSetting(key=key, value=value))
    db.commit()


def default_currency(db: Session) -> str:
    return get_setting(db, "default_currency", settings.default_currency) or "EGP"
