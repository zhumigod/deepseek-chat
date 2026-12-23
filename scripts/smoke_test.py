"""离线全链路冒烟测试：sqlite + 本地 stub LLM（不依赖外网/MySQL/真实 Key）。

运行：cd backend && python ../scripts/smoke_test.py
覆盖：健康检查/注册/登录/鉴权/会话CRUD/SSE流式/深度思考/联网搜索/自动命名/重新生成/余额/Key/级联删除。
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import AsyncMock, patch

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(HERE, "..", "backend")
sys.path.insert(0, BACKEND)
os.chdir(BACKEND)

DB_FILE = os.path.join(BACKEND, "smoke_test.db")
if os.path.exists(DB_FILE):
    os.remove(DB_FILE)

os.environ["DATABASE_URL"] = "sqlite:///./smoke_test.db"
os.environ["DEEPSEEK_BASE_URL"] = "http://127.0.0.1:8765"
os.environ["DEEPSEEK_API_KEY"] = "sk-test"
os.environ["JWT_SECRET"] = "smoke-secret"

STUB_PORT = 8765


class StubHandler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        self.rfile.read(length)
        if self.path != "/chat/completions":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        chunks = [
            {"choices": [{"delta": {"reasoning_content": "先拆解问题："}}]},
            {"choices": [{"delta": {"reasoning_content": "用户要一个 Markdown 示例。"}}]},
            {"choices": [{"delta": {"content": "# 标题\n"}}]},
            {"choices": [{"delta": {"content": "这是 **流式** 输出，含表格与代码：\n"}}]},
            {"choices": [{"delta": {"content": "| a | b |\n|---|---|\n| 1 | 2 |\n"}}]},
            {"choices": [{"delta": {"content": "```python\nprint('hello')\n```"}}]},
        ]
        for c in chunks:
            self.wfile.write(("data: " + json.dumps(c, ensure_ascii=False) + "\n\n").encode())
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()

    def do_GET(self):
        if self.path == "/user/balance":
            body = json.dumps({"is_available": True, "balance_infos": [{"total_balance": "11.87", "currency": "CNY"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", STUB_PORT), StubHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    from fastapi.testclient import TestClient
    from app.main import app

    passed = []

    def ok(name):
        passed.append(name)
        print("PASS:", name)

    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200 and r.json()["status"] == "ok"
        ok("health")

        r = client.post("/api/auth/register", json={"username": "alice", "password": "secret123"})
        assert r.status_code == 200, r.text
        token = r.json()["token"]
        auth = {"Authorization": "Bearer " + token}
        ok("register")

        r = client.post("/api/auth/register", json={"username": "alice", "password": "secret123"})
        assert r.status_code == 400
        ok("register duplicate 400")

        r = client.post("/api/auth/login", json={"username": "alice", "password": "wrong"})
        assert r.status_code == 401
        r = client.post("/api/auth/login", json={"username": "alice", "password": "secret123"})
        assert r.status_code == 200
        ok("login wrong/correct")

        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/auth/me", headers=auth).json()["username"] == "alice"
        ok("auth guard")

        r = client.post("/api/conversations", json={}, headers=auth)
        cid = r.json()["id"]
        assert r.json()["title"] == "新会话"
        assert len(client.get("/api/conversations", headers=auth).json()) == 1
        ok("conversation create/list")

        fake_sources = [{"title": "DeepSeek 官网", "url": "https://deepseek.com", "snippet": "示例来源"}]
        with patch("app.routers.chat.web_search", new=AsyncMock(return_value=fake_sources)):
            events = []
            with client.stream(
                "POST", f"/api/conversations/{cid}/chat",
                json={"content": "给我一个 Markdown 示例", "model": "flash", "thinking": True, "search": True},
                headers=auth,
            ) as resp:
                assert resp.status_code == 200
                assert resp.headers["content-type"].startswith("text/event-stream")
                for line in resp.iter_lines():
                    if line.startswith("data:"):
                        events.append(json.loads(line[5:]))
        types = [e["type"] for e in events]
        assert types[0] == "start" and types[-1] == "done", types
        assert "search" in types and "reasoning" in types and "content" in types and "title" in types, types
        assert next(e for e in events if e["type"] == "search")["sources"] == fake_sources
        ok("SSE stream: start/search/reasoning/content/title/done")

        msgs = client.get(f"/api/conversations/{cid}/messages", headers=auth).json()
        assert len(msgs) == 2
        assistant = msgs[1]
        assert assistant["reasoning"] and "流式" in assistant["content"]
        assert assistant["sources"] == fake_sources and assistant["model"] == "flash"
        assert client.get("/api/conversations", headers=auth).json()[0]["title"] == "给我一个 Markdown 示例"
        ok("persist reasoning/sources + auto title")

        with patch("app.routers.chat.web_search", new=AsyncMock(return_value=fake_sources)):
            with client.stream(
                "POST", f"/api/conversations/{cid}/chat",
                json={"regenerate": True, "model": "v4-pro", "thinking": False, "search": False},
                headers=auth,
            ) as resp:
                assert resp.status_code == 200
                body = "".join(resp.iter_lines())
        assert '"type": "done"' in body or '"type":"done"' in body
        msgs = client.get(f"/api/conversations/{cid}/messages", headers=auth).json()
        assert len(msgs) == 2 and msgs[1]["model"] == "v4-pro" and msgs[1]["reasoning"] is None
        ok("regenerate + model switch")

        r = client.patch(f"/api/conversations/{cid}", json={"title": " renamed "}, headers=auth)
        assert r.json()["title"] == "renamed"
        ok("rename")

        r = client.get("/api/user/balance", headers=auth)
        assert r.json()["available"] is True and r.json()["total_balance"] == "11.87"
        ok("balance proxy")

        client.put("/api/user/api-key", json={"api_key": "sk-mine"}, headers=auth)
        assert client.get("/api/auth/me", headers=auth).json()["has_api_key"] is True
        client.put("/api/user/api-key", json={"api_key": ""}, headers=auth)
        assert client.get("/api/auth/me", headers=auth).json()["has_api_key"] is False
        ok("user api key set/clear")

        # 越权：另一个用户访问 alice 的会话
        t2 = client.post("/api/auth/register", json={"username": "bob", "password": "secret123"}).json()["token"]
        h2 = {"Authorization": "Bearer " + t2}
        assert client.get(f"/api/conversations/{cid}/messages", headers=h2).status_code == 404
        assert client.delete(f"/api/conversations/{cid}", headers=h2).status_code == 404
        ok("ownership 404")

        assert client.delete(f"/api/conversations/{cid}", headers=auth).json()["ok"] is True
        assert client.get(f"/api/conversations/{cid}/messages", headers=auth).status_code == 404
        ok("delete cascade")

    server.shutdown()
    server.server_close()
    from app.database import engine
    engine.dispose()
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
    print(f"\nALL {len(passed)} CHECKS PASSED")


if __name__ == "__main__":
    main()
