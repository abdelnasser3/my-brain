from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Course, MemoryFact, Note, WishlistItem
from app.schemas import (
    CourseCreate, CourseOut, CourseUpdate, MemoryFactIn, MemoryFactOut, NoteCreate, NoteOut, NoteUpdate,
    WishlistCreate, WishlistOut, WishlistUpdate,
)
from app.services import simple as svc
from app.services.search import global_search

router = APIRouter(prefix="/api", tags=["notes", "wishlist", "courses", "memory"])


@router.get("/notes", response_model=list[NoteOut])
def notes(q: str | None = None, kind: str | None = None, db: Session = Depends(get_db)):
    return svc.list_notes(db, q, kind)


@router.post("/notes", response_model=NoteOut)
def add_note(data: NoteCreate, db: Session = Depends(get_db)):
    return svc.create_note(db, data)


@router.patch("/notes/{nid}", response_model=NoteOut)
def edit_note(nid: int, data: NoteUpdate, db: Session = Depends(get_db)):
    return svc.update_note(db, nid, data)


@router.delete("/notes/{nid}")
def del_note(nid: int, db: Session = Depends(get_db)):
    svc.delete_generic(db, Note, nid)
    return {"ok": True}


@router.get("/wishlist", response_model=list[WishlistOut])
def wishes(status: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    return svc.list_wishes(db, status, q)


@router.post("/wishlist", response_model=WishlistOut)
def add_wish(data: WishlistCreate, db: Session = Depends(get_db)):
    return svc.create_wish(db, data)


@router.patch("/wishlist/{wid}", response_model=WishlistOut)
def edit_wish(wid: int, data: WishlistUpdate, db: Session = Depends(get_db)):
    return svc.update_wish(db, wid, data)


@router.delete("/wishlist/{wid}")
def del_wish(wid: int, db: Session = Depends(get_db)):
    svc.delete_generic(db, WishlistItem, wid)
    return {"ok": True}


@router.get("/courses", response_model=list[CourseOut])
def courses(status: str | None = None, q: str | None = None, db: Session = Depends(get_db)):
    return svc.list_courses(db, status, q)


@router.post("/courses", response_model=CourseOut)
def add_course(data: CourseCreate, db: Session = Depends(get_db)):
    return svc.create_course(db, data)


@router.patch("/courses/{cid}", response_model=CourseOut)
def edit_course(cid: int, data: CourseUpdate, db: Session = Depends(get_db)):
    return svc.update_course(db, cid, data)


@router.delete("/courses/{cid}")
def del_course(cid: int, db: Session = Depends(get_db)):
    svc.delete_generic(db, Course, cid)
    return {"ok": True}


@router.get("/memory", response_model=list[MemoryFactOut])
def facts(db: Session = Depends(get_db)):
    return svc.list_facts(db)


@router.post("/memory", response_model=MemoryFactOut)
def add_fact(data: MemoryFactIn, db: Session = Depends(get_db)):
    return svc.add_fact(db, data)


@router.delete("/memory/{fid}")
def del_fact(fid: int, db: Session = Depends(get_db)):
    svc.delete_generic(db, MemoryFact, fid)
    return {"ok": True}


@router.get("/search")
def search(q: str, db: Session = Depends(get_db)):
    return global_search(db, q)
