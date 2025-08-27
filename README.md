# 🚀 CoZero Digest - Carbon Accounting Daily Digest Generator

An automated news aggregation and summarization system specifically designed for **carbon accounting and climate regulations**. This tool fetches news from authoritative sources, extracts content, and generates daily digests using AI-powered summarization.

## 📋 What This Application Does

**CoZero Digest** automatically:

1. **🔍 Fetches news** from RSS feeds and web search
2. **📥 Extracts content** from articles (HTML and PDF)
3. **🤖 Summarizes** using AI (OpenAI GPT models),
4. **📄 Generates** daily digests in multiple formats (Markdown, JSON, Slack)

## 🏗️ Architecture Overview

### Core Components

```
cozero-digest/
├── 🎯 cli.py              # Command-line interface (main entry point)
├── 🔧 config.py           # Configuration settings
├── 🌐 graph.py            # LangGraph workflow orchestration
├── 📊 models/             # Data models (Article, Summary)
├── 🔍 nodes/              # Processing pipeline nodes
├── 🛠️ tools/              # External service integrations
├── 📁 out/                # Generated digests
└── 💾 .state/             # Database and state files
```

### Processing Pipeline (LangGraph)

```
1. 🎯 PLANNER    → Generates search queries
2. 🔍 SEARCHER   → Fetches articles from RSS + Web
3. 📥 FETCHER    → Extracts content from URLs
4. 🤖 SUMMARIZER → AI summarization & formatting
```

**Note**: Deduplication step has been disabled for simplicity and improved performance.

## ⚙️ Setup Instructions

### 1. Environment Setup

```bash
# Clone the repository (if not already done)
cd cozero-digest

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate     # On Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration Setup

```bash
# Copy environment template
cp env.example .env

# Edit .env file with your settings
nano .env
```

**Required Environment Variables:**
```bash
# OpenAI Configuration (REQUIRED)
OPENAI_API_KEY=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 (this can be used - not open source but have free credits which is being utilized only for summarization and digest creation) (my current system is not strong enough to host the LLM using Ollama)
OPENAI_MODEL=gpt-4o-mini

# Application Settings
TIMEZONE=Europe/Berlin
MAX_SEARCH_RESULTS=50
MAX_CONCURRENT_REQUESTS=8
HTTP_TIMEOUT=12
HTTP_RETRIES=2

# Features
EMBEDDINGS=on
```

### 3. Initial Setup Validation

```bash
# Run setup command to validate configuration
python cli.py setup
```

This will:
- ✅ Check OpenAI API key
- ⚠️ Note: Database operations are disabled (deduplication commented out)
- ✅ Create output directories
- ✅ Validate configuration

## 🚀 How to Run the Application

### Main Commands

```bash
# Generate digest for specific date
python cli.py generate --date 2025-08-25

# Generate digest for yesterday (default)
python cli.py generate

# Generate with verbose logging
python cli.py generate --date 2025-08-25 --verbose

# Check system status
python cli.py status

# View configuration
python cli.py config-info
```

### Example Usage

```bash
# 1. First time setup
python cli.py setup

# 2. Generate today's digest
python cli.py generate

# 3. Check what was processed
python cli.py status

# 4. Generate for a specific date
python cli.py generate --date 2025-08-23
```

## 🔍 How the Pipeline Works

### 1. Planning Phase (`nodes/planner.py`)
```python
# Generates search queries based on:
- Config.SEARCH_QUERIES (predefined queries)
- Date-specific queries (e.g., "carbon accounting news 2025-08-25")
- Search window: 72 hours around target date
```

**Why 72-hour window?** This ensures we capture articles that might be published slightly before or after the target date, accounting for timezone differences and publication delays. It provides a balanced approach between being too narrow (missing relevant content) and too broad (including outdated information).

### 2. Search Phase (`nodes/searcher.py`)
```python
# Two-step search process:
1. RSS Feeds (preferred):
   - European Commission DG FISMA (ESRS/CSRD)
   - European Commission DG CLIMA (climate policy)
   - European Commission DG ENV (environment policy)
   - U.S. SEC (climate disclosure)
   - Carbon Brief (climate journalism)
   - Carbon Pulse (carbon markets/MRV)
   - GreenBiz (sustainability)
   - Copernicus (EU climate services)

