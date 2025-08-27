# ============================================================================
# STORE.PY - DISABLED (DEDUPLICATION COMMENTED OUT)
# ============================================================================
# This entire file has been commented out because:
# 1. It was primarily used for deduplication (checking if articles exist)
# 2. Database operations are no longer needed since deduplication is disabled
# 3. The simplified pipeline doesn't require article tracking
# 
# To re-enable: Uncomment this entire file and update the imports in other files
# ============================================================================

# import sqlite3
# import logging
# import os
# from typing import List, Dict, Any, Optional
# from datetime import datetime
# import json
# from config import config

# logger = logging.getLogger(__name__)

# class StorageTool:
#     """Tool for storing and retrieving articles from SQLite database"""
    
#     def __init__(self):
#         self.db_path = os.path.join(config.STATE_DIR, "articles.db")
#         self._ensure_directories()
#         self._init_database()
    
#     def _ensure_directories(self):
#         """Ensure state directory exists"""
#         os.makedirs(config.STATE_DIR, exist_ok=True)
#         os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    
#     def _init_database(self):
#         """Initialize SQLite database with required tables"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
                
#                 # Create articles table
#                 cursor.execute("""
#                     CREATE TABLE IF NOT EXISTS articles (
#                         id INTEGER PRIMARY KEY AUTOINCREMENT,
#                         url TEXT UNIQUE NOT NULL,
#                         title TEXT NOT NULL,
#                         content TEXT NOT NULL,
#                         source_domain TEXT NOT NULL,
#                         content_hash TEXT NOT NULL,
#                         published_date TEXT,
#                         scraped_date TEXT NOT NULL,
#                         content_length INTEGER NOT NULL,
#                         processed BOOLEAN DEFAULT FALSE,
#                         created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
#                     )
#                 """)
                
#                 # Create processed_articles table for summaries
#                 cursor.execute("""
#                     CREATE TABLE IF NOT EXISTS processed_articles (
#                         id INTEGER PRIMARY KEY AUTOINCREMENT,
#                         article_id INTEGER NOT NULL,
#                         summary_data TEXT NOT NULL,
#                         processed_date TEXT NOT NULL,
#                         FOREIGN KEY (article_id) REFERENCES articles (id)
#                     )
#                 """)
                
#                 # Create indexes for performance
#                 cursor.execute("CREATE INDEX IF NOT EXISTS idx_url ON articles (url)")
#                 cursor.execute("CREATE INDEX IF NOT EXISTS idx_hash ON articles (content_hash)")
#                 cursor.execute("CREATE INDEX IF NOT EXISTS idx_domain ON articles (source_domain)")
#                 cursor.execute("CREATE INDEX IF NOT EXISTS idx_date ON articles (scraped_date)")
                
#                 conn.commit()
#                 logger.info("Database initialized successfully")
                
#         except Exception as e:
#             logger.error(f"Failed to initialize database: {e}")
#             raise
    
#     def article_exists(self, url: str) -> bool:
#         """Check if article already exists in database"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
#                 cursor.execute("SELECT 1 FROM articles WHERE url = ?", (url,))
#                 return cursor.fetchone() is not None
#         except Exception as e:
#             logger.error(f"Error checking article existence: {e}")
#             return False
    
#     def hash_exists(self, content_hash: str) -> bool:
#         """Check if content hash already exists (for deduplication)"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
#                 cursor.execute("SELECT 1 FROM articles WHERE content_hash = ?", (content_hash,))
#                 return cursor.fetchone() is not None
#         except Exception as e:
#             logger.error(f"Error checking hash existence: {e}")
#             return False
    
#     def save_article(self, article_data: Dict[str, Any]) -> Optional[int]:
#         """Save article to database"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
                
#                 cursor.execute("""
#                     INSERT OR REPLACE INTO articles 
#                     (url, title, content, source_domain, content_hash, published_date, scraped_date, content_length)
#                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)
#                 """, (
#                     article_data['url'],
#                     article_data['title'],
#                     article_data['content'],
#                     article_data['source_domain'],
#                     article_data['hash'],
#                     article_data.get('published_date'),
#                     datetime.now().isoformat(),
#                     article_data['content_length']
#                 ))
                
