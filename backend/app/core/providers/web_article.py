from __future__ import annotations

import json
import re
from dataclasses import dataclass
from html import unescape

import httpx
from bs4 import BeautifulSoup
from trafilatura import extract

from app.models.source import SourceDocument

try:
    from playwright.async_api import TimeoutError as PlaywrightTimeoutError
    from playwright.async_api import async_playwright
except Exception:  # pragma: no cover - optional dependency at runtime
    async_playwright = None
    PlaywrightTimeoutError = Exception


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}


@dataclass
class ArticleFetchResult:
    html: str
    final_url: str
    fetch_mode: str


class ArticleFetchError(RuntimeError):
    pass


class WebArticleProvider:
    async def fetch(self, url: str) -> SourceDocument:
        http_error = ""
        try:
            result = await self._fetch_with_http(url)
        except Exception as exc:
            result = None
            http_error = str(exc)

        if result is None or not self._is_article_like(result.html):
            try:
                result = await self._fetch_with_browser(url)
            except Exception as exc:
                browser_error = str(exc)
                detail = browser_error or http_error or "Article fetch failed"
                raise ArticleFetchError(
                    f"网页抓取失败：HTTP 模式不可用，浏览器回退也失败。{detail}"
                ) from exc

        if self._is_zhihu_block_page(result.html):
            raise ArticleFetchError(
                "知乎专栏当前返回风控页面，匿名抓取不可用。需要登录态 Cookie 或站点级授权方案。"
            )

        title, author, published_at, text = self._extract_article_content(result.html)
        if len(text) < 120:
            raise ArticleFetchError("网页抓取成功，但未能提取到足够的正文内容。")

        return SourceDocument(
            source_url=result.final_url,
            platform=self._detect_platform(result.final_url),
            content_type="article",
            title=title or "Untitled Article",
            author=author,
            published_at=published_at,
            raw_text=text,
            html=result.html,
            description=f"Fetched via {result.fetch_mode}",
        )

    async def _fetch_with_http(self, url: str) -> ArticleFetchResult:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=20.0,
            verify=False,
            headers=DEFAULT_HEADERS,
        ) as client:
            response = await client.get(url)
            if response.status_code >= 400:
                raise ArticleFetchError(
                    f"HTTP fetch failed with status {response.status_code}"
                )
        return ArticleFetchResult(
            html=response.text,
            final_url=str(response.url),
            fetch_mode="http",
        )

    async def _fetch_with_browser(self, url: str) -> ArticleFetchResult:
        if async_playwright is None:
            raise ArticleFetchError("Playwright 未安装，无法启用浏览器抓取回退。")

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=DEFAULT_HEADERS["User-Agent"],
                locale="zh-CN",
            )
            page = await context.new_page()
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                try:
                    await page.wait_for_load_state("networkidle", timeout=8000)
                except PlaywrightTimeoutError:
                    pass
                html = await page.content()
                final_url = page.url
            finally:
                await context.close()
                await browser.close()

        return ArticleFetchResult(html=html, final_url=final_url, fetch_mode="browser")

    def _extract_article_content(self, html: str) -> tuple[str, str, str, str]:
        soup = BeautifulSoup(html, "html.parser")

        title = self._extract_title(soup)
        author = self._extract_author(soup)
        published_at = self._extract_published_at(soup)

        text = extract(
            html,
            include_comments=False,
            include_tables=False,
            favor_precision=True,
        )
        if not text:
            text = self._extract_json_backed_text(soup)
        if not text:
            text = soup.get_text("\n", strip=True)

        cleaned = self._clean_text(text)
        return title, author, published_at, cleaned

    def _extract_title(self, soup: BeautifulSoup) -> str:
        og_title = soup.find("meta", attrs={"property": "og:title"})
        if og_title and og_title.get("content"):
            return og_title["content"].strip()
        twitter_title = soup.find("meta", attrs={"name": "twitter:title"})
        if twitter_title and twitter_title.get("content"):
            return twitter_title["content"].strip()
        if soup.title and soup.title.string:
            return soup.title.string.strip()
        return ""

    def _extract_author(self, soup: BeautifulSoup) -> str:
        for attrs in (
            {"name": "author"},
            {"property": "article:author"},
            {"property": "og:article:author"},
        ):
            tag = soup.find("meta", attrs=attrs)
            if tag and tag.get("content"):
                return tag["content"].strip()
        return ""

    def _extract_published_at(self, soup: BeautifulSoup) -> str:
        for attrs in (
            {"property": "article:published_time"},
            {"name": "publish-date"},
            {"name": "article:published_time"},
        ):
            tag = soup.find("meta", attrs=attrs)
            if tag and tag.get("content"):
                return tag["content"].strip()
        return ""

    def _extract_json_backed_text(self, soup: BeautifulSoup) -> str:
        for script in soup.find_all("script"):
            content = script.string or script.get_text(strip=True)
            if not content or len(content) < 40:
                continue
            if "application/ld+json" in (script.get("type") or ""):
                try:
                    payload = json.loads(content)
                    if isinstance(payload, dict):
                        article_body = payload.get("articleBody") or payload.get(
                            "description"
                        )
                        if (
                            isinstance(article_body, str)
                            and len(article_body.strip()) > 120
                        ):
                            return article_body
                except Exception:
                    continue
        return ""

    def _clean_text(self, text: str) -> str:
        normalized = unescape(text).replace("\r", "\n")
        normalized = re.sub(r"\n{3,}", "\n\n", normalized)
        lines = [line.strip() for line in normalized.splitlines()]
        cleaned = [line for line in lines if len(line) > 2]
        return "\n\n".join(cleaned[:500])

    def _is_article_like(self, html: str) -> bool:
        if not html or len(html) < 500:
            return False
        lower = html.lower()
        blocked_markers = ["captcha", "forbidden", "访问受限", "安全验证", "verify"]
        if any(marker in lower for marker in blocked_markers):
            return False
        text = (
            extract(
                html, include_comments=False, include_tables=False, favor_precision=True
            )
            or ""
        )
        return len(text.strip()) >= 120

    def _is_zhihu_block_page(self, html: str) -> bool:
        lower = html.lower()
        return 'code":40362' in lower or "限制本次访问" in html or "知乎小管家" in html

    def _detect_platform(self, url: str) -> str:
        lowered = url.lower()
        if "zhihu.com" in lowered:
            return "zhihu"
        return "web"
