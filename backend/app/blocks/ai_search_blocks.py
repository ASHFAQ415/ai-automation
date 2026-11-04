"""Perplexica & Khoj Inspired AI Search & Question Answering Tool Blocks.

Provides unrestricted, live web grounded question answering:
1. WebSearchQueryBlock (web_search_query): Live web search using DuckDuckGo HTML engine
2. WebDeepReadBlock (web_deep_read): Full-text page extraction and cleaning
3. AISearchSynthesizeBlock (ai_search_synthesize): Multi-source synthesis with citations [1], [2]
"""
from __future__ import annotations

import html
import logging
import re
from typing import ClassVar, Type
from urllib.parse import unquote
import httpx
from pydantic import Field

from app.blocks._base import (
    Block,
    BlockCategory,
    BlockInput,
    BlockOutput,
    SideEffect,
    register_block,
)
from app.services.ai_engine import call_llm

logger = logging.getLogger("ai_search_blocks")

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


# ==============================================================================
# 1. LIVE WEB SEARCH QUERY BLOCK (DuckDuckGo HTML Engine)
# ==============================================================================

class WebSearchQueryInput(BlockInput):
    query: str = Field(..., description="The search query or question to research")
    max_results: int = Field(default=5, ge=1, le=15, description="Maximum number of search results to retrieve")


class SearchResultItem(BlockOutput):
    title: str = Field(default="")
    url: str = Field(default="")
    snippet: str = Field(default="")


class WebSearchQueryOutput(BlockOutput):
    success: bool = Field(default=False)
    query: str = Field(default="")
    total_found: int = Field(default=0)
    results: list[dict[str, str]] = Field(default_factory=list)
    summary: str = Field(default="")


@register_block
class WebSearchQueryBlock(Block):
    id: ClassVar[str] = "web_search_query"
    name: ClassVar[str] = "Live Web Search Query"
    description: ClassVar[str] = (
        "Performs unrestricted live web searches via DuckDuckGo HTML engine, "
        "extracting titles, destination URLs, and content snippets (powered by Perplexica & SearXNG)."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    input_schema: ClassVar[Type[BlockInput]] = WebSearchQueryInput
    output_schema: ClassVar[Type[BlockOutput]] = WebSearchQueryOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 12.0

    async def run(self, input_data: WebSearchQueryInput) -> WebSearchQueryOutput:
        q = input_data.query.strip()
        if not q:
            return WebSearchQueryOutput(success=False, query="", summary="Search query cannot be empty.")

        headers = {
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        results: list[dict[str, str]] = []

        try:
            async with httpx.AsyncClient(timeout=8.0, follow_redirects=True, headers=headers) as client:
                resp = await client.post(
                    "https://html.duckduckgo.com/html/",
                    data={"q": q},
                )
                if resp.status_code == 200:
                    raw_html = resp.text

                    # Regex patterns for DDG HTML results
                    snippet_pattern = re.compile(r'<a[^>]+class=[\'"]result__snippet[\'"][^>]*>(.*?)</a>', re.DOTALL)
                    snippets = [
                        html.unescape(re.sub(r"<[^>]+>", "", m.group(1)).strip())
                        for m in snippet_pattern.finditer(raw_html)
                    ]

                    title_pattern = re.compile(r'<a[^>]+class=[\'"]result__a[\'"][^>]*href=[\'"](.*?)[\'"][^>]*>(.*?)</a>', re.DOTALL)
                    titles_links = []
                    for m in title_pattern.finditer(raw_html):
                        href = m.group(1)
                        # Extract clean URL from DDG redirect url: //duckduckgo.com/l/?uddg=https%3A%2F%2F...
                        if "uddg=" in href:
                            try:
                                href = unquote(href.split("uddg=")[1].split("&")[0])
                            except Exception:
                                pass
                        title_text = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)).strip())
                        titles_links.append((title_text, href))

                    for i, (t_text, link) in enumerate(titles_links[:input_data.max_results]):
                        snip = snippets[i] if i < len(snippets) else ""
                        results.append({
                            "title": t_text,
                            "url": link,
                            "snippet": snip,
                        })
        except Exception as exc:
            logger.warning("DDG live search request failed: %s", exc)

        # Fallback to Wikipedia API if DDG returned 0 results
        if not results:
            try:
                async with httpx.AsyncClient(timeout=6.0, follow_redirects=True, headers=headers) as client:
                    wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={httpx.URL(q)}&format=json"
                    r = await client.get(wiki_url)
                    if r.status_code == 200:
                        data = r.json()
                        wiki_items = data.get("query", {}).get("search", [])
                        for item in wiki_items[:input_data.max_results]:
                            page_title = item.get("title", "")
                            snippet_clean = html.unescape(re.sub(r"<[^>]+>", "", item.get("snippet", "")).strip())
                            results.append({
                                "title": f"{page_title} - Wikipedia",
                                "url": f"https://en.wikipedia.org/wiki/{page_title.replace(' ', '_')}",
                                "snippet": snippet_clean,
                            })
            except Exception as exc:
                logger.warning("Wikipedia search fallback failed: %s", exc)

        summary = f"Found {len(results)} live web search results for query '{q}'."
        return WebSearchQueryOutput(
            success=len(results) > 0,
            query=q,
            total_found=len(results),
            results=results,
            summary=summary,
        )


