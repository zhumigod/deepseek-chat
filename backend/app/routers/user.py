from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..services.deepseek import DeepSeekError, fetch_balance

router = APIRouter(prefix="/api/user", tags=["user"])


class ApiKeyIn(BaseModel):
    api_key: str = ""


@router.put("/api-key")
def set_api_key(body: ApiKeyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.api_key = body.api_key.strip() or None
    db.commit()
    return {"has_api_key": bool(user.api_key)}


@router.get("/balance")
async def balance(user: User = Depends(get_current_user)):
    key = user.api_key or settings.deepseek_api_key
    if not key:
        return {"available": False, "reason": "未配置 API Key"}
    try:
        return await fetch_balance(key)
    except Exception as e:  # 网络/Key 无效时降级展示
        return {"available": False, "reason": str(e)}
