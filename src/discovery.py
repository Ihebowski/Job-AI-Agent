"""
Discovery Layer - Multi-source Job URL Discovery
Handles job boards, RSS feeds, company pages, APIs, and SerpAPI (throttled).
"""

import re
from datetime import datetime
from typing import Dict, List, Set, Optional
from urllib.parse import urljoin, urlparse, quote_plus

import requests
import feedparser
from loguru import logger

from serp_manager import SerpQuotaManager
from alternative_jobs_finder import AlternativeJobsFinder


class JobDiscovery:
    """Discovers job posting URLs from multiple sources including job boards."""
    
    def __init__(self, config: Dict, serp_manager: SerpQuotaManager, cv_profile: Optional[Dict] = None):
        self.config = config
        self.serp_manager = serp_manager
        self.cv_profile = cv_profile
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
        })
        self.discovered_urls = set()
        
        # Get job boards from config
        self.job_boards = self.config.get('discovery', {}).get('sources', {}).get('job_boards', {}).get('boards', [])
        
        # Initialize alternative jobs finder if CV profile is available
        self.alt_jobs_finder = None
        if cv_profile:
            try:
                self.alt_jobs_finder = AlternativeJobsFinder(config, cv_profile)
                logger.info("Alternative jobs finder initialized")
            except Exception as e:
                logger.warning(f"Could not initialize alternative jobs finder: {e}")
    
    def discover_from_rss(self, feed_url: str) -> List[str]:
        """Discover jobs from RSS/Atom feeds."""
        urls = []
        try:
            logger.info(f"Fetching RSS feed: {feed_url}")
            feed = feedparser.parse(feed_url)
            
            for entry in feed.entries:
                if hasattr(entry, 'link'):
                    url = entry.link
                    if self._is_job_url(url):
                        urls.append(url)
            
            logger.info(f"Found {len(urls)} job URLs in RSS feed")
            
        except Exception as e:
            logger.error(f"Error fetching RSS feed {feed_url}: {e}")
        
        return urls
    
    def discover_from_job_boards(self, search_queries: List[str], max_results_per_query: int = 20, 
                                 include_alternative_jobs: bool = True, use_staged_search: bool = True) -> List[str]:
        """
        Discover jobs from configured job boards using CV-based adaptive search queries.
        Uses staged approach: primary specialization → closely related → alternatives.
        
        Args:
            search_queries: List of search queries (adaptive queries generated from CV)
            max_results_per_query: Maximum results per query per board
            include_alternative_jobs: Whether to include alternative job titles in searches
            use_staged_search: Whether to search in priority stages (recommended)
            
        Returns:
            List of job URLs
        """
        all_urls = []
        
        if not search_queries:
            logger.warning("No search queries provided for job board discovery")
            return all_urls
        
        # Use staged search for better results
        if use_staged_search and include_alternative_jobs and self.alt_jobs_finder:
            logger.info("🎯 Using STAGED SEARCH strategy (Specialization → Related → Alternatives)")
            all_urls = self._staged_job_board_search(search_queries, max_results_per_query)
        else:
            # Original approach: enhance queries with alternatives
            if include_alternative_jobs and self.alt_jobs_finder:
                search_queries = self._enhance_queries_with_alternatives(search_queries)
            
            logger.info(f"Discovering jobs using {len(search_queries)} adaptive search queries")
            all_urls = self._search_job_boards(search_queries, max_results_per_query)
        
        return all_urls
    
    def _staged_job_board_search(self, primary_queries: List[str], max_results_per_query: int) -> List[str]:
        """
        Execute staged job board search: primary specialization first, then alternatives.
        
        Stage 1 (High Priority): Primary roles + Closely Related + Specialized
        Stage 2 (Medium Priority): Adjacent roles (if Stage 1 insufficient)
        Stage 3 (Low Priority): Support/Operations roles (fallback)
        
        Args:
            primary_queries: Original CV-based queries
            max_results_per_query: Max results per query
            
        Returns:
            List of job URLs
        """
        all_urls = []
        
        # Get prioritized alternatives
        prioritized = self.alt_jobs_finder.get_prioritized_alternatives()
        
        # Extract primary job titles from CV profile
        primary_titles = []
        if self.cv_profile:
            primary_titles = self.cv_profile.get('primary_job_titles', [])
            acceptable_titles = self.cv_profile.get('acceptable_job_titles', [])
            primary_titles.extend(acceptable_titles)
        
        # Extract location/skills for query enhancement
        locations = self._extract_locations_from_queries(primary_queries)
        skills = self._extract_skills_from_queries(primary_queries)
        
        # STAGE 1: PRIMARY SPECIALIZATION (High Priority)
        logger.info("=" * 80)
        logger.info("🎯 STAGE 1: PRIMARY SPECIALIZATION & CLOSELY RELATED ROLES")
        logger.info("=" * 80)
        
        stage1_queries = []
        
        # Add original primary queries (your specialization)
        stage1_queries.extend(primary_queries[:10])  # Top 10 primary queries
        
        # Add high priority alternatives
        high_priority = prioritized.get('high_priority', [])
        logger.info(f"Adding {len(high_priority)} high-priority alternative roles")
        
        for alt_title in high_priority[:8]:  # Top 8 high-priority alternatives
            stage1_queries.append(alt_title)
            if locations:
                stage1_queries.append(f"{alt_title} {locations[0]}")
            if skills:
                stage1_queries.append(f"{alt_title} {skills[0]}")
        
        logger.info(f"Stage 1: Searching {len(stage1_queries)} specialized queries...")
        stage1_urls = self._search_job_boards(stage1_queries, max_results_per_query)
        all_urls.extend(stage1_urls)
        logger.info(f"✓ Stage 1 Complete: Found {len(stage1_urls)} jobs in your specialization")
        
        # STAGE 2: ADJACENT ROLES (Medium Priority)
        # Only if we need more results
        if len(stage1_urls) < 50:  # Threshold for moving to next stage
            logger.info("\n" + "=" * 80)
            logger.info("🔄 STAGE 2: ADJACENT ROLES (Transferable Skills)")
            logger.info("=" * 80)
            
            stage2_queries = []
            medium_priority = prioritized.get('medium_priority', [])
            logger.info(f"Adding {len(medium_priority)} medium-priority alternative roles")
            
            for alt_title in medium_priority[:6]:
                stage2_queries.append(alt_title)
                if locations:
                    stage2_queries.append(f"{alt_title} {locations[0]}")
            
            logger.info(f"Stage 2: Searching {len(stage2_queries)} adjacent role queries...")
            stage2_urls = self._search_job_boards(stage2_queries, max_results_per_query)
            all_urls.extend(stage2_urls)
            logger.info(f"✓ Stage 2 Complete: Found {len(stage2_urls)} adjacent role jobs")
        else:
            logger.info(f"\n✓ Stage 1 found sufficient results ({len(stage1_urls)} jobs), skipping Stage 2")
        
        # STAGE 3: SUPPORT & TRANSITIONAL (Low Priority)
        # Only if we still need more results
        if len(all_urls) < 75:
            logger.info("\n" + "=" * 80)
            logger.info("🛠️  STAGE 3: SUPPORT & TRANSITIONAL ROLES (Backup Options)")
            logger.info("=" * 80)
            
            stage3_queries = []
            low_priority = prioritized.get('low_priority', [])
            logger.info(f"Adding {len(low_priority)} low-priority alternative roles")
            
            for alt_title in low_priority[:5]:
                stage3_queries.append(alt_title)
                if locations:
                    stage3_queries.append(f"{alt_title} {locations[0]}")
            
            logger.info(f"Stage 3: Searching {len(stage3_queries)} support role queries...")
            stage3_urls = self._search_job_boards(stage3_queries, max_results_per_query)
            all_urls.extend(stage3_urls)
            logger.info(f"✓ Stage 3 Complete: Found {len(stage3_urls)} support/transitional jobs")
        else:
            logger.info(f"\n✓ Already found sufficient results ({len(all_urls)} jobs), skipping Stage 3")
        
        logger.info("\n" + "=" * 80)
        logger.info(f"🎉 STAGED SEARCH COMPLETE: {len(all_urls)} total jobs discovered")
        logger.info("=" * 80 + "\n")
        
        return all_urls
    
    def _search_job_boards(self, queries: List[str], max_results_per_query: int) -> List[str]:
        """
        Execute actual job board searches for given queries.
        
        Args:
            queries: Search queries
            max_results_per_query: Max results per query
            
        Returns:
            List of job URLs
        """
        all_urls = []
        
        for board in self.job_boards:
            if not board.get('enabled', True):
                continue
            
            board_name = board.get('name')
            board_url = board.get('url')
            
            logger.debug(f"Searching {board_name}...")
            
            # Prioritize queries - use top queries for each board
            prioritized_queries = self._prioritize_queries_for_board(queries, board_name)
            
            for idx, query in enumerate(prioritized_queries[:5], 1):  # Limit to top 5 per board
                try:
                    # Use SerpAPI to search the job board
                    search_query = f"site:{board_url} {query}"
                    urls = self.discover_from_serpapi(search_query, num_results=max_results_per_query)
                    
                    if urls:
                        all_urls.extend(urls)
                        logger.debug(f"  [{idx}/5] Found {len(urls)} jobs for: '{query[:50]}...'")
                    
                    # Rate limiting
                    import time
                    time.sleep(2)
                    
                except Exception as e:
                    logger.error(f"Error searching {board_name} with query '{query[:40]}...': {e}")
        
        # Deduplicate
        unique_urls = list(set(all_urls))
        
        return unique_urls
    
    def _prioritize_queries_for_board(self, queries: List[str], board_name: str) -> List[str]:
        """
        Prioritize search queries based on job board characteristics.
        
        Args:
            queries: List of all search queries
            board_name: Name of the job board
            
        Returns:
            Prioritized list of queries
        """
        # Board-specific keyword preferences
        board_preferences = {
            'LinkedIn': ['senior', 'manager', 'director', 'lead'],
            'Indeed': ['entry', 'junior', 'mid-level', 'experienced'],
            'WeAreDevelopers': ['developer', 'engineer', 'programmer', 'tech'],
            'StepStone': ['fachkraft', 'spezialist', 'ingenieur'],
            'GermanTechJobs': ['startup', 'tech', 'software', 'engineering']
        }
        
        prioritized = []
        non_prioritized = []
        
        # Get preferences for this board
        prefs = board_preferences.get(board_name, [])
        
        for query in queries:
            query_lower = query.lower()
            if any(pref in query_lower for pref in prefs):
                prioritized.append(query)
            else:
                non_prioritized.append(query)
        
        # Return prioritized first, then others
        return prioritized + non_prioritized
    
    def _enhance_queries_with_alternatives(self, search_queries: List[str]) -> List[str]:
        """
        Enhance search queries by adding alternative job titles.
        
        Args:
            search_queries: Original search queries
            
        Returns:
            Enhanced queries including alternative job titles
        """
        try:
            logger.info("Generating alternative job suggestions to enhance search...")
            
            # Get alternative jobs from AI
            alternatives_data = self.alt_jobs_finder.find_alternative_jobs()
            alternative_titles = self.alt_jobs_finder.get_all_alternative_titles()
            
            if alternative_titles:
                logger.info(f"Found {len(alternative_titles)} alternative job titles")
                
                # Log the categories for user awareness
                categorized = self.alt_jobs_finder.get_categorized_alternatives()
                for category, titles in categorized.items():
                    logger.info(f"  {category}: {len(titles)} roles")
                
                # Create additional queries from alternative titles
                enhanced_queries = list(search_queries)  # Keep original queries
                
                # Extract location and other context from original queries
                locations = self._extract_locations_from_queries(search_queries)
                skills = self._extract_skills_from_queries(search_queries)
                
                # Generate new queries combining alternative titles with context
                for alt_title in alternative_titles[:10]:  # Limit to top 10 alternatives
                    # Basic alternative title query
                    enhanced_queries.append(alt_title)
                    
                    # Add location-based queries if locations found
                    if locations:
                        for location in locations[:2]:  # Top 2 locations
                            enhanced_queries.append(f"{alt_title} {location}")
                    
                    # Add skill-based queries if skills found
                    if skills:
                        for skill in skills[:2]:  # Top 2 skills
                            enhanced_queries.append(f"{alt_title} {skill}")
                
                logger.info(f"Enhanced queries from {len(search_queries)} to {len(enhanced_queries)}")
                return enhanced_queries
            else:
                logger.warning("No alternative job titles generated")
                return search_queries
                
        except Exception as e:
            logger.error(f"Error enhancing queries with alternatives: {e}")
            return search_queries
    
    def _extract_locations_from_queries(self, queries: List[str]) -> List[str]:
        """Extract location keywords from queries."""
        locations = []
        location_keywords = ['germany', 'berlin', 'munich', 'hamburg', 'remote', 'deutschland']
        
        for query in queries:
            query_lower = query.lower()
            for keyword in location_keywords:
                if keyword in query_lower and keyword not in [loc.lower() for loc in locations]:
                    locations.append(keyword.title())
        
        return locations
    
    def _extract_skills_from_queries(self, queries: List[str]) -> List[str]:
        """Extract skill keywords from queries."""
        if not self.cv_profile:
            return []
        
        skills = []
        primary_skills = [s.lower() for s in self.cv_profile.get('primary_skills', [])]
        
        for query in queries:
            query_lower = query.lower()
            for skill in primary_skills:
                if skill in query_lower and skill not in [s.lower() for s in skills]:
                    skills.append(skill.title())
        
        return skills[:5]  # Limit to top 5
    
    def discover_from_company_page(self, company_domain: str, career_path: str = "/careers") -> List[str]:
        """
        Discover jobs from company career pages.
        Uses heuristics to find job listing links.
        """
        urls = []
        seen_urls = set()  # Deduplicate URLs
        
        try:
            base_url = f"https://{company_domain}"
            career_url = urljoin(base_url, career_path)
            
            logger.info(f"Fetching company career page: {career_url}")
            response = self.session.get(career_url, timeout=30)
            response.raise_for_status()
            
            # Extract links that look like job postings
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(response.text, 'lxml')
            
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(career_url, href)
                
                # Normalize URL (remove fragments for deduplication)
                normalized_url = full_url.split('#')[0].rstrip('/')
                
                if (self._is_job_url(full_url) and 
                    company_domain in full_url and 
                    normalized_url not in seen_urls):
                    urls.append(full_url)
                    seen_urls.add(normalized_url)
            
            logger.info(f"Found {len(urls)} unique job URLs on {company_domain}")
            
        except Exception as e:
            logger.error(f"Error fetching company page {company_domain}: {e}")
        
        return urls
    
    def discover_from_serpapi(self, query: str, num_results: int = 10) -> List[str]:
        """
        Discover jobs using SerpAPI (Google search).
        Respects quota limits.
        """
        # Check if we can make a request
        can_request, reason = self.serp_manager.can_make_request()
        if not can_request:
            logger.warning(f"SerpAPI request blocked: {reason}")
            return []
        
        try:
            # Import SerpAPI (install with: pip install google-search-results)
            from serpapi import GoogleSearch
            
            import os
            api_key = os.getenv('SERPAPI_KEY')
            if not api_key:
                logger.error("SERPAPI_KEY not found in environment")
                return []
            
            params = {
                "q": query,
                "api_key": api_key,
                "num": num_results,
                "gl": "de",  # Germany
                "hl": "en"   # English interface
            }
            
            logger.info(f"Making SerpAPI request: {query}")
            search = GoogleSearch(params)
            results = search.get_dict()
            
            # Record the request
            self.serp_manager.record_request()
            
            urls = []
            if "organic_results" in results:
                for result in results["organic_results"]:
                    url = result.get("link", "")
                    if self._is_job_url(url):
                        urls.append(url)
            
            logger.info(f"SerpAPI found {len(urls)} job URLs")
            return urls
            
        except ImportError:
            logger.error("google-search-results package not installed")
            return []
        except Exception as e:
            logger.error(f"SerpAPI error: {e}")
            return []
    
    def discover_from_api(self, api_name: str, params: Dict = None) -> List[str]:
        """
        Discover jobs from public APIs.
        Supports GitHub Jobs, StackOverflow, etc.
        """
        urls = []
        
        try:
            if api_name == "github":
                # GitHub Jobs API (deprecated, but example)
                api_url = "https://jobs.github.com/positions.json"
                response = self.session.get(api_url, params=params or {}, timeout=30)
                if response.status_code == 200:
                    jobs = response.json()
                    for job in jobs:
                        urls.append(job.get('url', ''))
            
            elif api_name == "stackoverflow":
                # StackOverflow Jobs (may be archived)
                api_url = "https://api.stackexchange.com/2.3/jobs"
                response = self.session.get(api_url, params=params or {}, timeout=30)
                if response.status_code == 200:
                    data = response.json()
                    for job in data.get('items', []):
                        urls.append(job.get('link', ''))
            
            logger.info(f"Found {len(urls)} URLs from {api_name} API")
            
        except Exception as e:
            logger.error(f"Error fetching from {api_name} API: {e}")
        
        return urls
    
    def _is_job_url(self, url: str) -> bool:
        """Check if URL looks like a job posting."""
        if not url or len(url) < 10:
            return False
        
        url_lower = url.lower()
        
        # Exclude non-job pages
        exclude_patterns = [
            # File types
            '.pdf', '.doc', '.docx', '.jpg', '.png', '.gif',
            # Page fragments without unique paths
            '#main', '#footer', '#navigation', '#header', '#content',
            # Generic pages
            '/how-we-hire', '/applications/', '/eeo/', '/legal/',
            'servicelogin', 'signin', 'login', 'auth',
            # Support/help pages
            '/support/', '/help/', '/faq',
            # Newsletter/subscription
            '/newsletter', '/subscribe', '/email/'
        ]
        
        # Check if URL should be excluded
        if any(pattern in url_lower for pattern in exclude_patterns):
            # Allow fragment links only if they have job-specific paths
            if '#' in url_lower:
                path_before_fragment = url_lower.split('#')[0]
                if not any(kw in path_before_fragment for kw in ['job', 'position', 'career', 'vacancy']):
                    return False
            else:
                return False
        
        # Job-related keywords in URL
        job_keywords = [
            'job', 'career', 'position', 'opening', 'vacancy',
            'rolle', 'stelle', 'bewerbung',  # German
            'opportunities', 'hiring', 'apply', 'requisition'
        ]
        
        # URL must contain at least one job keyword
        if not any(keyword in url_lower for keyword in job_keywords):
            return False
        
        # Additional validation: if it contains job keywords but is too short or generic
        # e.g., just /careers or /jobs without specific job ID
        path = urlparse(url).path
        if path.rstrip('/') in ['', '/careers', '/jobs', '/career', '/job']:
            return False
        
        return True
    
    def run_discovery_cycle(self) -> List[Dict]:
        """
        Run a full discovery cycle across all sources.
        Returns list of discovered URLs with metadata.
        """
        discovered = []
        
        # 1. RSS Feeds (Priority 1)
        if self.config['discovery']['sources']['rss_feeds']['enabled']:
            for feed_url in self.config['discovery'].get('rss_feeds', []):
                urls = self.discover_from_rss(feed_url)
                for url in urls:
                    if url not in self.discovered_urls:
                        discovered.append({
                            'url': url,
                            'domain': urlparse(url).netloc,
                            'source': f'rss:{feed_url}',
                            'priority': 1
                        })
                        self.discovered_urls.add(url)
        
        # 2. Company Career Pages (Priority 1)
        if self.config['discovery']['sources']['company_pages']['enabled']:
            for company in self.config['discovery'].get('target_companies', []):
                urls = self.discover_from_company_page(company)
                for url in urls:
                    if url not in self.discovered_urls:
                        discovered.append({
                            'url': url,
                            'domain': urlparse(url).netloc,
                            'source': f'company:{company}',
                            'priority': 1
                        })
                        self.discovered_urls.add(url)
        
        # 3. APIs (Priority 2)
        if self.config['discovery']['sources']['apis']['enabled']:
            # GitHub Jobs
            urls = self.discover_from_api('github', {'location': 'Germany'})
            for url in urls:
                if url not in self.discovered_urls:
                    discovered.append({
                        'url': url,
                        'domain': urlparse(url).netloc,
                        'source': 'api:github',
                        'priority': 2
                    })
                    self.discovered_urls.add(url)
        
        # 4. SerpAPI with CV-based adaptive queries (Priority 3 - Throttled)
        if self.config['discovery']['sources']['serpapi']['enabled']:
            day_remaining, month_remaining = self.serp_manager.get_remaining_budget()
            
            if day_remaining > 0 and month_remaining > 0:
                # Use CV-generated adaptive queries if available
                queries = []
                if self.cv_profile:
                    try:
                        from cv_parser import CVParser
                        cv_parser = CVParser(self.config)
                        queries = cv_parser.generate_adaptive_search_queries(self.cv_profile, max_queries=15)
                        logger.info(f"Using {len(queries)} CV-based adaptive queries for SerpAPI search")
                    except Exception as e:
                        logger.warning(f"Could not generate CV-based queries: {e}")
                
                # Fallback to basic queries if CV not available
                if not queries:
                    queries = [
                        'Python developer jobs Germany English',
                        'Software engineer Munich English speaking',
                        'AI ML jobs Berlin English'
                    ]
                    logger.info("Using default search queries (CV profile not available)")
                
                # Limit queries to remaining daily budget
                queries_to_use = queries[:day_remaining]
                logger.info(f"Executing {len(queries_to_use)} SerpAPI searches (daily budget: {day_remaining})")
                
                for idx, query in enumerate(queries_to_use, 1):
                    urls = self.discover_from_serpapi(query, num_results=10)
                    logger.info(f"[{idx}/{len(queries_to_use)}] Query '{query[:50]}...' found {len(urls)} URLs")
                    
                    for url in urls:
                        if url not in self.discovered_urls:
                            discovered.append({
                                'url': url,
                                'domain': urlparse(url).netloc,
                                'source': f'serp:{query[:50]}',
                                'priority': 3
                            })
                            self.discovered_urls.add(url)
        
        logger.info(f"Discovery cycle complete: {len(discovered)} new URLs")
        return discovered


if __name__ == "__main__":
    # Test discovery
    logger.add("logs/discovery.log", rotation="1 day")
    
    import json
    with open("config/config.json", 'r') as f:
        config = json.load(f)
    
    serp_manager = SerpQuotaManager()
    discovery = JobDiscovery(config, serp_manager)
    
    # Test RSS discovery
    print("\n=== Testing Discovery ===\n")
    urls = discovery.discover_from_rss("https://stackoverflow.com/jobs/feed")
    print(f"Found {len(urls)} URLs from RSS")
    
    # Show SerpAPI status
    status = serp_manager.get_status()
    print(f"\nSerpAPI Status:")
    print(f"  Can make request: {status['can_make_request']}")
    print(f"  Day: {status['day_used']}/{status['day_limit']}")
    print(f"  Month: {status['month_used']}/{status['month_limit']}")
