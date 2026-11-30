from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.timeutil import today_local
from app.models import Category, Transaction
from app.schemas import CategoryIn, TransactionCreate, TransactionUpdate
from app.services.common import default_currency, get_or_404, get_setting, update_fields

DEFAULT_CATEGORIES = [
    # name_en, name_ar, kind, icon, color
    ("Food", "أكل", "expense", "utensils", "#f97316"),
    ("Transport", "مواصلات", "expense", "car", "#3b82f6"),
    ("Bills", "فواتير", "expense", "receipt", "#ef4444"),
    ("Shopping", "مشتريات", "expense", "shopping-bag", "#ec4899"),
    ("Health", "صحة", "expense", "heart-pulse", "#14b8a6"),
    ("Education", "تعليم", "expense", "graduation-cap", "#8b5cf6"),
    ("Entertainment", "ترفيه", "expense", "gamepad-2", "#eab308"),
    ("Home", "البيت", "expense", "home", "#84cc16"),
    ("Family", "العيلة", "expense", "users", "#06b6d4"),
    ("Other", "أخرى", "expense", "circle", "#64748b"),
    ("Salary", "مرتب", "income", "wallet", "#22c55e"),
    ("Freelance", "شغل حر", "income", "briefcase", "#10b981"),
    ("Other income", "دخل آخر", "income", "plus-circle", "#16a34a"),
    ("Savings", "ادخار", "saving", "piggy-bank", "#0ea5e9"),
]


def seed_categories(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(Category)):
        return
    for name_en, name_ar, kind, icon, color in DEFAULT_CATEGORIES:
        db.add(Category(name_en=name_en, name_ar=name_ar, kind=kind, icon=icon, color=color))
    db.commit()


def list_categories(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.kind, Category.id)))


def create_category(db: Session, data: CategoryIn) -> Category:
    cat = Category(**data.model_dump())
    db.add(cat)
    db.commit()
    return cat


def resolve_category(db: Session, name: str | None, tx_type: str) -> int | None:
    """Find a category by English/Arabic name; fall back to the 'other' bucket of that kind."""
    cats = list_categories(db)
    if name:
        n = name.strip().lower()
        for c in cats:
            if n in (c.name_en.lower(), c.name_ar.strip()):
                return c.id
        for c in cats:
            if n in c.name_en.lower() or (c.name_ar and c.name_ar in name):
                return c.id
    fallback = {"expense": "Other", "income": "Other income", "saving": "Savings"}[tx_type]
    for c in cats:
        if c.name_en == fallback:
            return c.id
    return None


def create_transaction(db: Session, data: TransactionCreate) -> Transaction:
    category_id = data.category_id
    if category_id is None:
        category_id = resolve_category(db, data.category, data.type)
    tx = Transaction(
        type=data.type,
        amount=data.amount,
        currency=data.currency or default_currency(db),
        category_id=category_id,
        description=data.description,
        occurred_on=data.occurred_on or today_local(),
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def update_transaction(db: Session, tx_id: int, data: TransactionUpdate) -> Transaction:
    tx = get_or_404(db, Transaction, tx_id)
    update_fields(tx, data, skip={"category"})
    if data.category and data.category_id is None:
        tx.category_id = resolve_category(db, data.category, tx.type)
    db.commit()
    db.refresh(tx)
    return tx


def delete_transaction(db: Session, tx_id: int) -> None:
    db.delete(get_or_404(db, Transaction, tx_id))
    db.commit()


def list_transactions(
    db: Session,
    *,
    type: str | None = None,
    category_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    q: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Transaction]:
    stmt = select(Transaction)
    if type:
        stmt = stmt.where(Transaction.type == type)
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)
    if start:
        stmt = stmt.where(Transaction.occurred_on >= start)
    if end:
        stmt = stmt.where(Transaction.occurred_on <= end)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.outerjoin(Category, Transaction.category_id == Category.id).where(
            or_(
                func.lower(Transaction.description).like(like),
                func.lower(Category.name_en).like(like),
                Category.name_ar.like(f"%{q}%"),
            )
        )
    stmt = stmt.order_by(Transaction.occurred_on.desc(), Transaction.id.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt).unique())


