import logging
import asyncio
import aiohttp
import hashlib
from typing import Optional, Dict, Any
from urllib.parse import urlparse
import trafilatura
from tenacity import retry, stop_after_attempt, wait_exponential
from config import config

logger = logging.getLogger(__name__)

class ContentExtractor:
    """Tool for extracting clean content from web pages"""
    
    def __init__(self):
        """Initialize the content extractor with configuration settings."""
        self.timeout = config.HTTP_TIMEOUT
        self.max_retries = 3
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def extract_content(self, url: str) -> Optional[Dict[str, Any]]:
        """Extract content from a web page with retries"""
        try:
            # Configure headers for compatibility with various websites
            headers = {
                'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Cache-Control': 'max-age=0',
            }
            
            # Perform HTTP request with timeout
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout)) as session:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        html = await response.text()
                        return self.process_html(html, url)
                    else:
                        logger.warning(f"HTTP {response.status} for {url}")
                        return None
                        
        except asyncio.TimeoutError:
            logger.warning(f"Timeout extracting content from {url}")
            return None
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            return None
    
    def process_html(self, html: str, url: str) -> Optional[Dict[str, Any]]:
        """Process HTML content and extract clean text"""
        try:
            # Extract main content using trafilatura (removes ads, navigation, etc.)
            extracted_text = trafilatura.extract(html, include_links=True, include_images=False)
            
            # Validate content quality
            if not extracted_text or len(extracted_text.strip()) < 100:
                logger.warning(f"Trafilatura extraction failed for {url}, trying fallback")
                # Try fallback extraction method
                extracted_text = self.fallback_extraction(html)
                if not extracted_text or len(extracted_text.strip()) < 50:
                    logger.warning(f"Insufficient content extracted from {url}")
                    return None
            
            # Extract metadata using trafilatura
            metadata = trafilatura.extract_metadata(html)
            
            # Extract title with fallback
            title = metadata.title if metadata and metadata.title else self.extract_title_fallback(html)
            
            # Clean and process the extracted text
            cleaned_text = self.clean_text(extracted_text)
            
            # Generate content hash for deduplication
            content_hash = hashlib.md5(cleaned_text.encode()).hexdigest()
            
            # Return structured content data
            return {
                'url': url,
                'title': title,
                'content': cleaned_text,
                'content_length': len(cleaned_text),
                'hash': content_hash,
                'source_domain': urlparse(url).netloc
            }
            
        except Exception as e:
            logger.error(f"Error processing HTML from {url}: {e}")
            return None
    
    def extract_title_fallback(self, html: str) -> str:
        """Fallback title extraction if trafilatura metadata fails"""
        try:
            # Simple regex fallback for title extraction
            import re
            title_match = re.search(r'<title[^>]*>(.*?)</title>', html, re.IGNORECASE | re.DOTALL)
            if title_match:
                title = title_match.group(1).strip()
                # Clean HTML tags
                title = re.sub(r'<[^>]+>', '', title)
                return title[:200]  # Limit length
        except:
            pass
        return "Untitled"
    
    def fallback_extraction(self, html: str) -> str:
        """Fallback content extraction using BeautifulSoup"""
        try:
            from bs4 import BeautifulSoup
            
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "header", "footer"]):
                script.decompose()
            
            # Try to find main content areas
            content_selectors = [
                'main', 'article', '.content', '.post-content', '.entry-content', 
                '#content', '.main-content', '.article-content', '.post-body'
            ]
            
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    text = content_elem.get_text().strip()
                    if len(text) > 200:
                        return text
            
            # If no main content found, get body text
            body = soup.find('body')
            if body:
                text = body.get_text().strip()
                if len(text) > 100:
                    return text
            
            return ""
            
        except Exception as e:
            logger.error(f"Fallback extraction failed: {e}")
            return ""
    
    def clean_text(self, text: str) -> str:
        """Clean extracted text"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                # Remove excessive spaces
                line = ' '.join(line.split())
                cleaned_lines.append(line)
        
        # Join with single newlines
        cleaned_text = '\n'.join(cleaned_lines)
        
        # Remove very short paragraphs (likely navigation/ads)
        paragraphs = cleaned_text.split('\n\n')
        filtered_paragraphs = [p for p in paragraphs if len(p.strip()) > 50]
        
        return '\n\n'.join(filtered_paragraphs)
    
    async def extract_multiple(self, urls: list) -> list:
        """Extract content from multiple URLs concurrently"""
        semaphore = asyncio.Semaphore(config.MAX_CONCURRENT_REQUESTS)
        
        async def extract_with_semaphore(url):
            async with semaphore:
                return await self.extract_content(url)
        
        tasks = [extract_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out None results and exceptions
        valid_results = []
        for result in results:
            if isinstance(result, dict) and result is not None:
                valid_results.append(result)
            elif isinstance(result, Exception):
                logger.error(f"Extraction failed: {result}")
        
        logger.info(f"Successfully extracted {len(valid_results)} out of {len(urls)} URLs")
        return valid_results
