from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from urllib.parse import urlparse

class Article(BaseModel):
    """Represents a scraped article with metadata"""
    url: str
    title: str
    content: str
    source_domain: str = Field(description="Extracted domain from URL")
    published_date: Optional[datetime] = None
    # When the article was originally published
    # Used for: Date filtering, freshness scoring, display in digest
    scraped_date: datetime = Field(default_factory=datetime.now)
    # When we scraped/extracted this article
    # Used for: Processing tracking, database storage, debugging
    content_length: int = Field(description="Character count of content")
    # How long the article is (in characters)
    # Used for: Quality filtering, length scoring, processing decisions
    hash: Optional[str] = Field(default=None, description="Content hash for deduplication")
    # MD5 hash of content for exact duplicate detection
    # Used for: Content deduplication (currently disabled)
    cluster: Optional[str] = Field(default=None, description="Topic cluster for grouping similar articles")
    # Which topic cluster this article belongs to (e.g., "ESRS", "ISSB")
    # Used for: Topic grouping in digest (currently disabled)
    cluster_score: Optional[int] = Field(default=0, description="Score indicating relevance to cluster topic")
    # How relevant this article is to its assigned cluster
    # Used for: Cluster ranking (currently disabled)
    
    def __init__(self, **data):

        super().__init__(**data)
        # Extract domain from URL
        if not hasattr(self, 'source_domain') or not self.source_domain:
            self.source_domain = urlparse(self.url).netloc
            # This helps identify the source website (e.g., "europa.eu")
        
        # Calculate content length
        if not hasattr(self, 'content_length') or not self.content_length:
            self.content_length = len(self.content) if self.content else 0
            # This helps determine article quality and length
    
    @property
    def is_valid(self) -> bool:
        """Check if article has sufficient content for processing"""
        return (
            len(self.content.strip()) >= 500 and  # Enough content to summarize
            len(self.title.strip()) >= 10 and     # Meaningful title
            self.url.startswith(('http://', 'https://'))  # Valid URL
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for storage"""
        return {
            'url': self.url,
            'title': self.title,
            'content': self.content,
            'source_domain': self.source_domain,
            'published_date': self.published_date.isoformat() if self.published_date else None,
            'scraped_date': self.scraped_date.isoformat(),
            'content_length': self.content_length,
            'hash': self.hash
            # cluster and cluster_score are not stored in database (disabled) -- later on would be helpful...
        }
