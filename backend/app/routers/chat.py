"""SSE 流式对话：深度思考 / 联网搜索 / 模型切换 / 重新生成。"""
import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import Conversation, Message, User
from ..services.deepseek import stream_chat
from ..services.search import SearchError, web_search

router = APIRouter(prefix="/api/conversations", tags=["chat"])

HISTORY_LIMIT = 20

SEARCH_SYSTEM = (
    "你是 DeepSeek 智能助手。以下是针对用户最新问题联网搜索到的网页资料，"
    "请优先结合这些资料回答，并在合适处标注来源序号；资料不足时再用自身知识补充。\n\n"
    "{context}"
)


class ChatIn(BaseModel):
    content: Optional[str] = None
    model: str = "flash"          # flash | v4-pro
    thinking: bool = False        # 深度思考
    search: bool = False          # 联网搜索
    regenerate: bool = False      # 重新生成最后一条回答


def sse(obj: dict) -> str:
    return "data: " + json.dumps(obj, ensure_ascii=False) + "\n\n"


def _owned_conv(cid: int, user: User, db: Session) -> Conversation:
    conv = db.get(Conversation, cid)
    if conv is None or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conv


@router.post("/{cid}/chat")
async def chat(cid: int, body: ChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    conv = _owned_conv(cid, user, db)

    if body.regenerate:
        db.flush()
        msgs = (
            db.query(Message)
            .filter(Message.conversation_id == conv.id)
            .order_by(Message.id)
            .all()
        )
        last = msgs[-1] if msgs else None
        if last is None or last.role != "assistant":
            raise HTTPException(status_code=400, detail="没有可重新生成的回答")
        db.delete(last)
        db.flush()
        msgs = msgs[:-1]
        user_text = msgs[-1].content if msgs else ""
    else:
        user_text = (body.content or "").strip()
        if not user_text:
            raise HTTPException(status_code=400, detail="消息内容不能为空")
        db.add(Message(conversation_id=conv.id, role="user", content=user_text))
        db.commit()  # 提问先落库：即使回答失败或被停止，刷新后提问仍在
        msgs = (
            db.query(Message)
            .filter(Message.conversation_id == conv.id)
            .order_by(Message.id)
            .all()
        )

    history = [{"role": m.role, "content": m.content} for m in msgs][-HISTORY_LIMIT:]

    sources, search_error = [], None
    if body.search:
        try:
            sources = await web_search(user_text)
        except Exception as e:
            search_error = str(e)

    llm_messages = list(history)
    if sources:
        context = "\n".join(f"[{i+1}] {s['title']}\n{s['snippet']}\n链接: {s['url']}" for i, s in enumerate(sources))
        llm_messages = [{"role": "system", "content": SEARCH_SYSTEM.format(context=context)}] + llm_messages

    if body.thinking:
        model_id = settings.model_thinking
    else:
        model_id = settings.model_flash if body.model == "flash" else settings.model_v4_pro

    api_key = user.api_key or settings.deepseek_api_key

    async def event_stream():
        yield sse({"type": "start", "model": body.model, "thinking": body.thinking, "search": body.search})
        if body.search:
            yield sse({"type": "search", "sources": sources, "error": search_error})
        if not api_key:
            yield sse({"type": "error", "message": "未配置 DeepSeek API Key：请点击左下角「更换 API Key」填写，或在服务端 .env 配置 DEEPSEEK_API_KEY"})
            return
        content_parts, reasoning_parts = [], []

        def persist() -> tuple:
            """保存回答（可为不完整内容）；返回 (消息, 自动命名的新标题或 None)。"""
            msg = Message(
                conversation_id=conv.id,
                role="assistant",
                content="".join(content_parts),
                reasoning="".join(reasoning_parts) or None,
                sources=sources or None,
                model=body.model,
            )
            db.add(msg)
            conv.updated_at = datetime.utcnow()
            new_title = None
            if conv.title == "新会话" and user_text:
                conv.title = user_text[:20]
                new_title = conv.title
            db.commit()
            return msg, new_title

        completed = failed = False
        try:
            async for delta in stream_chat(llm_messages, model_id, api_key):
                if body.thinking and delta["reasoning"]:
                    reasoning_parts.append(delta["reasoning"])
                    yield sse({"type": "reasoning", "delta": delta["reasoning"]})
                if delta["content"]:
                    content_parts.append(delta["content"])
                    yield sse({"type": "content", "delta": delta["content"]})
            completed = True
        except Exception as e:
            failed = True
            yield sse({"type": "error", "message": str(e)})
            return
        finally:
            # 用户点「停止生成」或断开连接：保留已生成的部分内容
            if not completed and not failed and (content_parts or reasoning_parts):
                try:
                    persist()
                except Exception:
                    db.rollback()

        assistant, new_title = persist()
        if new_title:
            yield sse({"type": "title", "id": conv.id, "title": new_title})
        yield sse({"type": "done", "message_id": assistant.id})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )
