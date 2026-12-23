import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .routers import auth, chat, conversations, user

app = FastAPI(title="DeepSeek Chat API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(user.router)
app.include_router(conversations.router)
app.include_router(chat.router)


@app.on_event("startup")
def startup():
    # MySQL 容器启动较慢，重试等待就绪
    for attempt in range(30):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception:
            if attempt == 29:
                raise
            time.sleep(2)


@app.get("/api/health")
def health():
    return {"status": "ok"}
