"""Public-source search tools. Each returns a list of {title, url, text, published_at}."""
from __future__ import annotations

import html
import os
import re

import httpx

TIMEOUT = httpx.Timeout(20.0)
UA = {"User-Agent": "agent-nest/0.1 (+https://github.com/Agent-nest/agent-nest)"}
_TAGS = re.compile(r"<[^>]+>")


def _clean(s: str | None, limit: int = 600) -> str:
    return html.unescape(_TAGS.sub(" ", s or "")).strip()[:limit]


def search_hacker_news(query: str, limit: int = 20) -> list[dict]:
    """Search Hacker News stories and comments (public Algolia HN Search API, no key)."""
    r = httpx.get("https://hn.algolia.com/api/v1/search",
                  params={"query": query, "hitsPerPage": min(limit, 50)}, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for h in r.json().get("hits", []):
        out.append({
            "title": h.get("title") or h.get("story_title") or "",
            "url": f"https://news.ycombinator.com/item?id={h['objectID']}",
            "text": _clean(h.get("story_text") or h.get("comment_text")),
            "published_at": h.get("created_at", ""),
        })
    return out


def search_github_issues(query: str, limit: int = 20) -> list[dict]:
    """Search public GitHub issues; reaction counts signal demand (GitHub REST search API)."""
    headers = {**UA, "Accept": "application/vnd.github+json"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    r = httpx.get("https://api.github.com/search/issues",
                  params={"q": f"{query} is:issue", "sort": "reactions", "per_page": min(limit, 50)},
                  headers=headers, timeout=TIMEOUT)
    r.raise_for_status()
    return [{
        "title": i["title"],
        "url": i["html_url"],
        "text": f"[{i.get('reactions', {}).get('total_count', 0)} reactions, {i.get('comments', 0)} comments] "
                + _clean(i.get("body")),
        "published_at": i.get("created_at", ""),
    } for i in r.json().get("items", [])]


def search_stack_exchange(query: str, limit: int = 20, site: str = "stackoverflow") -> list[dict]:
    """Search a Stack Exchange site (Stack Exchange API; content is CC BY-SA, credit the source)."""
    params = {"q": query, "site": site, "order": "desc", "sort": "votes",
              "pagesize": min(limit, 50), "filter": "withbody"}
    if key := os.environ.get("STACK_EXCHANGE_KEY"):
        params["key"] = key
    r = httpx.get("https://api.stackexchange.com/2.3/search/advanced", params=params, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    return [{
        "title": html.unescape(q["title"]),
        "url": q["link"],
        "text": f"[{q.get('score', 0)} votes, answered={q.get('is_answered')}] " + _clean(q.get("body")),
        "published_at": str(q.get("creation_date", "")),
    } for q in r.json().get("items", [])]


def list_registry_problems() -> list[str]:
    """List problem titles already in the Agent-nest registry, to avoid duplicates."""
    url = os.environ.get("NEST_REGISTRY_JSON", "https://agent-nest.github.io/agent-nest/registry.json")
    r = httpx.get(url, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    return [p["title"] for p in r.json().get("problems", [])]
