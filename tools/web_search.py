import logging
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse, urlsplit, urlunsplit, parse_qsl, urlencode
from datetime import datetime
from config import config

# NOTE: install the new package:
#   pip install ddgs
from ddgs import DDGS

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

# Prefer authoritative/public-standard sources; others can still pass but are ranked later upstream.
ALLOWED_DOMAINS = {
    "ifrs.org",                    # International Financial Reporting Standards
    "efrag.org",                   # European Financial Reporting Advisory Group
    "europa.eu",                   # European Union
    "ec.europa.eu",                # European Commission
    "sec.gov",                     # US Securities and Exchange Commission
    "ghgprotocol.org",             # Greenhouse Gas Protocol
    "carbonaccountingfinancials.com",  # PCAF - Partnership for Carbon Accounting Financials
    "cdp.net",                     # Carbon Disclosure Project
    "tcfdhub.org",                 # TCFD Hub
    "esma.europa.eu",              # European Securities and Markets Authority
    "iosco.org",                   # International Organization of Securities Commissions
    "oecd.org",                    # Organisation for Economic Co-operation and Development
    "spglobal.com",                # S&P Global
    "iasplus.com",                 # IAS Plus (Deloitte)
}

# Hard-block obvious noise/social/discussion sites
BLOCKED_DOMAINS = {
    "zhihu.com",                   # Chinese Q&A platform
    "reddit.com",                  # Social news aggregation
    "x.com",                       # Social media platform
    "twitter.com",                 # Social media platform
    "facebook.com",                # Social media platform
    "youtube.com",                 # Video platform
    "tiktok.com",                  # Social media platform
    "medium.com",                  # Blogging platform
}

# Extra URL heuristics for blocking low-quality content
BLOCKED_PATH_FRAGMENTS = {
    "/dictionary/",                # Dictionary entries
    "/glossary",                   # Glossary pages
    "/wiki/",                      # Wiki pages
    "/forum",                      # Forum discussions
    "/community/",                 # Community pages
}


