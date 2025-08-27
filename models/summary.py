from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from enum import Enum

class ArticleType(str, Enum):
    """Types of carbon accounting articles"""
    REGULATION = "regulation"      # New laws, regulatory changes
    STANDARD = "standard"          # New standards, frameworks
    ENFORCEMENT = "enforcement"    # Compliance actions, penalties
    GUIDANCE = "guidance"          # Official guidance documents
    INDUSTRY = "industry"          # Industry news, developments
    CONSULTATION = "consultation"  # Public consultations, feedback

class Jurisdiction(str, Enum):
    """Geographic jurisdictions"""
    EU = "EU"
    US = "US"
    GLOBAL = "Global"
    UK = "UK"
    OTHER = "Other"

class ItemSummary(BaseModel):
    """Structured summary of a carbon accounting article"""
    title: str
    source: str
    url: str
    date: str
    type: ArticleType
    jurisdiction: Jurisdiction
    what_changed: str = Field(description="What changed or was announced")
    who_is_affected: str = Field(description="Who is affected by this change")
    effective_when: str = Field(description="When this becomes effective or deadline")
    links: List[str] = Field(default_factory=list, description="Related links")
    summary: str = Field(description="Brief summary for climate experts")
    
    class Config:
        use_enum_values = True

class DailyDigest(BaseModel):
    """Complete daily digest of carbon accounting news"""
    date: str
    total_articles: int
    summary: str = Field(description="Executive summary of the day")
    key_highlights: List[str] = Field(description="5 key highlights for the day")
    articles: List[ItemSummary]
    
    def to_markdown(self) -> str:
        # STEP 1: Create the header with date and executive summary
        md = f"# Carbon Accounting Daily Digest - {self.date}\n\n"
        md += f"**Executive Summary:** {self.summary}\n\n"
        
        # STEP 2: Add the key highlights section
        md += "## Key Highlights\n"
        for i, highlight in enumerate(self.key_highlights, 1):
            md += f"{i}. {highlight}\n"
        md += "\n"
        
        # STEP 3: Group articles by type for better organization
        by_type = {}
        for article in self.articles:
            if article.type not in by_type:
                by_type[article.type] = []
            by_type[article.type].append(article)
        
        # STEP 4: Create sections for each article type
        for article_type, articles in by_type.items():
            md += f"## {article_type.title()}\n"
            # Limit to 3 most recent articles per type to keep digest concise
            for article in articles[:3]:
                md += f"### {article.title}\n"
                md += f"**Source:** {article.source} | **Date:** {article.date}\n\n"
                
                # Truncate summary to 2-3 sentences for readability
                summary_sentences = article.summary.split('. ')
                if len(summary_sentences) > 2:
                    summary = '. '.join(summary_sentences[:2]) + '.'
                else:
                    summary = article.summary
                md += f"**Summary:** {summary}\n\n"
                md += f"[Read More]({article.url})\n\n"
        
        # STEP 5: Add footer with statistics
        md += f"\n---\n*Total Articles Processed: {self.total_articles}*"
        return md
    
    def to_jsonl(self) -> str:
        """Convert digest to JSONL format for machine processing"""
        lines = []
        for article in self.articles:
            lines.append(article.model_dump_json())
        return "\n".join(lines)
