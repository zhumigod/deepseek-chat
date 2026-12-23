"""DeepSeek 开放平台流式客户端（OpenAI 兼容协议）。"""
import json

import httpx

from ..config import settings


class DeepSeekError(Exception):
    pass


async def stream_chat(messages: list, model: str, api_key: str):
    """逐块 yield {"reasoning": str, "content": str}，reasoning 仅深度思考模型返回。"""
    url = settings.deepseek_base_url.rstrip("/") + "/chat/completions"
    headers = {"Authorization": "Bearer " + api_key}
    payload = {"model": model, "messages": messages, "stream": True}
    timeout = httpx.Timeout(180.0, connect=15.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream("POST", url, json=payload, headers=headers) as resp:
            if resp.status_code != 200:
                body = (await resp.aread()).decode("utf-8", "replace")[:300]
                raise DeepSeekError(f"DeepSeek 接口返回 {resp.status_code}: {body}")
            async for line in resp.aiter_lines():
                line = line.strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                delta = choices[0].get("delta") or {}
                yield {
                    "reasoning": delta.get("reasoning_content") or "",
                    "content": delta.get("content") or "",
                }


async def fetch_balance(api_key: str) -> dict:
    url = settings.deepseek_base_url.rstrip("/") + "/user/balance"
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, headers={"Authorization": "Bearer " + api_key})
        if resp.status_code != 200:
            raise DeepSeekError(f"余额接口返回 {resp.status_code}")
        data = resp.json()
    infos = data.get("balance_infos") or []
    info = infos[0] if infos else {}
    return {
        "available": bool(data.get("is_available")),
        "total_balance": info.get("total_balance", "0"),
        "currency": info.get("currency", "CNY"),
    }
