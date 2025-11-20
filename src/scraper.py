"""
Web Scraper with Adaptive Strategy System
Handles HTTP requests + Playwright fallback with per-domain strategy management.
"""

import json
import time
import warnings
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from loguru import logger

# Suppress SSL warnings when using verify=False
from urllib3.exceptions import InsecureRequestWarning
warnings.filterwarnings('ignore', category=InsecureRequestWarning)

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    logger.warning("Playwright not installed. Only requests-based scraping will work.")
    PLAYWRIGHT_AVAILABLE = False


class ScrapingStrategy:
    """Represents a scraping strategy for a specific domain."""
    
    def __init__(self, domain: str, strategy_data: Dict):
        self.domain = domain
        self.strategy_type = strategy_data.get('type', 'generic')
        self.selectors = strategy_data.get('selectors', {})
        self.use_playwright = strategy_data.get('use_playwright', False)
        self.wait_selector = strategy_data.get('wait_selector')
        self.validated = strategy_data.get('validated', False)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for storage."""
        return {
            'type': self.strategy_type,
            'selectors': self.selectors,
            'use_playwright': self.use_playwright,
            'wait_selector': self.wait_selector,
            'validated': self.validated
        }


class StrategyManager:
    """Manages scraping strategies for different domains."""
    
    def __init__(self, strategies_dir: str = "strategies"):
        self.strategies_dir = Path(strategies_dir)
        self.strategies_dir.mkdir(parents=True, exist_ok=True)
        self.cache = {}
    
    def get_strategy(self, domain: str) -> Optional[ScrapingStrategy]:
        """Get strategy for domain."""
        if domain in self.cache:
            return self.cache[domain]
        
        strategy_file = self.strategies_dir / f"{domain}.json"
        if strategy_file.exists():
            try:
                with open(strategy_file, 'r') as f:
                    data = json.load(f)
                    strategy = ScrapingStrategy(domain, data)
                    self.cache[domain] = strategy
                    logger.debug(f"Loaded strategy for {domain}")
                    return strategy
            except Exception as e:
                logger.error(f"Error loading strategy for {domain}: {e}")
        
        return None
    
    def save_strategy(self, domain: str, strategy: ScrapingStrategy):
        """Save strategy for domain."""
        strategy_file = self.strategies_dir / f"{domain}.json"
        try:
            with open(strategy_file, 'w') as f:
                json.dump(strategy.to_dict(), f, indent=2)
            self.cache[domain] = strategy
            logger.info(f"Saved strategy for {domain}")
        except Exception as e:
            logger.error(f"Error saving strategy for {domain}: {e}")
    
    def create_generic_strategy(self, domain: str) -> ScrapingStrategy:
        """Create a generic fallback strategy."""
        return ScrapingStrategy(domain, {
            'type': 'generic',
            'selectors': {
                'title': ['h1', '.job-title', '[class*="title"]'],
                'company': ['.company-name', '[class*="company"]'],
                'location': ['.location', '[class*="location"]'],
                'description': ['.description', '[class*="description"]', 'article'],
            },
            'use_playwright': False,
            'validated': False
        })


class JobScraper:
    """Main scraper with requests + Playwright fallback + AI strategy generation."""
    
    def __init__(self, config: Dict):
        self.config = config
        self.strategy_manager = StrategyManager()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': config.get('user_agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)')
        })
        self.robots_cache = {}
        self.raw_html_dir = Path("data/raw_html")
        self.raw_html_dir.mkdir(parents=True, exist_ok=True)
        
        # AI strategy generator
        self.ai_strategy_generator = None
        if config.get('ai_integration', {}).get('strategy_generation', {}).get('enabled', False):
            try:
                from ai_strategy_generator import AIStrategyGenerator
                self.ai_strategy_generator = AIStrategyGenerator(config)
                logger.info("AI strategy generator enabled")
            except Exception as e:
                logger.warning(f"Could not initialize AI strategy generator: {e}")
    
    def _check_robots_txt(self, url: str) -> bool:
        """Check if URL is allowed by robots.txt."""
        if not self.config.get('respect_robots_txt', True):
            return True
        
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        
        if base_url in self.robots_cache:
            rp = self.robots_cache[base_url]
        else:
            rp = RobotFileParser()
            rp.set_url(f"{base_url}/robots.txt")
            try:
                rp.read()
                self.robots_cache[base_url] = rp
            except Exception as e:
                logger.warning(f"Could not read robots.txt for {base_url}: {e}")
                return True
        
        can_fetch = rp.can_fetch(self.session.headers['User-Agent'], url)
        if not can_fetch:
            logger.warning(f"Robots.txt disallows: {url}")
        return can_fetch
    
    def _fetch_with_requests(self, url: str) -> Tuple[Optional[str], Optional[str]]:
        """Fetch using requests library. Returns (html, error)."""
        try:
            response = self.session.get(
                url,
                timeout=self.config.get('timeout_seconds', 30),
                verify=True,  # Verify SSL certificates by default
                allow_redirects=True
            )
            response.raise_for_status()
            return response.text, None
        except requests.exceptions.SSLError as e:
            # Try without SSL verification as fallback
            logger.warning(f"SSL verification failed for {url}, retrying without verification")
            try:
                response = self.session.get(
                    url,
                    timeout=self.config.get('timeout_seconds', 30),
                    verify=False,
                    allow_redirects=True
                )
                response.raise_for_status()
                return response.text, None
            except requests.RequestException as e2:
                return None, f"SSL error: {str(e2)}"
        except requests.exceptions.Timeout:
            return None, "Request timeout"
        except requests.exceptions.ConnectionError as e:
            return None, f"Connection error: {str(e)}"
        except requests.exceptions.HTTPError as e:
            return None, f"HTTP {e.response.status_code}: {e.response.reason}"
        except requests.RequestException as e:
            return None, str(e)
    
    def _fetch_with_playwright(self, url: str) -> Tuple[Optional[str], Optional[str]]:
        """Fetch using Playwright for JS-heavy sites. Returns (html, error)."""
        if not PLAYWRIGHT_AVAILABLE:
            return None, "Playwright not available"
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.goto(url, timeout=self.config.get('timeout_seconds', 30) * 1000)
                
                # Wait for content to load
                time.sleep(2)
                
                html = page.content()
                browser.close()
                return html, None
                
        except Exception as e:
            logger.error(f"Playwright error for {url}: {e}")
            return None, str(e)
    
    def _save_raw_html(self, url: str, html: str) -> str:
        """Save raw HTML for debugging/audit. Returns file path."""
        parsed = urlparse(url)
        domain = parsed.netloc.replace('.', '_')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{domain}_{timestamp}.html"
        filepath = self.raw_html_dir / filename
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html)
            return str(filepath)
        except Exception as e:
            logger.error(f"Error saving raw HTML: {e}")
            return ""
    
    def _extract_with_selectors(self, soup: BeautifulSoup, selectors: Dict) -> Dict:
        """Extract fields using CSS selectors."""
        extracted = {}
        
        for field, selector_list in selectors.items():
            for selector in selector_list:
                try:
                    element = soup.select_one(selector)
                    if element:
                        extracted[field] = element.get_text(strip=True)
                        break
                except Exception:
                    continue
        
        return extracted
    
    def _extract_generic(self, soup: BeautifulSoup, url: str) -> Dict:
        """Generic extraction using heuristics."""
        extracted = {
            'job_url': url,
            'source_domain': urlparse(url).netloc,
            'scrape_date': datetime.now().isoformat()
        }
        
        # Try common patterns
        # Title - expanded selectors
        title_selectors = [
            'h1', 'h2',  # Most common
            '.job-title', '.job-header', '.position-title',
            '[class*="job-title"]', '[class*="position"]', '[class*="title"]',
            '[data-job-title]', '[itemprop="title"]',
            'header h1', 'header h2',  # Inside header
            'title'  # Last resort
        ]
        
        for selector in title_selectors:
            try:
                elem = soup.select_one(selector)
                if elem:
                    title_text = elem.get_text(strip=True)
                    # Filter out generic/non-job titles
                    if (len(title_text) > 5 and len(title_text) < 300 and
                        not title_text.lower() in ['home', 'careers', 'jobs', 'loading...', 'error']):
                        extracted['title'] = title_text[:200]
                        break
            except Exception:
                continue
        
        # Company - expanded selectors
        company_selectors = [
            '.company-name', '.company', '.employer',
            '[class*="company"]', '[class*="employer"]',
            '[data-company]', '[itemprop="hiringOrganization"]'
        ]
        
        for selector in company_selectors:
            try:
                elem = soup.select_one(selector)
                if elem:
                    extracted['company'] = elem.get_text(strip=True)[:100]
                    break
            except Exception:
                continue
        
        # Location - expanded selectors
        location_selectors = [
            '.location', '.job-location', '.address',
            '[class*="location"]', '[class*="address"]',
            '[data-location]', '[itemprop="jobLocation"]'
        ]
        
        for selector in location_selectors:
            try:
                elem = soup.select_one(selector)
                if elem:
                    extracted['location'] = elem.get_text(strip=True)[:100]
                    break
            except Exception:
                continue
        
        # Description - get main content with better filtering
        description_selectors = [
            '.job-description', '.description', '.job-details',
            '[class*="job-description"]', '[class*="description"]',
            '[class*="job-details"]', '[class*="requirements"]',
            'article', 'main', '.content', '.main-content',
            '[role="main"]', '#job-description', '#description'
        ]
        
        for selector in description_selectors:
            try:
                elem = soup.select_one(selector)
                if elem:
                    # Remove script and style tags
                    for script in elem.find_all(['script', 'style', 'nav', 'header', 'footer']):
                        script.decompose()
                    
                    text = elem.get_text(separator=' ', strip=True)
                    # Ensure meaningful content (not just navigation/boilerplate)
                    if len(text) > 100:
                        extracted['description'] = text[:5000]
                        break
            except Exception:
                continue
        
        # If no description found, use body text as last resort
        if 'description' not in extracted or len(extracted['description']) < 50:
            try:
                body = soup.find('body')
                if body:
                    # Clean up body
                    for tag in body.find_all(['script', 'style', 'nav', 'header', 'footer']):
                        tag.decompose()
                    text = body.get_text(separator=' ', strip=True)
                    if len(text) > 100:
                        extracted['description'] = text[:5000]
            except Exception:
                pass
        
        return extracted
    
    def scrape(self, url: str, use_cache: bool = True) -> Dict:
        """
        Scrape a job posting URL with AI-generated strategy support.
        Returns dict with extracted fields or error.
        """
        result = {
            'success': False,
            'url': url,
            'error': None,
            'data': {}
        }
        
        # Check robots.txt
        if not self._check_robots_txt(url):
            result['error'] = 'Disallowed by robots.txt'
            return result
        
        # Get domain and strategy
        domain = urlparse(url).netloc
        strategy = self.strategy_manager.get_strategy(domain)
        
        # Politeness delay
        time.sleep(self.config.get('politeness_delay_seconds', 2))
        
        # Fetch HTML
        html = None
        error = None
        
        if strategy and strategy.use_playwright and PLAYWRIGHT_AVAILABLE:
            html, error = self._fetch_with_playwright(url)
        else:
            html, error = self._fetch_with_requests(url)
            # Fallback to Playwright if requests failed
            if not html and PLAYWRIGHT_AVAILABLE and self.config.get('use_playwright_for_js', True):
                logger.info(f"Falling back to Playwright for {url}")
                html, error = self._fetch_with_playwright(url)
        
        if not html:
            result['error'] = f"Fetch failed: {error}"
            return result
        
        # Save raw HTML if configured
        if self.config.get('save_raw_html', True):
            raw_path = self._save_raw_html(url, html)
            result['data']['raw_html_path'] = raw_path
        
        # Parse HTML
        soup = BeautifulSoup(html, 'lxml')
        
        # Extract data using existing strategy or AI-generate new one
        extracted = {}
        
        if strategy and strategy.validated:
            # Use validated strategy
            extracted = self._extract_with_selectors(soup, strategy.selectors)
        else:
            # Try generic extraction first
            extracted = self._extract_generic(soup, url)
            
            # If extraction quality is poor and AI is available, generate strategy
            if self.ai_strategy_generator and not strategy:
                extraction_quality = self._assess_extraction_quality(extracted)
                if extraction_quality < 0.5:
                    logger.info(f"Poor extraction quality for {domain}, generating AI strategy...")
                    try:
                        ai_strategy_data = self.ai_strategy_generator.analyze_website_and_generate_strategy(
                            domain, html
                        )
                        if ai_strategy_data:
                            # Validate the AI-generated strategy
                            if self.ai_strategy_generator.validate_strategy(ai_strategy_data, html):
                                # Create and save new strategy
                                ai_strategy = ScrapingStrategy(domain, ai_strategy_data)
                                ai_strategy.validated = True
                                self.strategy_manager.save_strategy(domain, ai_strategy)
                                
                                # Re-extract with new strategy
                                extracted = self._extract_with_selectors(soup, ai_strategy.selectors)
                                logger.info(f"Successfully applied AI-generated strategy for {domain}")
                    except Exception as e:
                        logger.warning(f"AI strategy generation failed: {e}")
        
        # Add base fields
        extracted['job_url'] = url
        extracted['source_domain'] = domain
        extracted['scrape_date'] = datetime.now().isoformat()
        
        # Validate extraction
        if not extracted.get('title') or not extracted.get('description'):
            result['error'] = 'Extraction failed: missing title or description'
            result['data'] = extracted
            return result
        
        result['success'] = True
        result['data'] = extracted
        logger.info(f"Successfully scraped: {extracted.get('title', 'Unknown')} from {domain}")
        
        return result
    
    def _assess_extraction_quality(self, extracted: Dict) -> float:
        """
        Assess the quality of extraction (0.0 to 1.0).
        Used to determine if AI strategy generation is needed.
        """
        score = 0.0
        
        # Check title
        if extracted.get('title'):
            title_len = len(extracted['title'])
            if 10 < title_len < 200:
                score += 0.3
            elif title_len > 0:
                score += 0.1
        
        # Check description
        if extracted.get('description'):
            desc_len = len(extracted['description'])
            if desc_len > 500:
                score += 0.4
            elif desc_len > 100:
                score += 0.2
            elif desc_len > 0:
                score += 0.1
        
        # Check company
        if extracted.get('company'):
            score += 0.15
        
        # Check location
        if extracted.get('location'):
            score += 0.15
        
        return score


if __name__ == "__main__":
    # Test the scraper
    logger.add("logs/scraper.log", rotation="1 day")
    
    config = {
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'timeout_seconds': 30,
        'politeness_delay_seconds': 2,
        'respect_robots_txt': True,
        'use_playwright_for_js': True,
        'save_raw_html': True
    }
    
    scraper = JobScraper(config)
    
    # Test URL (replace with actual job posting)
    test_url = "https://careers.google.com/jobs/results/"
    
    print(f"\n=== Testing scraper on {test_url} ===\n")
    result = scraper.scrape(test_url)
    
    print(f"Success: {result['success']}")
    if result['error']:
        print(f"Error: {result['error']}")
    if result['data']:
        print(f"Title: {result['data'].get('title', 'N/A')}")
        print(f"Company: {result['data'].get('company', 'N/A')}")
        print(f"Description length: {len(result['data'].get('description', ''))}")
