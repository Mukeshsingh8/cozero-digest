# ============================================================================
# DEDUPE.PY - DISABLED (DEDUPLICATION COMMENTED OUT)
# ============================================================================
# Works well, have to just figure out how to make it less strict... and more functional... hash.. not a good idea.. fuzzy match notworking...
# fuzzy math and cluster were okay but obvio, not best... look at this later on 
# ============================================================================

# import logging
# from typing import Dict, Any, List
# from rapidfuzz import fuzz
# from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
# from config import config

# def canonicalize_url(u: str) -> str:
#     """Remove UTM parameters and other tracking parameters from URLs"""
#     try:
#         s = urlsplit(u)
#         q = [(k,v) for k,v in parse_qsl(s.query, keep_blank_values=True)
#              if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
#         return urlunsplit((s.scheme, s.netloc, s.path.rstrip('/'), urlencode(q), ""))  # drop fragment
#     except Exception:
#         return u

# logger = logging.getLogger(__name__)

# def dedupe_and_cluster(state: Dict[str, Any]) -> Dict[str, Any]:
#     """Remove duplicates and cluster similar articles"""
    
#     articles = state.get('extracted_articles', [])
    
#     if not articles:
#         logger.info("No articles to dedupe")
#         state.update({
#             'clustered_articles': [],
#             'duplicates_removed': 0
#         })
#         return state
    
#     logger.info(f"Starting deduplication and clustering for {len(articles)} articles")
    
#     # COMMENTED OUT: All deduplication and clustering logic for simplicity
#     # 1. Remove exact duplicates (same URL or hash)
#     # seen_urls = set()
#     # seen_hashes = set()
#     # unique_articles = []
#     # 
#     # for article in articles:
#     #     # Canonicalize URL for deduplication
#     #     canonical_url = canonicalize_url(article.url)
#     #     if canonical_url not in seen_urls and article.hash not in seen_hashes:
#     #         seen_urls.add(canonical_url)
#     #         seen_hashes.add(article.hash)
#     #         unique_articles.append(article)
#     # 
#     # duplicates_removed = len(articles) - len(unique_articles)
#     # logger.info(f"Removed {duplicates_removed} exact duplicates")
#     # 
#     # 2. Fuzzy deduplication based on title similarity
#     # if len(unique_articles) > 1:
#     #     fuzzy_deduped = []
#     #     for i, article in enumerate(unique_articles):
#     #         is_duplicate = False
#     #         
#     #         # Compare with already accepted articles
#     #         for accepted in fuzzy_deduped:
#     #             title_similarity = fuzz.ratio(article.title.lower(), accepted.title.lower())
#     #             
#     #             # If titles are very similar (>85%), check if same domain
#     #             if title_similarity > 85 and article.source_domain == accepted.source_domain:
#     #                 is_duplicate = True
#     #                 break
#     #         
#     #         if not is_duplicate:
#     #             fuzzy_deduped.append(article)
#     #     
#     #     fuzzy_duplicates_removed = len(unique_articles) - len(fuzzy_deduped)
#     #     logger.info(f"Removed {fuzzy_duplicates_removed} fuzzy duplicates")
#     #     unique_articles = fuzzy_deduped
#     # 
#     # 3. Simple clustering by topic keywords
#     # clusters = []
#     # 
#     # # Define topic keywords for clustering
#     # topic_keywords = {
#     #     'ESRS': ['ESRS', 'European Sustainability Reporting Standards', 'EU sustainability'],
#     #     'ISSB': ['ISSB', 'International Sustainability Standards Board', 'IFRS sustainability'],
#     #     'GHG_Protocol': ['GHG Protocol', 'Greenhouse Gas Protocol', 'Scope 1', 'Scope 2', 'Scope 3'],
#     #     'SEC': ['SEC', 'Securities and Exchange Commission', 'US climate disclosure'],
#     #     'CSRD': ['CSRD', 'Corporate Sustainability Reporting Directive', 'EU reporting'],
#     #     'PCAF': ['PCAF', 'Partnership for Carbon Accounting Financials', 'financed emissions'],
#     #     'TCFD': ['TCFD', 'Task Force on Climate-related Financial Disclosures'],
#     #     'General': ['carbon accounting', 'climate disclosure', 'sustainability reporting']
#     # }
#     # 
#     # # Assign articles to clusters
#     # for article in unique_articles:
#     #     article_text = f"{article.title} {article.content[:1000]}".lower()
#     #     best_cluster = 'General'
#     #     best_score = 0
#     #         
#     #     for cluster_name, keywords in topic_keywords.items():
#     #         score = sum(1 for keyword in keywords if keyword.lower() in article_text)
#     #         if score > best_score:
#     #             best_score = score
#     #             best_cluster = cluster_name
#     #         
#     #     # Add cluster info to article
#     #     article.cluster = best_cluster
#     #     article.cluster_score = best_score
#     # 
#     # 4. Sort articles by authority and freshness
#     # def sort_key(article):
#     #     # Authority score based on domain
#     #     authority_score = 0
#     #     if article.source_domain in config.AUTHORITY_DOMAINS:
#     #         authority_score = 10
#     #     
#     #     # Freshness score (newer is better)
#     #     freshness_score = 0
#     #     if hasattr(article, 'published_date') and article.published_date:
#     #         try:
#     #             from datetime import datetime
#     #             days_old = (datetime.now() - article.published_date).days
#     #             freshness_score = max(0, 10 - days_old)
#     #         except:
#     #             pass
#     #     
#     #     # Content length score
#     #     length_score = min(5, article.content_length // 1000)
#     #     
#     #     return authority_score + freshness_score + length_score
#     # 
#     # sorted_articles = sorted(unique_articles, key=sort_key, reverse=True)
#     # 
#     # 5. Limit articles per cluster to avoid overwhelming
#     # final_articles = []
#     # cluster_counts = {}
#     # 
#     # for article in sorted_articles:
#     #     cluster = getattr(article, 'cluster', 'General')
#     #     if cluster_counts.get(cluster, 0) < 3:  # Max 3 articles per cluster
#     #         final_articles.append(article)
#     #         cluster_counts[cluster] = cluster_counts.get(cluster, 0) + 1
#     # 
#     # logger.info(f"Final clustered articles: {len(final_articles)}")
#     # logger.info(f"Cluster distribution: {cluster_counts}")
    
#     # SIMPLIFIED: Pass all articles through without deduplication or clustering
#     final_articles = articles
#     logger.info(f"Passing all {len(articles)} articles through (deduplication and clustering disabled)")
    
#     # Update state
#     state.update({
#         'clustered_articles': final_articles,
#         'duplicates_removed': 0,
#         'cluster_counts': {'All': len(final_articles)}
#     })
    
#     return state