2. Web Search (if needed):
   - DuckDuckGo News API (backend="duckduckgo")
   - Date-filtered results (last 3 days)
   - Domain filtering (authoritative sources)
```

### 3. Content Extraction (`nodes/fetcher.py`)
```python
# For each article URL:
1. Fetch HTML/PDF content
2. Extract clean text using Trafilatura
3. Parse PDFs using pdfminer.six
4. Create Article objects with metadata
5. Apply date filtering (5-day window)
```

**Why 5-day filtering?** This ensures we only process recent, relevant articles while allowing for some flexibility in publication dates. Articles older than 5 days are typically outdated for regulatory news.

### 4. Summarization (`nodes/summarizer.py`)
```python
# For each article:
1. Send to OpenAI GPT for structured summary
2. Extract: title, type, jurisdiction, what_changed, etc.
3. Create ItemSummary objects
4. Generate executive summary
5. Format as Markdown digest
```

## 📊 Data Models

### Article Model (`models/article.py`)
```python
class Article:
    url: str
    title: str
    content: str
    source_domain: str
    published_date: Optional[datetime]
    content_length: int
    hash: Optional[str]
    cluster: Optional[str]
```

### Summary Models (`models/summary.py`)
```python
class ItemSummary:
    title: str
    source: str
    url: str
    date: str
    type: ArticleType (regulation/standard/enforcement/etc.)
    jurisdiction: Jurisdiction (EU/US/Global/etc.)
    what_changed: str
    who_is_affected: str
    effective_when: str
    summary: str

class DailyDigest:
    date: str
    total_articles: int
    summary: str
    key_highlights: List[str]
    articles: List[ItemSummary]
```

## 🛠️ Key Tools

### RSS Tool (`tools/rss_sources.py`)
- Fetches from 8 authoritative RSS feeds
- 36-hour time window
- URL canonicalization
- Content validation
- HTTP retry logic for flaky feeds

### Web Search Tool (`tools/web_search.py`)
- DuckDuckGo News API (backend="duckduckgo")
- Domain filtering (authoritative sources)
- 3-day time limit
- Query-based search
- Enhanced query targeting (20 queries vs 11)

### Content Extractor (`tools/extract.py`)
- HTML parsing with Trafilatura
- PDF extraction with pdfminer.six
- Content cleaning and validation
- Metadata extraction

### LLM Tool (`tools/llm.py`)
- OpenAI API integration
- Structured JSON output
- Article summarization
- Date extraction

### Storage Tool (`tools/store.py`) - DISABLED
- SQLite database (DISABLED - deduplication commented out)
- Article tracking (DISABLED)
- Processing status (DISABLED)
- Statistics (DISABLED)

## 📁 Output Structure

### Generated Files
```
out/
├── 2025-08-25.md              # Main digest (Markdown)
├── 2025-08-25.jsonl           # Machine-readable format
└── 2025-08-25_slack.txt       # Slack-formatted output
```

### Database
```
.state/
└── articles.db                    # SQLite database (DISABLED)
    ├── articles table             # Article metadata (DISABLED)
    └── processing status          # Track processed URLs (DISABLED)
```

## 🔧 Configuration Options

### Search Configuration
```python
# RSS Sources (config.py) - 8 sources total
RSS_SOURCES = [
    # European Commission feeds
    "https://ec.europa.eu/newsroom/fisma/feed?lang=en&orderby=item_date&topic_id=26362",
    "https://ec.europa.eu/newsroom/clima/feed?item_type_id=1536&lang=en&orderby=item_date",
    "https://ec.europa.eu/newsroom/env/feed?lang=en&orderby=item_date&topic_id=20865",
    
    # Regulatory bodies
    "https://www.sec.gov/news/pressreleases.rss",
    "https://www.copernicus.eu/news/rss",
    
    # Specialized journalism
    "https://www.carbonbrief.org/feed/",
    "https://carbon-pulse.com/feed/",
    "https://feeds.feedburner.com/GreenBiz",
]

