"""联网搜索：auto(bing+duckduckgo) / bing / duckduckgo / tavily / bocha，统一返回来源列表。"""
from urllib.parse import parse_qs, urlparse

import httpx
from bs4 import BeautifulSoup

from ..config import settings

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


class SearchError(Exception):
    pass


async def web_search(query: str, limit: int = 5) -> list:
    provider = settings.search_provider.lower()
    if provider == "tavily" and settings.tavily_api_key:
        return await _tavily(query, limit)
    if provider == "bocha" and settings.bocha_api_key:
        return await _bocha(query, limit)
    if provider == "bing":
        return await _bing(query, limit)
    if provider == "duckduckgo":
        return await _duckduckgo(query, limit)
    # auto（默认）：按顺序回退，兼顾国内网络（DDG 常不可达）与 Bing 限流
    errors = []
    for fn in (_bing, _duckduckgo):
        try:
            return await fn(query, limit)
        except Exception as e:
            errors.append(f"{fn.__name__[1:]}: {e}")
    raise SearchError("联网搜索失败：" + "；".join(errors))



async def _tavily(query: str, limit: int) -> list:
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            "https://api.tavily.com/search",
            json={"api_key": settings.tavily_api_key, "query": query, "max_results": limit},
        )
        resp.raise_for_status()
        data = resp.json()
    return [
        {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", "")[:300]}
        for r in data.get("results", [])
    ]


async def _bocha(query: str, limit: int) -> list:
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            "https://api.bochaai.com/v1/web-search",
            headers={"Authorization": "Bearer " + settings.bocha_api_key},
            json={"query": query, "count": limit, "summary": True},
        )
        resp.raise_for_status()
        data = resp.json()
    pages = ((data.get("data") or {}).get("webPages") or {}).get("value") or []
    return [
        {"title": p.get("name", ""), "url": p.get("url", ""), "snippet": (p.get("summary") or p.get("snippet") or "")[:300]}
        for p in pages
    ]


async def _bing(query: str, limit: int) -> list:
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(
            "https://cn.bing.com/search",
            params={"q": query, "setlang": "zh-hans"},
            headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"},
        )
        resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for item in soup.select("li.b_algo")[:limit]:
        a = item.select_one("h2 a")
        if not a:
            continue
        href = a.get("href", "")
        if href.startswith("/"):
            href = "https://cn.bing.com" + href
        p = item.select_one(".b_caption p") or item.select_one("p")
        results.append(
            {"title": a.get_text(" ", strip=True), "url": href, "snippet": p.get_text(" ", strip=True)[:300] if p else ""}
        )
    if not results:
        raise SearchError("Bing 未获取到结果（可能被限流）")
    return results


async def _duckduckgo(query: str, limit: int) -> list:
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        resp = await client.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={"User-Agent": UA},
        )
        resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    results = []
    for item in soup.select(".result")[:limit]:
        a = item.select_one("a.result__a")
        if not a:
            continue
        href = a.get("href", "")
        if href.startswith("//duckduckgo.com/l/") or "uddg=" in href:
            href = parse_qs(urlparse(href).query).get("uddg", [href])[0]
        snippet_el = item.select_one(".result__snippet")
        results.append(
            {"title": a.get_text(strip=True), "url": href, "snippet": snippet_el.get_text(strip=True)[:300] if snippet_el else ""}
        )
    if not results:
        raise SearchError("联网搜索未获取到结果（网络受限或提供方不可用）")
    return results
