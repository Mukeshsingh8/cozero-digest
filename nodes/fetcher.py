import logging
from typing import Dict, Any, List, Optional
from models.article import Article
from tools.extract import ContentExtractor  # kept for parity (not used in sync path)
# from tools.store import StorageTool  # COMMENTED OUT - deduplication disabled

logger = logging.getLogger(__name__)


def fetch_and_extract(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fetch and extract content from candidate URLs (synchronously).

    debugged issues:
    - Do NOT force 'Accept-Encoding: br' -> avoids handing compressed gibberish to the parser.
    - Detect and extract PDFs (via pdfminer.six) instead of running HTML extraction.
    - Use 'published_date' from candidate (the searcher stores this key), not 'date'.
    - Keep strict, explicit logging and content quality checks.

    issues still:
    dedupe is still a problem... very hard and strict... hash, fuzzy match, cluster implemented not the best...
    need to figure out a better way to dedupe...
    """

    # storage_tool = StorageTool()  # COMMENTED OUT - deduplication disabled

    # Extract candidates from state
    candidates = state.get("candidates", [])
    if not candidates:
        logger.info("No candidates to extract")
        state["extracted_articles"] = []
        return state

    logger.info(f"Starting content extraction for {len(candidates)} candidates")

    # Extract URLs for batch processing (maintains ordering for mapping back)
    urls = [c["url"] for c in candidates]

    # Perform batch content extraction
    try:
        extracted_data = extract_multiple_sync(urls, candidates)
    except Exception as e:
        logger.error(f"Content extraction failed: {e}")
        extracted_data = []

    # Process extracted data and create Article objects
    articles: List[Article] = []
    successful = 0
    failed = 0
    target_date = state.get("target_date")

    for candidate in candidates:
        url = candidate["url"]
        extracted = match_extracted_by_url(extracted_data, url)

        # Skip if no content was extracted
        if not (extracted and extracted.get("content")):
            failed += 1
            logger.debug(f"No content extracted for {url}")
            continue

        # --- Date filter (5 day relaxed window) ---------- (1-4 are very uncertain not getting good results) #need beeter dedup strategy
        # vector DB RAG Agent for keeping track of already pulised articles in our digest??? - this could work....
        # The searcher stores 'published_date' (not 'date'); keep both for safety.
        cand_dt = candidate.get("published_date") or candidate.get("date")
        if target_date and cand_dt:
            try:
                from datetime import datetime
                # Accept datetime or string formats
                if isinstance(cand_dt, str):
                    # Try common date formats first
                    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
                        try:
                            cand_dt = datetime.strptime(cand_dt, fmt)
                            break
                        except ValueError:
                            continue
                    # If still string, try dateutil parser (more flexible)
                    if isinstance(cand_dt, str):
                        try:
                            from dateutil import parser
                            cand_dt = parser.parse(cand_dt)
                        except Exception:
                            # If parsing fails, keep lenient and do not drop
                            cand_dt = None
                
                # Apply 5 days date filtering window (1-4 very uncertain... not a lot of articles... and for very old date we do not have news)
                if cand_dt is not None:
                    days_diff = abs((target_date - cand_dt).days)
                    if days_diff > 5:
                        logger.debug(
                            f"Skipping old article from {cand_dt.date()} (days diff: {days_diff}): {url}"
                        )
                        failed += 1
                        continue
            except Exception as e:
                logger.debug(f"Could not validate date for {url}: {e}")
                # lenient fallback: keep the article

        # --- Build Article object ---------------------------------------------------
        try:
            article = Article(
                url=url,
                title=extracted.get("title") or candidate.get("title") or "Untitled",
                content=extracted["content"],
                source_domain=extracted.get("source_domain") or candidate.get("source") or "",
                content_length=extracted.get("content_length") or len(extracted["content"]),
                hash=extracted.get("hash"),
                published_date=cand_dt if is_datetime(cand_dt) else None,
                cluster=None,
                cluster_score=0,
            )

            # Apply basic quality gate
            if not article.is_valid:
                logger.debug(f"Article did not pass quality gate (too short/invalid): {url}")
                failed += 1
                continue

            articles.append(article)
            successful += 1

        except Exception as e:
            logger.error(f"Error creating Article for {url}: {e}")
            failed += 1

    logger.info(f"Content extraction complete: {successful} successful, {failed} failed")

    # Persist new articles
    # Database operations commented out since deduplication is disabled
    # if articles:
    #     for article in articles:
    #         try:
    #             storage_tool.save_article(article.to_dict())
    #         except Exception as e:
    #             logger.error(f"Error storing article {article.url}: {e}")

    state["extracted_articles"] = articles
    state["extraction_stats"] = {
        "total": len(candidates),
        "successful": successful,
        "failed": failed,
    }
    return state


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

def match_extracted_by_url(extracted_list: List[Dict[str, Any]], url: str) -> Optional[Dict[str, Any]]:
    """Find the first extracted item matching the given URL."""
    for item in extracted_list:
        if item and item.get("url") == url:
            return item
    return None


def is_datetime(obj: Any) -> bool:
    try:
        from datetime import datetime
        return isinstance(obj, datetime)
    except Exception:
        return False


def extract_multiple_sync(urls: List[str], candidates: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Synchronous content extraction from multiple URLs.

    Fixes:
    - Do not force 'Accept-Encoding: br' (Brotli) unless brotli is installed.
    - Detect PDFs and extract text via pdfminer.six.
    - Keep a conservative, widely-accepted set of headers.
    - Preserve published_date from candidates if available.
    """
    import requests
    import hashlib
    import trafilatura
    from urllib.parse import urlparse

    results: List[Dict[str, Any]] = []
    
    # Create URL to candidate mapping for metadata
    candidate_map = {}
    if candidates:
        for candidate in candidates:
            candidate_map[candidate.get("url", "")] = candidate

    # Conservative headers (let 'requests' negotiate encoding)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        # Intentionally omit Accept-Encoding to avoid Brotli issues when brotli is missing
    }

    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
            status = resp.status_code
            if status != 200:
                logger.warning(f"HTTP {status} for {url}")
                continue

            content_type = (resp.headers.get("Content-Type") or "").split(";")[0].lower()
            if "application/pdf" in content_type or "pdf" in content_type or url.lower().endswith(".pdf"):
                # --- PDF path ---------------------------------------------------
                text = extract_pdf_text(resp.content)
                if not text or len(text.strip()) < 100:
                    logger.warning(f"PDF had too little text: {url}")
                    continue

                cleaned_text = clean_text_sync(text)
                
                # Get candidate metadata if available
                candidate = candidate_map.get(url, {})
                published_date = candidate.get("published_date")
                
                result = {
                    "url": url,
                    "title": filename_as_title(url),
                    "content": cleaned_text,
                    "content_length": len(cleaned_text),
                    "hash": hashlib.md5(cleaned_text.encode()).hexdigest(),
                    "source_domain": urlparse(url).netloc,
                    "published_date": published_date,  # Preserve from candidate
                }
                results.append(result)
                logger.info(f"Extracted PDF from {url} ({len(cleaned_text)} chars)")
                continue

            # --- HTML path ----------------------------------------------------
            html = resp.text

            extracted_text = trafilatura.extract(
                html, include_links=True, include_images=False
            )
            if not extracted_text or len(extracted_text.strip()) < 100:
                # fallback to our BS4 cleaner
                extracted_text = fallback_extraction_sync(html)
                if not extracted_text or len(extracted_text.strip()) < 50:
                    logger.warning(f"Insufficient content extracted from {url}")
                    continue

            metadata = trafilatura.extract_metadata(html)
            title = (
                metadata.title
                if (metadata and getattr(metadata, "title", None))
                else extract_title_fallback_sync(html)
            )

            cleaned_text = clean_text_sync(extracted_text)
            content_hash = hashlib.md5(cleaned_text.encode()).hexdigest()

            # Get candidate metadata if available
            candidate = candidate_map.get(url, {})
            published_date = candidate.get("published_date")

            results.append(
                {
                    "url": url,
                    "title": title,
                    "content": cleaned_text,
                    "content_length": len(cleaned_text),
                    "hash": content_hash,
                    "source_domain": urlparse(url).netloc,
                    "published_date": published_date,  # Preserve from candidate
                }
            )
            logger.info(f"Successfully extracted content from {url} ({len(cleaned_text)} chars)")

        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            continue

    logger.info(f"Successfully extracted {len(results)} out of {len(urls)} URLs")
    return results


