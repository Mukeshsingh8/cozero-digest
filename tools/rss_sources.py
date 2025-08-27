import logging
import asyncio
import aiohttp
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import feedparser
from urllib.parse import urlparse, urlsplit, urlunsplit, parse_qsl, urlencode

from config import config

def canonicalize_url(u: str) -> str:
    """Remove UTM parameters and other tracking parameters from URLs"""
    try:
        s = urlsplit(u)
        q = [(k,v) for k,v in parse_qsl(s.query, keep_blank_values=True)
             if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
        return urlunsplit((s.scheme, s.netloc, s.path.rstrip('/'), urlencode(q), ""))  # drop fragment
    except Exception:
        return u

logger = logging.getLogger(__name__)


class RSSTool:
    """Tool for fetching articles from RSS/Atom feeds with sane defaults."""

    def __init__(self):
        """Initialize the RSS tool with configuration settings."""
        self.sources = config.RSS_SOURCES  # List of RSS feed URLs
        self.timeout = config.HTTP_TIMEOUT  # HTTP request timeout

    async def fetch_rss_feed(self, url: str) -> List[Dict[str, Any]]:
        """Fetch and parse a single RSS/Atom feed."""
        try:
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=self.timeout),
                headers={
                    # Many publishers block default clients without a UA
                    "User-Agent": "Mozilla/5.0 (compatible; cozero-digest/1.0; +https://example.com)",
                    "Accept": "application/rss+xml, application/atom+xml, application/xml;q=0.9, */*;q=0.8",
                },
            ) as session:
                async with session.get(url, allow_redirects=True) as response:
                    if response.status != 200:
                        logger.warning(f"Failed to fetch RSS feed {url}: {response.status}")
                        return []
                    content = await response.text()
                    return self.parse_feed(content, url)
        except Exception as e:
            logger.error(f"Error fetching RSS feed {url}: {e}")
            return []

    def parse_feed(self, content: str, source_url: str) -> List[Dict[str, Any]]:
        """Parse RSS/Atom content and return recent, relevant items."""
        try:
            feed = feedparser.parse(content)
            articles: List[Dict[str, Any]] = []

            # Filter for articles published within the last 36 hours
            cutoff_time = datetime.now() - timedelta(hours=36)

            for entry in feed.entries:
                try:
                    # Extract publication date
                    pub_date = self.entry_datetime(entry)
                    if pub_date and pub_date < cutoff_time:
                        continue

                    # Extract basic article information
                    url = entry.get("link", "") or ""
                    title = entry.get("title", "") or ""
                    snippet = entry.get("summary", "") or entry.get("subtitle", "") or ""

                    # Canonicalize URL to remove tracking parameters
                    url = canonicalize_url(url)

                    # Create article dictionary
                    article = {
                        "url": url,
                        "title": title,
                        "snippet": snippet,
                        "source": urlparse(source_url).netloc,
                        "published_date": pub_date,
                        "author": entry.get("author", "") or "",
                        "tags": [t.term for t in entry.get("tags", [])] if entry.get("tags") else [],
                    }

                    # Validate and add article if it meets criteria
                    if self.is_valid_article(article):
                        articles.append(article)

                except Exception as e:
                    logger.warning(f"Error parsing RSS entry from {source_url}: {e}")
                    continue

            logger.info(f"Parsed {len(articles)} articles from {source_url}")
            return articles

        except Exception as e:
            logger.error(f"Error parsing RSS feed {source_url}: {e}")
            return []

    def entry_datetime(self, entry) -> Optional[datetime]:
        """Extract best-effort datetime from a feed entry."""
        # Prefer parsed structs if present
        try:
            if getattr(entry, "published_parsed", None):
                return datetime(*entry.published_parsed[:6])
            if getattr(entry, "updated_parsed", None):
                return datetime(*entry.updated_parsed[:6])
        except Exception:
            pass

        # Fallback to strings
        date_candidates = [
            entry.get("published"),
            entry.get("updated"),
            entry.get("issued"),
            entry.get("created"),
        ]
        for ds in date_candidates:
            dt = self._parse_date(ds) if ds else None
            if dt:
                return dt
        return None

    def parse_date(self, date_str: str) -> Optional[datetime]:
        """Parse common RSS/Atom date string formats into naive datetime."""
        if not date_str:
            return None

        fmts = [
            "%a, %d %b %Y %H:%M:%S %z",  # RFC 822
            "%a, %d %b %Y %H:%M:%S %Z",
            "%Y-%m-%dT%H:%M:%S%z",       # ISO 8601
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%b. %d, %Y",                # Aug. 25, 2025
            "%B %d, %Y",                 # August 25, 2025
            "%m/%d/%Y",                  # 8/25/2025
            "%d/%m/%Y",                  # 25/8/2025
        ]
        for fmt in fmts:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.replace(tzinfo=None) if dt.tzinfo else dt
            except ValueError:
                continue

        # Last resort: dateutil (optional)
        try:
            from dateutil import parser  # type: ignore
            dt = parser.parse(date_str)
            return dt.replace(tzinfo=None) if dt.tzinfo else dt
        except Exception:
            logger.warning(f"Could not parse date: {date_str}")
            return None

    def is_valid_article(self, article: Dict[str, Any]) -> bool:
        """Light relevance filter for carbon-accounting-related items."""
        url = article.get("url", "")
        title = article.get("title", "")
        snippet = article.get("snippet", "")

        if not url or not title:
            return False

        text = f"{title} {snippet}".lower()
        keywords = [
            "carbon", "emissions", "greenhouse gas", "ghg", "climate",
            "sustainability", "esrs", "issb", "csrd", "pcaf", "tcfd",
            "regulation", "standard", "accounting", "disclosure",
        ]
        return any(k in text for k in keywords)

    async def fetch_all_feeds(self) -> List[Dict[str, Any]]:
        """Fetch all configured feeds concurrently."""
        tasks = [self.fetch_rss_feed(url) for url in self.sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        all_articles: List[Dict[str, Any]] = []
        for res in results:
            if isinstance(res, list):
                all_articles.extend(res)
            else:
                logger.error(f"RSS fetch failed: {res}")

        # De-dup by URL
        seen = set()
        unique: List[Dict[str, Any]] = []
        for a in all_articles:
            u = a["url"]
            if u not in seen:
                seen.add(u)
                unique.append(a)

        logger.info(f"Total unique RSS articles: {len(unique)}")
        return unique

    def get_recent_articles(self) -> List[Dict[str, Any]]:
        """Synchronous wrapper for fetching recent articles."""
        try:
            # If already in an event loop, run in a separate loop/thread
            try:
                asyncio.get_running_loop()
                # Run fetch_all_feeds() in a new loop in a worker thread
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as ex:
                    future = ex.submit(lambda: asyncio.run(self.fetch_all_feeds()))
                    return future.result()
            except RuntimeError:
                # No running loop — safe to run directly
                return asyncio.run(self.fetch_all_feeds())
        except Exception as e:
            logger.error(f"Error fetching RSS articles: {e}")
            return []
