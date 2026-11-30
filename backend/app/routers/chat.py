from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.agent import run_chat
from app.ai.tools.definitions import UNDO_DELETERS
from app.db import get_db
from app.models import ActionLog, ChatMessage, Conversation
from app.schemas import ChatMessageOut, ChatRequest, ChatResponse, ConversationOut
from app.services.common import NotFound

router = APIRouter(prefix="/api", tags=["assistant"])


@router.post("/chat", response_model=ChatResponse)
def chat(data: ChatRequest, db: Session = Depends(get_db)):
    return run_chat(db, data.message, data.conversation_id, data.language)


@router.get("/conversations", response_model=list[ConversationOut])
def conversations(db: Session = Depends(get_db)):
    return list(db.scalars(select(Conversation).order_by(Conversation.updated_at.desc()).limit(50)))


@router.get("/conversations/{cid}/messages", response_model=list[ChatMessageOut])
def messages(cid: int, db: Session = Depends(get_db)):
    return list(db.scalars(select(ChatMessage).where(ChatMessage.conversation_id == cid).order_by(ChatMessage.id)))


@router.delete("/conversations/{cid}")
def delete_conversation(cid: int, db: Session = Depends(get_db)):
    conv = db.get(Conversation, cid)
    if conv:
        db.execute(ChatMessage.__table__.delete().where(ChatMessage.conversation_id == cid))
        db.delete(conv)
        db.commit()
    return {"ok": True}


@router.post("/actions/{aid}/undo")
def undo(aid: int, db: Session = Depends(get_db)):
    act = db.get(ActionLog, aid)
    if not act or not act.undoable:
        raise HTTPException(400, "This action can't be undone")
    if act.undone:
        return {"ok": True, "already": True}
    deleter = UNDO_DELETERS.get(act.entity_type)
    if deleter is None:
        raise HTTPException(400, "This action can't be undone")
    for eid in act.entity_ids:
        try:
            deleter(db, eid)
        except NotFound:
            pass
    act.undone = True
    # Mark it on the chat message too, so the UI shows it after reload.
    for msg in db.scalars(select(ChatMessage).where(ChatMessage.role == "assistant").order_by(ChatMessage.id.desc()).limit(200)):
        if any(a.get("id") == aid for a in msg.actions or []):
            msg.actions = [{**a, "undone": True} if a.get("id") == aid else a for a in msg.actions]
    db.commit()
    return {"ok": True}