def _f(x: Decimal | float | int | None) -> float:
    return round(float(x or 0), 2)


def summary(db: Session, start: date, end: date) -> dict[str, Any]:
    """Exact totals computed by SQL. Amounts are grouped per currency."""
    base = select(Transaction).where(Transaction.occurred_on >= start, Transaction.occurred_on <= end)

    totals: dict[str, dict[str, float]] = defaultdict(lambda: {"income": 0.0, "expense": 0.0, "saving": 0.0})
    rows = db.execute(
        select(Transaction.currency, Transaction.type, func.sum(Transaction.amount), func.count())
        .where(Transaction.occurred_on >= start, Transaction.occurred_on <= end)
        .group_by(Transaction.currency, Transaction.type)
    ).all()
    count = 0
    for cur, typ, total, n in rows:
        totals[cur][typ] = _f(total)
        count += n
    for cur, t in totals.items():
        t["net"] = round(t["income"] - t["expense"] - t["saving"], 2)

    by_cat_rows = db.execute(
        select(Category.name_en, Category.name_ar, Category.color, Transaction.currency, func.sum(Transaction.amount), func.count())
        .select_from(Transaction)
        .outerjoin(Category, Transaction.category_id == Category.id)
        .where(Transaction.occurred_on >= start, Transaction.occurred_on <= end, Transaction.type == "expense")
        .group_by(Category.name_en, Category.name_ar, Category.color, Transaction.currency)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    by_category = [
        {"category": n or "Uncategorized", "category_ar": a or "", "color": c or "#64748b",
         "currency": cur, "total": _f(t), "count": k}
        for n, a, c, cur, t, k in by_cat_rows
    ]

    daily_rows = db.execute(
        select(Transaction.occurred_on, Transaction.type, func.sum(Transaction.amount))
        .where(Transaction.occurred_on >= start, Transaction.occurred_on <= end)
        .group_by(Transaction.occurred_on, Transaction.type)
    ).all()
    daily_map: dict[str, dict[str, float]] = {}
    for d, typ, t in daily_rows:
        key = d.isoformat()
        daily_map.setdefault(key, {"income": 0.0, "expense": 0.0, "saving": 0.0})[typ] += _f(t)
    daily = []
    span = (end - start).days
    if span <= 92:
        d = start
        while d <= end:
            row = daily_map.get(d.isoformat(), {"income": 0.0, "expense": 0.0, "saving": 0.0})
            daily.append({"date": d.isoformat(), **row})
            d += timedelta(days=1)

    largest = list(db.scalars(base.where(Transaction.type == "expense").order_by(Transaction.amount.desc()).limit(5)).unique())

    rates: dict[str, float] = get_setting(db, "exchange_rates", {}) or {}
    main = default_currency(db)
    converted = {"income": 0.0, "expense": 0.0, "saving": 0.0}
    unconverted: list[str] = []
    for cur, t in totals.items():
        rate = 1.0 if cur == main else rates.get(cur)
        if rate is None:
            unconverted.append(cur)
            continue
        for k in converted:
            converted[k] += t[k] * float(rate)
    converted = {k: round(v, 2) for k, v in converted.items()}
    converted["net"] = round(converted["income"] - converted["expense"] - converted["saving"], 2)

    days = (end - start).days + 1
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "transaction_count": count,
        "totals_by_currency": dict(totals),
        "total_in_main_currency": {"currency": main, **converted, "excluded_currencies": unconverted},
        "avg_daily_expense": round(converted["expense"] / days, 2) if days else 0,
        "expenses_by_category": by_category,
        "daily": daily,
        "largest_expenses": [
            {"id": t.id, "amount": _f(t.amount), "currency": t.currency, "description": t.description,
             "date": t.occurred_on.isoformat(), "category": t.category.name_en if t.category else None}
            for t in largest
        ],
    }