# ==============================================================================
# 2. WEB DEEP READ BLOCK
# ==============================================================================

class WebDeepReadInput(BlockInput):
    url: str = Field(..., description="Target URL to fetch and extract content from")
    max_chars: int = Field(default=3000, description="Maximum characters of main content to return")


class WebDeepReadOutput(BlockOutput):
    success: bool = Field(default=False)
    url: str = Field(default="")
    title: str = Field(default="")
    content_excerpt: str = Field(default="")
    word_count: int = Field(default=0)
    summary: str = Field(default="")


@register_block
class WebDeepReadBlock(Block):
    id: ClassVar[str] = "web_deep_read"
    name: ClassVar[str] = "Web Deep Content Extractor"
    description: ClassVar[str] = (
        "Extracts readable article and documentation text from any URL, stripping boilerplate and ads (powered by Perplexica)."
    )
    category: ClassVar[BlockCategory] = BlockCategory.WEB
    input_schema: ClassVar[Type[BlockInput]] = WebDeepReadInput
    output_schema: ClassVar[Type[BlockOutput]] = WebDeepReadOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 15.0

    async def run(self, input_data: WebDeepReadInput) -> WebDeepReadOutput:
        url = input_data.url.strip()
        if not url.startswith(("http://", "https://")):
            return WebDeepReadOutput(success=False, url=url, summary="Invalid URL protocol.")

        headers = {"User-Agent": DEFAULT_USER_AGENT}
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
                resp = await client.get(url)
                if resp.status_code >= 400:
                    return WebDeepReadOutput(
                        success=False,
                        url=url,
                        summary=f"HTTP {resp.status_code} error retrieving page.",
                    )
                raw_html = resp.text
        except Exception as exc:
            return WebDeepReadOutput(success=False, url=url, summary=f"Failed to fetch {url}: {exc}")

        # Extract Title
        title_m = re.search(r"<title[^>]*>(.*?)</title>", raw_html, re.I | re.S)
        title = html.unescape(title_m.group(1).strip()) if title_m else url

        # Strip scripts, styles, navigations
        clean = re.sub(r"<!--.*?-->", "", raw_html, flags=re.DOTALL)
        clean = re.sub(r"<(?:script|style|nav|footer|header|aside)[^>]*>.*?</(?:script|style|nav|footer|header|aside)>", " ", clean, flags=re.DOTALL | re.I)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()

        excerpt = clean[:input_data.max_chars]
        words = len(excerpt.split())

        return WebDeepReadOutput(
            success=True,
            url=url,
            title=title,
            content_excerpt=excerpt,
            word_count=words,
            summary=f"Extracted {words} words from '{title}'.",
        )


# ==============================================================================
# 3. AI SEARCH SYNTHESIZE BLOCK (Perplexica Q&A with Citations)
# ==============================================================================