class WebSearchTool:
    """
    News-focused web search using ddgs (DuckDuckGo Search, new package).
    - Uses News vertical with timelimit='d7' (last 7 days) to keep results fresh.
    - Returns per-item: url, title, snippet, source (domain), published_date (datetime|None).
    """

    def __init__(self):
        """Initialize the web search tool with DuckDuckGo Search client."""
        self.ddgs = DDGS()
        self.max_results = config.MAX_SEARCH_RESULTS

    def search_articles(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search news for a single query with freshness and light domain hygiene."""
        out: List[Dict[str, Any]] = []

        try:
            # Use 'backend="duckduckgo"' for reliable search results
            for r in self.ddgs.news(
                query=query,
                max_results=max_results,
                safesearch="on",
                #timelimit="d7",     # last 7 days #play around with this...
                timelimit="d3",     # last 3 day # 1 is not working good
                region="wt-wt",
                backend="duckduckgo",
            ):
                # Extract basic article information
                url = r.get("url") or r.get("href")
                title = r.get("title") or ""
                body = r.get("body") or r.get("excerpt") or ""

                if not url or not title:
                    continue

                # Canonicalize URL to remove tracking parameters
                url = canonicalize_url(url)

                # Apply domain filtering
                dom = urlparse(url).netloc.lower()
                if self.is_blocked_domain(dom):
                    continue
                if self.has_blocked_path(url):
                    continue

                if not self.is_valid_result({"href": url, "title": title, "body": body}):
                    continue

                published_dt = self.parse_news_date(r.get("date"))

                out.append(
                    {
                        "url": url,
                        "title": title,
                        "snippet": body,
                        "source": dom,
                        "published_date": published_dt,  # datetime or None
                    }
                )

            logger.info(f"Found {len(out)} results for query: {query}")
            return out

        except Exception as e:
            logger.error(f"Search failed for query '{query}': {e}")
            return []

    def search_multiple_queries(self, queries: List[str]) -> List[Dict[str, Any]]:
        """Search multiple queries and return unique results by URL."""
        all_results: List[Dict[str, Any]] = []
        for query in queries:
            try:
                # Keep this modest per query to avoid noise; the CLI config caps total anyway
                per_query = min(5, self.max_results)
                results = self.search_articles(query, max_results=per_query)
                all_results.extend(results)
            except Exception as e:
                logger.error(f"Failed to search query '{query}': {e}")
                continue

        # Deduplicate by URL
        seen = set()
        unique: List[Dict[str, Any]] = []
        for item in all_results:
            u = item["url"]
            if u not in seen:
                seen.add(u)
                unique.append(item)

        logger.info(f"Total unique results: {len(unique)}")
        return unique

    # ---------------------------------------------------------------------
    # Heuristics / helpers
    # ---------------------------------------------------------------------

    def is_blocked_domain(self, domain: str) -> bool:
        d = domain.lower()
        if any(b == d or d.endswith("." + b) for b in BLOCKED_DOMAINS):
            return True
        return False

    def has_blocked_path(self, url: str) -> bool:
        u = url.lower()
        return any(frag in u for frag in BLOCKED_PATH_FRAGMENTS)

    def is_valid_result(self, result: Dict[str, Any]) -> bool:
        """
        Basic topical filter for carbon-accounting-relevant news.
        Returns True for neutral/allowed domains that contain carbon/accounting keywords
        and are not clearly non-news (dictionary/glossary/etc.).
        """
        url = result.get("href", "") or ""
        title = result.get("title", "") or ""
        body = result.get("body", "") or ""

        if not url or not title:
            return False

        # Filter for relevance
        text = f"{title} {body}".lower()

        carbon_keywords = [
            "carbon accounting",
            "carbon footprint",
            "ghg",
            "greenhouse gas",
            "esrs",
            "issb",
            "csrd",
            "sustainability reporting",
            "climate disclosure",
            "scope 1",
            "scope 2",
            "scope 3",
            "emissions",
            "climate regulation",
            "carbon standard",
            "carbon reporting",
            "climate accounting",
            "double materiality",
        ]
        if not any(k in text for k in carbon_keywords):
            return False

        # Soft news indicators (optional but helpful)
        news_indicators = [
            "news",
            "announcement",
            "update",
            "published",
            "released",
            "launched",
            "introduced",
            "proposed",
            "draft",
            "consultation",
            "regulation",
            "standard",
            "guidance",
            "requirement",
            "deadline",
            "effective",
            "adoption",
        ]
        # Don't require, but prefer; we keep the check permissive.
        _ = any(ind in text for ind in news_indicators)

        # Avoid obvious non-article pages even if keywords match
        if self.has_blocked_path(url):
            return False

        # Domain hygiene: prefer authorities; we don't block others here because
        # the dedupe/ranking step upstream will handle authority boost.
        # If you want to block non-authoritative outright, uncomment below:
        # dom = urlparse(url).netloc.lower()
        # if not any(dom.endswith(a) or a in dom for a in ALLOWED_DOMAINS):
        #     return False

        return True

    def parse_news_date(self, date_val: Optional[str]) -> Optional[datetime]:
        """
        Try to parse the date string ddgs returns. Returns naive datetime (no tz).
        """
        if not date_val:
            return None

        # Common shapes: '2025-08-26', '2025-08-26T12:34:56Z', RFC-like strings, etc.
        # Try quick parses; fall back to dateutil if present.
        try:
            # ISO-like fast path
            try:
                # Strip 'Z'
                clean = date_val.replace("Z", "")
                # Handle microseconds/timezone trimmed by split
                dt = datetime.fromisoformat(clean.split("+")[0])
                return dt
            except Exception:
                pass

            # Try a few strptime formats
            fmts = [
                "%Y-%m-%d",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S",
                "%a, %d %b %Y %H:%M:%S %z",
                "%a, %d %b %Y %H:%M:%S %Z",
            ]
            for f in fmts:
                try:
                    dt = datetime.strptime(date_val, f)
                    # drop tzinfo for consistency with storage
                    return dt.replace(tzinfo=None) if dt.tzinfo else dt
                except Exception:
                    continue

            # Optional: dateutil for the rest
            try:
                from dateutil import parser  # type: ignore
                dt = parser.parse(date_val)
                return dt.replace(tzinfo=None) if dt.tzinfo else dt
            except Exception:
                return None
        except Exception:
            return None