#                 article_id = cursor.lastrowid
#                 conn.commit()
#                 logger.info(f"Saved article: {article_data['title']}")
#                 return article_id
                
#         except Exception as e:
#             logger.error(f"Error saving article: {e}")
#             return None
    
#     def get_unprocessed_articles(self, limit: int = 100) -> List[Dict[str, Any]]:
#         """Get articles that haven't been processed yet"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
#                 cursor.execute("""
#                     SELECT id, url, title, content, source_domain, content_hash, published_date, content_length
#                     FROM articles 
#                     WHERE processed = FALSE 
#                     ORDER BY scraped_date DESC 
#                     LIMIT ?
#                 """, (limit,))
                
#                 articles = []
#                 for row in cursor.fetchall():
#                     articles.append({
#                         'id': row[0],
#                         'url': row[1],
#                         'title': row[2],
#                         'content': row[3],
#                         'source_domain': row[4],
#                         'content_hash': row[5],
#                         'published_date': row[6],
#                         'content_length': row[7]
#                     })
                
#                 return articles
                
#         except Exception as e:
#             logger.error(f"Error getting unprocessed articles: {e}")
#             return []
    
#     def mark_processed(self, article_id: int):
#         """Mark article as processed"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
#                 cursor.execute("UPDATE articles SET processed = TRUE WHERE id = ?", (article_id,))
#                 conn.commit()
#         except Exception as e:
#             logger.error(f"Error marking article as processed: {e}")
    
#     def save_summary(self, article_id: int, summary_data: Dict[str, Any]):
#         """Save article summary"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
#                 cursor.execute("""
#                     INSERT INTO processed_articles (article_id, summary_data, processed_date)
#                     VALUES (?, ?, ?)
#                 """, (article_id, json.dumps(summary_data), datetime.now().isoformat()))
#                 conn.commit()
#         except Exception as e:
#             logger.error(f"Error saving summary: {e}")
    
#     def get_recent_articles(self, hours: int = 36) -> List[Dict[str, Any]]:
#         """Get articles from the last N hours"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
#                 cursor.execute("""
#                     SELECT id, url, title, content, source_domain, content_hash, published_date, content_length
#                     FROM articles 
#                     WHERE scraped_date >= datetime('now', '-{} hours')
#                     ORDER BY scraped_date DESC
#                 """.format(hours))
                
#                 articles = []
#                 for row in cursor.fetchall():
#                     articles.append({
#                         'id': row[0],
#                         'url': row[1],
#                         'title': row[2],
#                         'content': row[3],
#                         'source_domain': row[4],
#                         'content_hash': row[5],
#                         'published_date': row[6],
#                         'content_length': row[7]
#                     })
                
#                 return articles
                
#         except Exception as e:
#             logger.error(f"Error getting recent articles: {e}")
#             return []
    
#     def mark_processed_by_url(self, url: str):
#         """Mark article as processed by URL"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
#                 cursor.execute("UPDATE articles SET processed = TRUE WHERE url = ?", (url,))
#                 conn.commit()
#                 logger.debug(f"Marked processed: {url}")
#         except Exception as e:
#             logger.error(f"Error marking processed by url: {e}")
    
#     def get_article_count(self) -> Dict[str, int]:
#         """Get article statistics"""
#         try:
#             with sqlite3.connect(self.db_path) as conn:
#                 cursor = conn.cursor()
                
#                 cursor.execute("SELECT COUNT(*) FROM articles")
#                 total = cursor.fetchone()[0]
                
#                 cursor.execute("SELECT COUNT(*) FROM articles WHERE processed = TRUE")
#                 processed = cursor.fetchone()[0]
                
#                 cursor.execute("SELECT COUNT(*) FROM articles WHERE scraped_date >= datetime('now', '-24 hours')")
#                 last_24h = cursor.fetchone()[0]
                
#                 return {
#                     'total': total,
#                     'processed': processed,
#                     'last_24h': last_24h,
#                     'unprocessed': total - processed
#                 }
                
#         except Exception as e:
#             logger.error(f"Error getting article count: {e}")
#             return {'total': 0, 'processed': 0, 'last_24h': 0, 'unprocessed': 0}
