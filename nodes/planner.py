#noticed that rss sources do not have a lot of past data in it  # issues arised when playing with the time window... for safety net keep 36 hours window...
import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta
from config import config  # Get predefined queries and settings

logger = logging.getLogger(__name__)

def plan_queries(state: Dict[str, Any]) -> Dict[str, Any]:
    
    # STEP 1: Get the target date from the state
    # This comes from the CLI or defaults to yesterday
    target_date = state.get('target_date', datetime.now() - timedelta(days=1))
    date_str = target_date.strftime("%Y-%m-%d")
    
    # STEP 2: Start with predefined queries from config
    # These are carefully curated queries for carbon accounting topics
    queries = config.SEARCH_QUERIES.copy()
    
    # STEP 3: Add time-based queries for the target date
    # These help find articles specifically from the target date
    time_queries = [
        f"carbon accounting news {date_str}",
        f"carbon accounting regulations {date_str}",
        f"ESRS carbon accounting {date_str}",
        f"ISSB carbon accounting {date_str}"
    ]
    
    # STEP 4: Combine all queries
    all_queries = queries + time_queries
    
    # STEP 5: Update the state with planning results
    # This information will be used by the searcher node
    state.update({
        'date': date_str,                    # Formatted date for display
        'target_date': target_date,          # Original datetime object
        'queries': all_queries,              # All queries to search with
        'search_window_hours': 72,           # 3 days window around target date
        'max_results_per_query': 5,          # Limit results per query
        'search_strategy': 'rss_first_then_web'  # RSS first, then web search if needed
    })
    
    # STEP 6: Log what we planned
    logger.info(f"Planned {len(all_queries)} queries for date: {date_str}")
    logger.info(f"Search strategy: RSS first, then web search if needed")
    
    return state
