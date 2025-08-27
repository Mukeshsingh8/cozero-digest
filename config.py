import os
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """
    Centralized configuration for the COZERO-DIGEST app.

    ORGANIZATION:
    - OpenAI settings (for AI summarization)
    - App settings (performance, timeouts, etc.)
    - RSS sources (where we get news from)  <-- expanded & verified
    - Search queries (what we search for)   <-- broadened
    - Authority domains (trusted sources)   <-- extended
    """

    # === OpenAI / model ===
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # === App behavior/perf ===
    TIMEZONE: str = os.getenv("TIMEZONE", "Europe/Berlin")

    MAX_SEARCH_RESULTS: int = int(os.getenv("MAX_SEARCH_RESULTS", "50"))
    MAX_CONCURRENT_REQUESTS: int = int(os.getenv("MAX_CONCURRENT_REQUESTS", "8"))
    HTTP_TIMEOUT: int = int(os.getenv("HTTP_TIMEOUT", "12"))
    HTTP_RETRIES: int = int(os.getenv("HTTP_RETRIES", "2"))  # new: quick retry for flaky feeds

    # Feature flags
    USE_EMBEDDINGS: bool = os.getenv("EMBEDDINGS", "on").lower() == "on"

    # I/O
    OUTPUT_DIR: str = os.getenv("OUTPUT_DIR", "out")
    STATE_DIR: str = os.getenv("STATE_DIR", ".state")

    # HTTP headers
    DEFAULT_USER_AGENT: str = os.getenv(
        "DEFAULT_USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )

    # === High-signal RSS sources (verified endpoints that return XML) ===
    RSS_SOURCES: List[str] = [
        # European Commission — DG FISMA (Sustainable finance / IFRS/ESRS context)
        "https://ec.europa.eu/newsroom/fisma/feed?lang=en&orderby=item_date&topic_id=26362",

        # European Commission — DG CLIMA (climate policy/regulation)
        "https://ec.europa.eu/newsroom/clima/feed?item_type_id=1536&lang=en&orderby=item_date",

        # European Commission — DG ENV (environment policy; includes climate/ESG crossover)
        "https://ec.europa.eu/newsroom/env/feed?lang=en&orderby=item_date&topic_id=20865",

        # U.S. SEC — Press Releases (disclosure/enforcement related to climate rules)
        "https://www.sec.gov/news/pressreleases.rss",

        # Copernicus (EU) — News (policy-relevant updates/datasets)
        "https://www.copernicus.eu/news/rss",

        # Carbon Brief — Climate policy/science journalism (great context and syntheses)
        "https://www.carbonbrief.org/feed/",

        # Carbon Pulse — Carbon markets / policy / MRV (very relevant to accounting)
        "https://carbon-pulse.com/feed/",

        # GreenBiz — Corporate sustainability / reporting developments
        "https://feeds.feedburner.com/GreenBiz",
    ]

    # === Web search fallbacks ===
    # Mix of targeted site queries + broader intents to catch rulemaking, consultations, guidance, litigation, etc.
    SEARCH_QUERIES: List[str] = [
        # EU regulatory/standards
        "CSRD implementation guidance site:europa.eu",
        "ESRS update simplification delegated act 2025 site:efrag.org",
        "ESRS update site:efrag.org",
        "sustainability reporting assurance requirements EU site:europa.eu",
        "EU climate reporting enforcement site:esma.europa.eu",

        # Global standards / frameworks
        "ISSB adoption update 2025 site:ifrs.org",
        "IFRS S2 climate disclosure jurisdiction adoption 2025 site:ifrs.org",
        "GHG Protocol Scope 2 consultation 2025 site:ghgprotocol.org",
        "PCAF financed emissions methodology update 2025 site:carbonaccountingfinancials.com",

        # US regulation / litigation
        "SEC climate disclosure rule update site:sec.gov",
        "SEC climate rule litigation update 2025",
        "Federal Register climate disclosure rule site:federalregister.gov",

        # California rulemaking (SB-253 & SB-261 via CARB)
        "SB 253 climate corporate data accountability regulations site:ww2.arb.ca.gov",
        "SB 261 climate-related financial risk regulations site:ww2.arb.ca.gov",
        "CARB climate disclosure rulemaking notice of proposed rulemaking",

        # General / catch-all
        "sustainability reporting carbon news",
        "scope 3 reporting requirements 2025",
        "double materiality guidance 2025",
        "assurance requirements sustainability reporting EU 2025",
    ]

    # === Authority/trust domains for ranking/weighting ===
    AUTHORITY_DOMAINS: List[str] = [
        # EU primary
        "europa.eu", "ec.europa.eu", "eur-lex.europa.eu",  # law & Commission
        "efrag.org",                                       # ESRS
        "esma.europa.eu", "eba.europa.eu", "eiopa.europa.eu",  # EU supervisors (enforcement/reporting angles)

        # Global standards
        "ifrs.org",                                        # ISSB
        "ghgprotocol.org",                                 # GHG Protocol
        "carbonaccountingfinancials.com",                  # PCAF

        # US primary
        "sec.gov", "federalregister.gov",

        # California (SB-253/SB-261 rulemaking)
        "ww2.arb.ca.gov", "arb.ca.gov",

        # High-signal journalism/NGOs
        "carbonbrief.org", "copernicus.eu", "greenbiz.com",
    ]


# Create a single instance of the config that other files can import
config = Config()
