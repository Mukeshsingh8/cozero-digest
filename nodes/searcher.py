import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta

from tools.rss_sources import RSSTool
from tools.web_search import WebSearchTool
# from tools.store import StorageTool  # COMMENTED OUT - deduplication disabled

logger = logging.getLogger(__name__)


def gather_candidates(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Gather article candidates from RSS feeds and web search.
    This function implements a two-stage search strategy:
    1. RSS feeds first (more reliable, authoritative sources)
    2. Web search if needed (broader coverage, less reliable)
    """
    # Initialize search tools
    rss_tool = RSSTool()
    web_search_tool = WebSearchTool()
    # storage_tool = StorageTool()  # COMMENTED OUT - deduplication disabled

    # Extract search parameters from state
    queries: List[str] = state.get("queries", [])
    target_date: datetime = state.get("target_date", datetime.now() - timedelta(days=1))
    search_window_hours: int = state.get("search_window_hours", 72)
    max_results_per_query: int = state.get("max_results_per_query", 5)
    search_strategy: str = state.get("search_strategy", "rss_first_then_web")

    logger.info(f"Starting search with strategy: {search_strategy}")
    logger.info(f"Target date: {target_date.strftime('%Y-%m-%d')}")
    logger.info(f"Search window: {search_window_hours} hours")

    # Initialize tracking variables
    all_candidates: List[Dict[str, Any]] = []
    seen_urls = set()

    # ---------------------------------------------------------------------
    # Step 1: RSS (prefer deterministic feeds)
    # ---------------------------------------------------------------------
    logger.info("Step 1: Fetching RSS feeds...")
    try:
        # Get recent articles from configured RSS feeds
        rss_articles = rss_tool.get_recent_articles()
        logger.info(f"Found {len(rss_articles)} RSS articles")

        # Filter RSS articles by date and deduplication
        filtered_rss: List[Dict[str, Any]] = []
        for article in rss_articles:
            url = article.get("url", "")
            if not url or url in seen_urls:
                continue

            pub_date = article.get("published_date")
            if pub_date and isinstance(pub_date, datetime):
                # RSS tool already limits to ~36h, but we keep a light guard here
                days_diff = (target_date - pub_date).days
                if days_diff <= 2:  # within 2 days relative to target
                    seen_urls.add(url)
                    filtered_rss.append(
                        {
                            "url": url,
                            "title": article.get("title", ""),
                            "snippet": article.get("snippet", ""),
                            "source": article.get("source", ""),
                            "published_date": pub_date,   # keep datetime
                            "source_type": "rss",
                        }
                    )

        all_candidates.extend(filtered_rss)
        logger.info(f"Added {len(filtered_rss)} relevant RSS articles")

    except Exception as e:
        logger.error(f"RSS fetch failed: {e}")

    # ---------------------------------------------------------------------
    # Step 2: Web search — if we still need more coverage
    # ---------------------------------------------------------------------
    min_articles_needed = 5
    if len(all_candidates) < min_articles_needed:
        logger.info(f"Only {len(all_candidates)} articles found, performing web search...")

        # If nothing found at all, extend the query set with date-specific terms (last 4 days)
        if len(all_candidates) == 0:
            logger.info("No recent articles found, extending search window to 4 days...")
            for i in range(4):
                search_date = target_date - timedelta(days=i)
                date_str = search_date.strftime("%Y-%m-%d")
                queries.extend(
                    [
                        f"carbon accounting news {date_str}",
                        f"ESRS carbon accounting {date_str}",
                        f"ISSB sustainability {date_str}",
                        f"climate disclosure {date_str}",
                    ]
                )

        try:
            # Perform web search with multiple queries
            web_articles = web_search_tool.search_multiple_queries(queries)
            logger.info(f"Found {len(web_articles)} web search articles")

            added = 0
            for a in web_articles:
                url = a.get("url", "")
                if not url or url in seen_urls:
                    continue

                # Apply search window filter if published_date is available
                pub_date = a.get("published_date")
                if pub_date and isinstance(pub_date, datetime):
                    window = timedelta(hours=search_window_hours)
                    if not (target_date - window <= pub_date <= target_date + window):
                        logger.debug(f"Skipping article outside search window: {url}")
                        continue

                seen_urls.add(url)
                # Preserve published_date from the web tool (datetime or None)
                all_candidates.append(
                    {
                        "url": url,
                        "title": a.get("title", ""),
                        "snippet": a.get("snippet", ""),
                        "source": a.get("source", ""),
                        "published_date": a.get("published_date"),
                        "source_type": "web_search",
                    }
                )
                added += 1

            logger.info(f"Added {added} web search articles")

        except Exception as e:
            logger.error(f"Web search failed: {e}")

    # ---------------------------------------------------------------------
    # Step 3: Filter out URLs we’ve already processed & stored
    # ---------------------------------------------------------------------
    # COMMENTED OUT: Database deduplication for simplicity
    # filtered_candidates: List[Dict[str, Any]] = []
    # skipped_count = 0
    # 
    # for cand in all_candidates:
    #     url = cand["url"]
    #     try:
    #         if not storage_tool.article_exists(url):
    #             filtered_candidates.append(cand)
    #         else:
    #             skipped_count += 1
    #             logger.debug(f"Skipping already processed URL: {url}")
    #     except Exception as e:
    #         # If the DB check fails, keep the candidate (fail-open)
    #         logger.warning(f"article_exists check failed for {url}: {e}")
    #         filtered_candidates.append(cand)
    # 
    # logger.info(f"Skipped {skipped_count} already processed URLs")
    
    # SIMPLIFIED: Pass all candidates through without database filtering
    filtered_candidates = all_candidates
    logger.info(f"Passing all {len(all_candidates)} candidates through (database filtering disabled)")

    logger.info(f"Final candidates after deduplication: {len(filtered_candidates)}")
    logger.info(f"RSS articles: {len([c for c in filtered_candidates if c['source_type'] == 'rss'])}")
    logger.info(f"Web search articles: {len([c for c in filtered_candidates if c['source_type'] == 'web_search'])}")

    state.update(
        {
            "candidates": filtered_candidates,
            "rss_count": len([c for c in filtered_candidates if c["source_type"] == "rss"]),
            "web_search_count": len([c for c in filtered_candidates if c["source_type"] == "web_search"]),
            "total_candidates": len(filtered_candidates),
        }
    )
    return state