# Search Queries - 20 queries total
SEARCH_QUERIES = [
    # EU regulatory/standards
    "CSRD implementation guidance site:europa.eu",
    "ESRS update simplification delegated act 2025 site:efrag.org",
    "sustainability reporting assurance requirements EU site:europa.eu",
    
    # Global standards / frameworks
    "ISSB adoption update 2025 site:ifrs.org",
    "IFRS S2 climate disclosure jurisdiction adoption 2025 site:ifrs.org",
    "GHG Protocol Scope 2 consultation 2025 site:ghgprotocol.org",
    
    # US regulation / litigation
    "SEC climate disclosure rule update site:sec.gov",
    "SEC climate rule litigation update 2025",
    
    # California rulemaking
    "SB 253 climate corporate data accountability regulations site:ww2.arb.ca.gov",
    "SB 261 climate-related financial risk regulations site:ww2.arb.ca.gov",
    
    # General / catch-all
    "sustainability reporting carbon news",
    "scope 3 reporting requirements 2025",
    "double materiality guidance 2025",
    # ... more queries
]
```

### Performance Settings
```python
MAX_SEARCH_RESULTS = 50           # Max articles to process
MAX_CONCURRENT_REQUESTS = 8       # HTTP concurrency
HTTP_TIMEOUT = 12                 # Request timeout
HTTP_RETRIES = 2                  # Retry attempts for flaky feeds
SEARCH_WINDOW_HOURS = 72          # Time window for articles
```

## 🔄 Recent Improvements

### Performance & Coverage Optimizations
- ✅ **Enhanced RSS Sources**: Increased from 5 to 8 feeds (60% improvement)
- ✅ **Expanded Search Queries**: Increased from 11 to 20 queries (82% improvement)
- ✅ **Optimized Time Windows**: 5-day content filtering, 3-day web search
- ✅ **Added HTTP Retry Logic**: Better handling of flaky RSS feeds
- ✅ **Enhanced Authority Domains**: Increased from 11 to 15 domains (36% improvement)
- ✅ **Improved Query Targeting**: More specific regulatory and jurisdictional queries

## 🎯 Key Features

### ✅ What Works Well
- **Automated Pipeline**: End-to-end processing
- **Multiple Sources**: 8 RSS feeds + Web search
- **Content Extraction**: HTML + PDF support
- **AI Summarization**: Structured summaries
- **Date Filtering**: Optimized time windows (5-day content, 3-day web)
- **Output Formats**: Markdown + JSON + Slack
- **Clean Code**: No underscore prefixes in method names
- **Reliable Search**: Fixed DuckDuckGo backend warnings
- **Enhanced Coverage**: 20 targeted search queries
- **HTTP Retry Logic**: Better handling of flaky feeds

### ⚠️ Current Limitations
- **Deduplication**: Currently disabled (commented out for simplicity)
- **Database Operations**: Disabled (was used for deduplication)
- **Rate Limiting**: Basic OpenAI rate limiting
- **Error Recovery**: Limited retry logic
- **Scalability**: Single-threaded processing


## 🎯 Understanding Time Windows

### Why 72-Hour Search Window?
The 72-hour search window around the target date serves several purposes:

1. **Timezone Coverage**: Accounts for different timezones where articles might be published
2. **Publication Delays**: Some sources publish articles with slight delays
3. **Weekend Coverage**: Ensures weekend articles are captured for Monday processing
4. **Source Variations**: Different RSS feeds update at different times

### Why 5-Day Content Filtering?
The 5-day filtering in content extraction ensures:

1. **Relevance**: Only recent, relevant articles are processed
2. **Performance**: Avoids processing outdated content
3. **Regulatory Focus**: Carbon accounting regulations change frequently
4. **Quality**: Maintains high-quality, current information
5. **Balance**: Provides good coverage while staying recent

### Why 3-Day Web Search Limit?
The 3-day limit for web search results ensures:

1. **Freshness**: Only very recent news articles are considered
2. **Relevance**: Focuses on current regulatory developments
3. **Performance**: Reduces processing time and API costs
4. **Accuracy**: Maintains up-to-date information
5. **Focus**: Prevents older, potentially outdated content

## 🎯 Coding Challenge Context

This application was developed as part of the **Cozero Coding Challenge** to create an automated daily digest system for climate experts. The challenge requirements were:

### ✅ **Completed Requirements:**
1. **✅ Python Application**: Automated daily summaries of carbon accounting regulation news
2. **✅ Easy Consumption**: Clean, structured output for climate experts
3. **✅ AI Integration**: OpenAI GPT models for intelligent summarization
4. **✅ Production-Ready Code**: Clean, modular, well-documented codebase
5. **✅ Easy Setup**: Simple installation and configuration process

### 📋 **Challenge Deliverables:**
1. **✅ Code Repository**: Complete, runnable Python application
2. **✅ Example Output**: Generated digests in multiple formats
3. **✅ Easy Execution**: Simple CLI interface for anyone to run

## 🔮 Future Enhancements (With More Time)

### **1. Advanced Deduplication & Article Tracking**
```python
# Re-enable and improve deduplication system
- Smart fuzzy matching for similar articles
- Content-based similarity detection
- Cross-source article correlation
- Historical article tracking to avoid repetition
- Search only for current date articles (no historical repetition)
- Keep track of changes and article evolution
```

### **2. Real-Time Processing & Notifications**
```python
# Automated daily execution
- Cron jobs for daily digest generation
- Slack/Email notifications for new articles
- Real-time alerts for breaking news
- Webhook integration for external systems
- Automated delivery to climate experts
```

### **3. Enhanced Search & Filtering**
```python
# Improved content discovery
- Search only for current date articles (no historical repetition)
- Advanced keyword filtering and relevance scoring
- Source credibility weighting
- Topic clustering and categorization
- Regulatory impact assessment
```

### **4. Database & State Management**
```python
# Persistent article tracking
- SQLite/PostgreSQL for article storage
- Processing status tracking
- Article metadata persistence
- Change tracking and version history
- Historical analysis and trends
```

### **5. Advanced AI Features**
```python
# Enhanced AI capabilities
- Multi-model comparison (GPT-4, Claude, etc.)
- Custom fine-tuned models for climate domain
- Sentiment analysis for regulatory impact
- Risk assessment scoring
- Regulatory compliance checking
```

### **6. Production Deployment**
```python
# Enterprise-ready features
- Docker containerization
- Kubernetes deployment
- Monitoring and alerting
- API endpoints for integration
- Rate limiting and error handling
- Scalable architecture
```

### **7. Content Enhancement**
```python
# Rich content features
- Image extraction and processing
- PDF text extraction improvements
- Multi-language support
- Citation and source linking
- Regulatory document parsing
```

### **8. Analytics & Reporting**
```python
# Insights and metrics
- Article processing statistics
- Source effectiveness tracking
- User engagement metrics
- Trend analysis and reporting
- Regulatory change tracking
```

### **9. Integration Capabilities**
```python
# External system integration
- RSS feed management interface
- Webhook support for external triggers
- API for third-party integrations
- Export to various formats (PDF, Word, etc.)
- Slack/Teams integration
```

### **10. Advanced Configuration**
```python
# Flexible configuration
- Web-based configuration interface
- Dynamic source management
- Custom query templates
- User-specific preferences
- Regulatory focus areas
```

### **11. Climate Expert Features**
```python
# Specialized for climate experts
- Regulatory impact summaries
- Compliance deadline tracking
- Stakeholder analysis
- Implementation guidance
- Risk assessment reports
```

### **12. Quality Assurance**
```python
# Enhanced reliability
- Automated testing suite
- Content quality validation
- Source verification
- Fact-checking integration
- Error recovery mechanisms
```

