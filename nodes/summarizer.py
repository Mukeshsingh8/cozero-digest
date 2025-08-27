import logging
import os
from typing import Dict, Any, List
from datetime import datetime
from tools.llm import LLMTool
# from tools.store import StorageTool  # COMMENTED OUT - deduplication disabled
from models.summary import DailyDigest, ItemSummary, ArticleType, Jurisdiction
from config import config

logger = logging.getLogger(__name__)

def summarize_and_format(state: Dict[str, Any]) -> Dict[str, Any]:
    """Summarize articles and create daily digest"""
    
    # Initialize tools
    llm_tool = LLMTool()
    # storage_tool = StorageTool()  # COMMENTED OUT - deduplication disabled
    
    # Extract articles and date from state
    # Since deduplication is disabled, use extracted_articles directly
    articles = state.get('extracted_articles', [])
    date = state.get('date', datetime.now().strftime("%Y-%m-%d"))
    
    if not articles:
        logger.info("No articles to summarize")
        state.update({
            'digest': None,
            'summaries_count': 0
        })
        return state
    
    logger.info(f"Starting summarization for {len(articles)} articles")
    
    # Step 1: Generate summaries for each article
    summaries = []
    summaries_count = 0
    
    for article in articles:
        try:
            # Prepare published date for AI processing
            published_date_str = None
            if article.published_date:
                published_date_str = article.published_date.strftime("%Y-%m-%d")
            
            # Generate structured summary using AI
            summary_data = llm_tool.summarize_article(
                title=article.title,
                content=article.content,
                url=article.url,
                published_date=published_date_str
            )
            
            # Convert AI output to ItemSummary object
            try:
                # Map string type to ArticleType enum with fallback
                article_type_str = summary_data.get('type', 'guidance')
                try:
                    article_type = ArticleType(article_type_str)
                except ValueError:
                    article_type = ArticleType.GUIDANCE  # Default fallback
                
                # Map jurisdiction with fallback
                jurisdiction_str = summary_data.get('jurisdiction', 'Global')
                try:
                    jurisdiction = Jurisdiction(jurisdiction_str)
                except ValueError:
                    jurisdiction = Jurisdiction.GLOBAL  # Default fallback
                
                # Create ItemSummary object
                item_summary = ItemSummary(
                    title=summary_data.get('title', article.title),
                    source=summary_data.get('source', article.source_domain),
                    url=article.url,
                    date=summary_data.get('date', 'Unknown'),
                    type=article_type,
                    jurisdiction=jurisdiction,
                    what_changed=summary_data.get('what_changed', 'No specific changes mentioned'),
                    who_is_affected=summary_data.get('who_is_affected', 'Climate experts and organizations'),
                    effective_when=summary_data.get('effective_when', 'TBD'),
                    links=summary_data.get('links', []),
                    summary=summary_data.get('summary', 'Summary not available')
                )
                
                summaries.append(item_summary)
                summaries_count += 1
                
                # Mark article as processed in database (COMMENTED OUT - no deduplication)
                # try:
                #     storage_tool.mark_processed_by_url(article.url)
                # except Exception as e:
                #     logger.warning(f"Failed to mark processed: {e}")
                
                logger.info(f"Summarized: {item_summary.title[:50]}...")
                
            except Exception as e:
                logger.error(f"Error creating ItemSummary: {e}")
                continue
                
        except Exception as e:
            logger.error(f"Error summarizing article {article.url}: {e}")
            continue
    
    if not summaries:
        logger.warning("No summaries generated")
        state.update({
            'digest': None,
            'summaries_count': 0
        })
        return state
    
    # Step 2: Generate executive summary and key highlights
    try:
        # Create summary of summaries
        summary_texts = [f"{s.title}: {s.summary}" for s in summaries]
        combined_summary = "\n\n".join(summary_texts)
        
        executive_summary_prompt = f"""Based on these carbon accounting news summaries, provide a concise executive summary (2-3 sentences) and 5 key highlights for climate experts:

{combined_summary[:3000]}

Respond with:
1. Executive Summary: [2-3 sentences]
2. Key Highlights:
   - [Highlight 1]
   - [Highlight 2]
   - [Highlight 3]
   - [Highlight 4]
   - [Highlight 5]"""
        
        llm_response = llm_tool.chat_completion(
            system_prompt="You are a climate policy expert providing executive summaries for carbon accounting news.",
            user_prompt=executive_summary_prompt
        )
        
        # Parse response
        lines = llm_response.split('\n')
        executive_summary = ""
        key_highlights = []
        
        for line in lines:
            line = line.strip()
            if line.startswith('Executive Summary:'):
                executive_summary = line.replace('Executive Summary:', '').strip()
            elif line.startswith('-') or line.startswith('•'):
                highlight = line.lstrip('- ').lstrip('• ').strip()
                if highlight:
                    key_highlights.append(highlight)
        
        # Fallback if parsing failed
        if not executive_summary:
            executive_summary = f"Found {len(summaries)} new developments in carbon accounting standards and regulations."
        
        if not key_highlights:
            key_highlights = [
                f"New {summaries[0].type} from {summaries[0].source}",
                f"Updates affecting {summaries[0].jurisdiction} organizations",
                "Continued focus on carbon accounting standards",
                "Regulatory developments in sustainability reporting",
                "Industry guidance for climate disclosure"
            ]
        
        # Limit to 5 highlights
        key_highlights = key_highlights[:5]
        
    except Exception as e:
        logger.error(f"Error generating executive summary: {e}")
        executive_summary = f"Found {len(summaries)} new developments in carbon accounting standards and regulations."
        key_highlights = ["Multiple carbon accounting updates", "Regulatory changes", "Industry guidance", "Standards development", "Climate disclosure requirements"]
    
    # Step 3: Create daily digest
    try:
        digest = DailyDigest(
            date=date,
            total_articles=len(summaries),
            summary=executive_summary,
            key_highlights=key_highlights,
            articles=summaries
        )
        
        # 4. Save outputs
        output_dir = config.OUTPUT_DIR
        os.makedirs(output_dir, exist_ok=True)
        
        # Save markdown
        md_path = os.path.join(output_dir, f"{date}.md")
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(digest.to_markdown())
        
        # Save JSONL
        jsonl_path = os.path.join(output_dir, f"{date}.jsonl")
        with open(jsonl_path, 'w', encoding='utf-8') as f:
            f.write(digest.to_jsonl())
        
        # Save Slack format
        slack_path = os.path.join(output_dir, f"{date}_slack.txt")
        with open(slack_path, 'w', encoding='utf-8') as f:
            f.write(f"*Carbon Accounting Daily Digest - {date}*\n\n")
            f.write(f"*Executive Summary:* {executive_summary}\n\n")
            f.write("*Key Highlights:*\n")
            for i, highlight in enumerate(key_highlights, 1):
                f.write(f"{i}. {highlight}\n")
            f.write(f"\n*Total Articles:* {len(summaries)}\n")
            f.write(f"*Full Report:* Check the generated markdown file\n")
        
        logger.info(f"Saved digest outputs to {output_dir}")
        logger.info(f"Markdown: {md_path}")
        logger.info(f"JSONL: {jsonl_path}")
        logger.info(f"Slack: {slack_path}")
        
    except Exception as e:
        logger.error(f"Error creating digest: {e}")
        digest = None
    
    # Update state
    state.update({
        'digest': digest,
        'summaries_count': summaries_count,
        'output_files': {
            'markdown': md_path if 'md_path' in locals() else None,
            'jsonl': jsonl_path if 'jsonl_path' in locals() else None,
            'slack': slack_path if 'slack_path' in locals() else None
        }
    })
    
    return state
