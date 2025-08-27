import json
import logging
from typing import Any, Dict, Optional, Type, TypeVar
from openai import OpenAI
from pydantic import BaseModel, ValidationError
from config import config

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)

class LLMTool:
    """Tool for interacting with OpenAI API with structured output"""
    
    def __init__(self):
        """Initialize the LLM tool with OpenAI client and configuration."""
        if not config.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required")
        
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.model = config.OPENAI_MODEL
    
    def chat_json(
        self, 
        system_prompt: str, 
        user_prompt: str, 
        response_model: Type[T],
        temperature: float = 0.1
    ) -> T:
        """Get structured JSON response from OpenAI"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature,
                response_format={"type": "json_object"}  # Enforce JSON response
            )
            
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from OpenAI")
            
            # Parse JSON and validate with Pydantic
            json_data = json.loads(content)
            return response_model(**json_data)
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            raise
        except ValidationError as e:
            logger.error(f"Failed to validate response: {e}")
            raise
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    def chat_completion(
        self, 
        system_prompt: str, 
        user_prompt: str,
        temperature: float = 0.1
    ) -> str:
        """Get text completion from OpenAI"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=temperature
            )
            
            return response.choices[0].message.content or ""
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    def summarize_article(self, title: str, content: str, url: str, published_date: str = None) -> Dict[str, Any]:
        """Summarize an article with structured output"""
        system_prompt = """You are a policy analyst specializing in carbon accounting and climate regulations. 
        Your task is to analyze articles and provide structured summaries that help climate experts quickly understand 
        new developments in carbon accounting standards and regulations.
        
        For date extraction:
        - Look for publication dates in the content (e.g., "Aug. 25, 2025", "August 20, 2025", "2025-08-25")
        - Convert all dates to YYYY-MM-DD format
        - If no date found in content, use "Unknown"
        
        Always respond with valid JSON matching the provided schema."""
        
        # Add published_date to prompt if available
        date_info = f"\nKNOWN PUBLICATION DATE: {published_date}" if published_date else ""
        
        user_prompt = f"""Please analyze this article and provide a structured summary:

URL: {url}
TITLE: {title}{date_info}
CONTENT: {content[:3000]}...

Respond with JSON containing:
- title: The article title
- source: The source domain
- url: The article URL
- date: Publication date (YYYY-MM-DD format, extract from content or use provided date, or "Unknown" if not available)
- type: One of: regulation, standard, enforcement, guidance, industry, consultation
- jurisdiction: One of: EU, US, Global, UK, Other
- what_changed: What changed or was announced (2-3 sentences)
- who_is_affected: Who is affected by this change (1-2 sentences)
- effective_when: When this becomes effective or deadline (specific date or "TBD")
- summary: Brief summary for climate experts (2-3 sentences)
- links: Array of related links (can be empty)"""
        
        try:
            # Use OpenAI's JSON response format for guaranteed valid JSON
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from OpenAI")
            
            return json.loads(content)
            
        except Exception as e:
            logger.error(f"Failed to summarize article: {e}")
            # Try to extract date from content as fallback
            extracted_date = self.extract_date_from_content(content) if content else "Unknown"
            return {
                "title": title,
                "source": url.split('/')[2] if '//' in url else "Unknown",
                "url": url,
                "date": extracted_date,
                "type": "guidance",
                "jurisdiction": "Global",
                "what_changed": "Analysis failed",
                "who_is_affected": "Unknown",
                "effective_when": "TBD",
                "summary": "Unable to analyze this article",
                "links": []
            }
    
    def extract_date_from_content(self, content: str) -> str:
        """Extract publication date from content using regex patterns"""
        import re
        from datetime import datetime
        
        # Common date patterns
        patterns = [
            r'(\w{3}\.\s+\d{1,2},\s+\d{4})',  # Aug. 25, 2025
            r'(\w+\s+\d{1,2},\s+\d{4})',      # August 25, 2025
            r'(\d{4}-\d{2}-\d{2})',           # 2025-08-25
            r'(\d{1,2}/\d{1,2}/\d{4})',       # 8/25/2025
            r'(\d{1,2}-\d{1,2}-\d{4})',       # 8-25-2025
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content)
            if match:
                date_str = match.group(1)
                try:
                    # Try to parse and format consistently
                    if '.' in date_str:
                        # Aug. 25, 2025 format
                        dt = datetime.strptime(date_str, '%b. %d, %Y')
                    elif ',' in date_str and len(date_str.split()) == 3:
                        # August 25, 2025 format
                        dt = datetime.strptime(date_str, '%B %d, %Y')
                    elif '-' in date_str and len(date_str.split('-')) == 3:
                        # 2025-08-25 format
                        dt = datetime.strptime(date_str, '%Y-%m-%d')
                    elif '/' in date_str:
                        # 8/25/2025 format
                        dt = datetime.strptime(date_str, '%m/%d/%Y')
                    else:
                        continue
                    
                    return dt.strftime('%Y-%m-%d')
                except ValueError:
                    continue
        
        return "Unknown"
