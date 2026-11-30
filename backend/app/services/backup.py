"""Full JSON export / import of every table (used for backups and moving local data to production)."""
import base64
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.core.timeutil import utcnow
from app.db import Base
from app.models.types import UTCDateTime

# Order matters for foreign keys on import.
TABLE_ORDER = [
    "categories", "plans", "transactions", "activities", "availability", "reminders", "notes",
    "wishlist_items", "courses", "reports", "conversations", "chat_messages", "memory_facts",
    "action_log", "job_runs", "app_settings",
]


def _ser(v: Any) -> Any:
    if isinstance(v, (datetime, date, time)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, bytes):
        return base64.b64encode(v).decode()
    return v


def export_all(db: Session) -> dict[str, Any]:
    data: dict[str, Any] = {"exported_at": utcnow().isoformat(), "version": 1, "tables": {}}
    for name in TABLE_ORDER:
        table = Base.metadata.tables[name]
        rows = db.execute(select(table)).mappings().all()
        data["tables"][name] = [{k: _ser(v) for k, v in r.items()} for r in rows]
    return data


def _parse(col, v):
    if v is None:
        return None
    if isinstance(col.type, UTCDateTime):
        return datetime.fromisoformat(v)
    try:
        pt = col.type.python_type
    except NotImplementedError:
        return v
    if pt is datetime:
        return datetime.fromisoformat(v)
    if pt is date:
        return date.fromisoformat(v)
    if pt is time:
        return time.fromisoformat(v)
    if pt is Decimal:
        return Decimal(v)
    return v


def import_all(db: Session, data: dict[str, Any]) -> dict[str, int]:
    """Replace ALL current data with the export."""
    tables = data.get("tables", {})
    for name in reversed(TABLE_ORDER):
        db.execute(delete(Base.metadata.tables[name]))
    counts = {}
    for name in TABLE_ORDER:
        table = Base.metadata.tables[name]
        rows = tables.get(name, [])
        cols = {c.name: c for c in table.columns}
        clean = [{k: _parse(cols[k], v) for k, v in r.items() if k in cols} for r in rows]
        if clean:
            db.execute(table.insert(), clean)
        counts[name] = len(clean)
    db.flush()
    if db.bind.dialect.name == "postgresql":
        for name in TABLE_ORDER:
            table = Base.metadata.tables[name]
            if "id" in table.columns and table.columns["id"].autoincrement:
                db.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{name}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {name}), 0) + 1, false)"
                ))
    db.commit()
    return counts