def extract_pdf_text(content: bytes) -> str:
    """
    Extract text from PDF bytes using pdfminer.six.
    Gracefully degrade if pdfminer is not installed.
    """
    try:
        from io import BytesIO
        from pdfminer.high_level import extract_text

        return extract_text(BytesIO(content)) or ""
    except Exception as e:
        logger.warning(f"PDF extract failed (missing pdfminer or parse error): {e}")
        return ""


def filename_as_title(url: str) -> str:
    """Use the last path segment as a fallback 'title' for PDFs."""
    try:
        from urllib.parse import urlparse, unquote
        name = unquote(urlparse(url).path.split("/")[-1]) or "PDF Document"
        return name[:200]
    except Exception:
        return "PDF Document"


def fallback_extraction_sync(html: str) -> str:
    """Basic content extraction using BeautifulSoup as a fallback."""
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")

        # Remove junk
        for tag in soup(["script", "style", "nav", "header", "footer", "noscript"]):
            tag.decompose()

        # Try common main-content containers
        selectors = [
            "main",
            "article",
            ".content",
            ".post-content",
            ".entry-content",
            "#content",
            ".main-content",
            ".article-content",
            ".post-body",
        ]
        for sel in selectors:
            node = soup.select_one(sel)
            if node:
                txt = node.get_text(separator="\n").strip()
                if len(txt) > 200:
                    return txt

        # Fallback to body text
        body = soup.find("body")
        if body:
            txt = body.get_text(separator="\n").strip()
            if len(txt) > 100:
                return txt

        return ""
    except Exception as e:
        logger.error(f"Fallback extraction failed: {e}")
        return ""


def extract_title_fallback_sync(html: str) -> str:
    """Fallback <title> extraction (regex) if metadata is missing."""
    try:
        import re

        m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        if m:
            title = m.group(1).strip()
            title = re.sub(r"<[^>]+>", "", title)
            return title[:200]
    except Exception:
        pass
    return "Untitled"


def clean_text_sync(text: str) -> str:
    """
    Light text cleanup:
    - Trim whitespace per line
    - Collapse multiple spaces
    - Remove ultra-short lines/paras
    """
    if not text:
        return ""

    # Normalize lines
    lines = text.split("\n")
    cleaned_lines: List[str] = []
    for line in lines:
        s = " ".join(line.strip().split())
        if s:
            cleaned_lines.append(s)

    cleaned = "\n".join(cleaned_lines)

    # Remove very short paragraphs (likely nav/boilerplate)
    paragraphs = [p.strip() for p in cleaned.split("\n\n")]
    paragraphs = [p for p in paragraphs if len(p) > 50]

    return "\n\n".join(paragraphs)