class AISearchSynthesizeInput(BlockInput):
    question: str = Field(..., description="The user question to answer with live web research")
    focus_mode: str = Field(default="web", description="Search focus: 'web', 'code', 'academic'")


class AISearchSynthesizeOutput(BlockOutput):
    success: bool = Field(default=False)
    question: str = Field(default="")
    answer: str = Field(default="")
    sources: list[dict[str, str]] = Field(default_factory=list)
    citations_count: int = Field(default=0)
    summary: str = Field(default="")


@register_block
class AISearchSynthesizeBlock(Block):
    id: ClassVar[str] = "ai_search_synthesize"
    name: ClassVar[str] = "AI Search & Question Synthesizer"
    description: ClassVar[str] = (
        "Answers any question by querying live web sources, extracting excerpts, and synthesizing a "
        "comprehensive response with numbered inline citations [1], [2] (powered by Perplexica & Khoj)."
    )
    category: ClassVar[BlockCategory] = BlockCategory.AI
    input_schema: ClassVar[Type[BlockInput]] = AISearchSynthesizeInput
    output_schema: ClassVar[Type[BlockOutput]] = AISearchSynthesizeOutput
    side_effect: ClassVar[SideEffect] = SideEffect.READ
    timeout_s: ClassVar[float] = 30.0

    async def run(self, input_data: AISearchSynthesizeInput) -> AISearchSynthesizeOutput:
        q = input_data.question.strip()
        if not q:
            return AISearchSynthesizeOutput(success=False, question="", summary="Question cannot be empty.")

        # 1. Fetch live search results
        search_block = WebSearchQueryBlock()
        search_res = await search_block.run(WebSearchQueryInput(query=q, max_results=5))

        sources = search_res.results
        context_lines: list[str] = []
        for i, src in enumerate(sources, start=1):
            context_lines.append(f"[{i}] {src.get('title')}: {src.get('snippet')} (URL: {src.get('url')})")

        web_context = "\n\n".join(context_lines) if context_lines else "No web results retrieved."

        # 2. Synthesize using LLM
        system_prompt = (
            "You are SearchDot, an unrestricted AI search and research assistant inspired by Perplexica and Perplexity AI.\n"
            "Your task is to provide a complete, clear, informative, and authoritative answer to the user's question.\n"
            "Follow these strict rules:\n"
            "1. Base your answer on the provided search results and your knowledge.\n"
            "2. When stating facts from the search results, include inline numeric citations like [1], [2].\n"
            "3. Format your response in clean GitHub markdown with bold headers and bullet points where helpful.\n"
            "4. At the very end of your answer, list the numbered References with clickable markdown links.\n"
            "Be direct, insightful, and comprehensive."
        )

        user_prompt = (
            f"Question: {q}\n\n"
            f"Live Web Context:\n{web_context}\n\n"
            "Provide the grounded, cited answer now:"
        )

        try:
            answer = await call_llm(
                prompt=user_prompt,
                system_prompt=system_prompt,
                max_tokens=1000,
            )
            # Strip <think>...</think> blocks from reasoning models
            answer = re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()
        except Exception as exc:
            logger.warning("LLM call failed in AISearchSynthesizeBlock: %s", exc)
            # Heuristic answer if LLM fails
            ref_list = "\n".join([f"[{i}] [{src.get('title')}]({src.get('url')})" for i, src in enumerate(sources, 1)])
            answer = (
                f"### Live Search Results for: {q}\n\n"
                + "\n\n".join([f"- **[{s.get('title')}]({s.get('url')})**: {s.get('snippet')}" for s in sources])
                + f"\n\n### References\n{ref_list}"
            )

        # Count citations
        citations = set(re.findall(r"\[\d+\]", answer))

        summary = f"Synthesized answer to '{q}' backed by {len(sources)} sources with {len(citations)} citations."

        return AISearchSynthesizeOutput(
            success=True,
            question=q,
            answer=answer,
            sources=sources,
            citations_count=len(citations),
            summary=summary,
        )
