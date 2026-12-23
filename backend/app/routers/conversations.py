from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Conversation, Message, User

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


class ConversationIn(BaseModel):
    title: Optional[str] = Field(default=None, max_length=128)


class RenameIn(BaseModel):
    title: str = Field(min_length=1, max_length=128)


def _get_owned(cid: int, user: User, db: Session) -> Conversation:
    conv = db.get(Conversation, cid)
    if conv is None or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conv


def _conv_out(conv: Conversation) -> dict:
    return {"id": conv.id, "title": conv.title, "created_at": conv.created_at.isoformat(), "updated_at": conv.updated_at.isoformat()}


@router.get("")
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = (
        db.query(Conversation)
        .filter(Conversation.user_id == user.id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .all()
    )
    return [_conv_out(c) for c in convs]


@router.post("")
def create_conversation(body: ConversationIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = Conversation(user_id=user.id, title=(body.title or "新会话").strip() or "新会话")
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _conv_out(conv)


@router.patch("/{cid}")
def rename_conversation(cid: int, body: RenameIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _get_owned(cid, user, db)
    conv.title = body.title.strip()
    db.commit()
    return _conv_out(conv)


@router.delete("/{cid}")
def delete_conversation(cid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _get_owned(cid, user, db)
    db.delete(conv)
    db.commit()
    return {"ok": True}


@router.get("/{cid}/messages")
def list_messages(cid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _get_owned(cid, user, db)
    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "reasoning": m.reasoning,
            "sources": m.sources,
            "model": m.model,
            "created_at": m.created_at.isoformat(),
        }
        for m in conv.messages
    ]
