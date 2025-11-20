"""
Main Orchestrator - Job AI Agent
Coordinates discovery, scraping, classification, and storage.
"""

import os
import sys
import json
import time
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Dict

from loguru import logger
from dotenv import load_dotenv

# Import our modules
from serp_manager import SerpQuotaManager
from storage import JobDatabase, GoogleSheetsSync
from classifier import LanguageClassifier
from scraper import JobScraper
from discovery import JobDiscovery


class JobAIAgent:
    """Main orchestrator for the autonomous job hunting system."""
    
    def __init__(self, config_path: str = "config/config.json"):
        # Load environment variables
        load_dotenv()
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        # Setup logging
        self._setup_logging()
        
        # Initialize components
        logger.info("Initializing Job AI Agent...")
        
        # CV Parser and Profile
        self.cv_profile = None
        self.search_queries = []
        if self.config.get('cv_profile', {}).get('enabled', False):
            try:
                from cv_parser import CVParser
                self.cv_parser = CVParser(self.config)
                self.cv_profile = self.cv_parser.get_or_parse_cv()
                
                if self.cv_profile:
                    logger.info(f"CV profile loaded: {self.cv_profile.get('personal', {}).get('name', 'Unknown')}")
                    
                    # Generate search queries from CV
                    self.search_queries = self.cv_parser.generate_search_queries(self.cv_profile)
                    logger.info(f"Generated {len(self.search_queries)} search queries from CV")
                else:
                    logger.warning("CV profile could not be loaded")
            except Exception as e:
                logger.warning(f"CV parsing not available: {e}")
        
        # Job Matcher
        self.job_matcher = None
        if self.cv_profile and self.config.get('ai_integration', {}).get('job_matching', {}).get('enabled', False):
            try:
                from job_matcher import JobMatcher
                self.job_matcher = JobMatcher(self.config, self.cv_profile)
                logger.info("Job matching enabled")
            except Exception as e:
                logger.warning(f"Job matching not available: {e}")
        
        self.serp_manager = SerpQuotaManager(
            max_month=int(os.getenv('MAX_SERP_MONTH', 250)),
            max_day=int(os.getenv('MAX_SERP_DAY', 8)),
            cooldown_hours=int(os.getenv('SERP_DELAY_HOURS', 3))
        )
        
        self.db = JobDatabase(self.config['storage']['sqlite_path'])
        
        # Google Sheets (optional)
        self.sheets = None
        if os.getenv('GOOGLE_SHEET_ID'):
            try:
                self.sheets = GoogleSheetsSync(
                    credentials_file=os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE', 'config/service_account.json'),
                    sheet_id=os.getenv('GOOGLE_SHEET_ID'),
                    sheet_name=self.config['storage']['google_sheet_name']
                )
            except Exception as e:
                logger.warning(f"Google Sheets not initialized: {e}")
        
        self.classifier = LanguageClassifier(self.config['classifier'])
        self.scraper = JobScraper(self.config)
        self.discovery = JobDiscovery(self.config, self.serp_manager, self.cv_profile)
        
        # Worker pool
        self.max_workers = int(os.getenv('MAX_WORKERS', 3))
        self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
        
        # Stats
        self.stats = {
            'discovered': 0,
            'scraped': 0,
            'classified': 0,
            'stored': 0,
            'matched': 0,
            'english_only': 0,
            'german_required': 0,
            'both': 0,
            'unknown': 0,
            'errors': 0
        }
        
        logger.info("Job AI Agent initialized successfully")
    
    def _setup_logging(self):
        """Configure logging."""
        log_level = os.getenv('LOG_LEVEL', 'INFO')
        
        # Remove default handler
        logger.remove()
        
        # Console output
        logger.add(
            sys.stderr,
            level=log_level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> | <level>{message}</level>"
        )
        
        # File output with rotation
        logger.add(
            "logs/agent_{time:YYYY-MM-DD}.log",
            rotation="1 day",
            retention=f"{os.getenv('LOG_RETENTION_DAYS', 30)} days",
            level=log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} | {message}"
        )
    
    def process_url(self, url_data: Dict) -> bool:
        """Process a single URL: scrape, classify, match against CV, store."""
        url = url_data['url']
        
        try:
            # Scrape
            logger.info(f"Processing: {url}")
            scrape_result = self.scraper.scrape(url)
            
            if not scrape_result['success']:
                logger.warning(f"Scraping failed for {url}: {scrape_result.get('error')}")
                self.db.update_queue_status(url, 'failed', scrape_result.get('error'))
                self.stats['errors'] += 1
                return False
            
            job_data = scrape_result['data']
            self.stats['scraped'] += 1
            
            # Classify language requirement
            description = job_data.get('description', '')
            classification = self.classifier.classify(description)
            
            job_data['language_requirement'] = classification['label']
            job_data['language_evidence'] = classification['evidence']
            self.stats['classified'] += 1
            
            # Update stats
            label = classification['label'].lower()
            if 'english' in label:
                self.stats['english_only'] += 1
            elif 'german' in label:
                self.stats['german_required'] += 1
            elif 'both' in label:
                self.stats['both'] += 1
            else:
                self.stats['unknown'] += 1
            
            # Match against CV profile if available
            if self.job_matcher:
                should_apply, match_score, match_reason = self.job_matcher.should_apply_to_job(job_data)
                job_data['match_score'] = match_score
                job_data['match_reason'] = match_reason
                job_data['recommended'] = should_apply
                
                if should_apply:
                    self.stats['matched'] += 1
                    logger.success(f"★ MATCH: {job_data.get('title')} (score: {match_score:.2f}) - {match_reason}")
            
            # Store in database
            job_id = self.db.insert_job(job_data)
            
            if job_id:
                self.stats['stored'] += 1
                
                # Sync to Google Sheets (prioritize matched jobs)
                if self.sheets:
                    self.sheets.append_job(job_data)
                
                # Mark as completed in queue
                self.db.update_queue_status(url, 'completed')
                
                match_indicator = "★" if job_data.get('recommended', False) else " "
                logger.success(f"{match_indicator} Processed: {job_data.get('title')} [{classification['label']}]")
                return True
            else:
                logger.debug(f"Duplicate or already processed: {url}")
                self.db.update_queue_status(url, 'duplicate')
                return False
                
        except Exception as e:
            logger.error(f"Error processing {url}: {e}")
            self.db.update_queue_status(url, 'error', str(e))
            self.stats['errors'] += 1
            return False
    
    def run_discovery(self):
        """Run discovery cycle focusing on job boards and CV-based searches."""
        logger.info("=== Starting Discovery Cycle ===")
        
        all_discovered = []
        
        # Priority 1: Job boards with CV-based queries
        if self.search_queries and self.config.get('discovery', {}).get('sources', {}).get('job_boards', {}).get('enabled', False):
            logger.info(f"Searching job boards with {len(self.search_queries)} CV-based queries...")
            try:
                job_board_urls = self.discovery.discover_from_job_boards(self.search_queries, max_results_per_query=20)
                for url in job_board_urls:
                    from urllib.parse import urlparse
                    domain = urlparse(url).netloc
                    all_discovered.append({
                        'url': url,
                        'domain': domain,
                        'priority': 1,
                        'source': 'job_boards_cv'
                    })
                logger.info(f"Found {len(job_board_urls)} jobs from job boards")
            except Exception as e:
                logger.error(f"Error discovering from job boards: {e}")
        
        # Priority 2: RSS feeds
        if self.config.get('discovery', {}).get('sources', {}).get('rss_feeds', {}).get('enabled', False):
            for feed_url in self.config.get('discovery', {}).get('rss_feeds', []):
                try:
                    urls = self.discovery.discover_from_rss(feed_url)
                    for url in urls:
                        from urllib.parse import urlparse
                        domain = urlparse(url).netloc
                        all_discovered.append({
                            'url': url,
                            'domain': domain,
                            'priority': 2,
                            'source': f'rss:{feed_url}'
                        })
                except Exception as e:
                    logger.error(f"Error with RSS feed {feed_url}: {e}")
        
        # Priority 3: Company pages (if enabled)
        if self.config.get('discovery', {}).get('sources', {}).get('company_pages', {}).get('enabled', False):
            for company_domain in self.config.get('discovery', {}).get('target_companies', []):
                try:
                    urls = self.discovery.discover_from_company_page(company_domain)
                    for url in urls:
                        all_discovered.append({
                            'url': url,
                            'domain': company_domain,
                            'priority': 3,
                            'source': f'company:{company_domain}'
                        })
                except Exception as e:
                    logger.error(f"Error with company {company_domain}: {e}")
        
        # Add to database queue
        for url_data in all_discovered:
            added = self.db.add_to_queue(
                url=url_data['url'],
                domain=url_data['domain'],
                priority=url_data['priority'],
                source=url_data['source']
            )
            if added:
                self.stats['discovered'] += 1
        
        logger.info(f"Discovery complete: {self.stats['discovered']} new URLs queued")
    
    def run_processing(self, batch_size: int = 10):
        """Process URLs from queue."""
        logger.info("=== Starting Processing Cycle ===")
        
        # Get next batch from queue
        urls = self.db.get_next_urls(limit=batch_size)
        
        if not urls:
            logger.info("No URLs in queue to process")
            return
        
        logger.info(f"Processing {len(urls)} URLs from queue")
        
        # Process in parallel
        futures = []
        for url_data in urls:
            future = self.executor.submit(self.process_url, url_data)
            futures.append(future)
        
        # Wait for completion
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as e:
                logger.error(f"Worker error: {e}")
    
    def print_stats(self):
        """Print current statistics."""
        serp_status = self.serp_manager.get_status()
        
        print("\n" + "="*60)
        print("JOB AI AGENT STATISTICS")
        print("="*60)
        print(f"Discovered:      {self.stats['discovered']:>6}")
        print(f"Scraped:         {self.stats['scraped']:>6}")
        print(f"Classified:      {self.stats['classified']:>6}")
        print(f"Stored:          {self.stats['stored']:>6}")
        print(f"Errors:          {self.stats['errors']:>6}")
        print("-"*60)
        print(f"English Only:    {self.stats['english_only']:>6}")
        print(f"German Required: {self.stats['german_required']:>6}")
        print(f"Both:            {self.stats['both']:>6}")
        print(f"Unknown:         {self.stats['unknown']:>6}")
        print("-"*60)
        print(f"SerpAPI Today:   {serp_status['day_used']:>3}/{serp_status['day_limit']}")
        print(f"SerpAPI Month:   {serp_status['month_used']:>3}/{serp_status['month_limit']}")
        print("="*60 + "\n")
    
    def run_continuous(self, discovery_interval: int = 3600, processing_interval: int = 300):
        """
        Run continuously with periodic discovery and processing.
        
        Args:
            discovery_interval: Seconds between discovery cycles (default: 1 hour)
            processing_interval: Seconds between processing cycles (default: 5 minutes)
        """
        logger.info("Starting continuous operation...")
        logger.info(f"Discovery interval: {discovery_interval}s ({discovery_interval/3600:.1f}h)")
        logger.info(f"Processing interval: {processing_interval}s ({processing_interval/60:.1f}m)")
        
        last_discovery = 0
        last_processing = 0
        
        try:
            while True:
                current_time = time.time()
                
                # Run discovery
                if current_time - last_discovery >= discovery_interval:
                    try:
                        self.run_discovery()
                        last_discovery = current_time
                    except Exception as e:
                        logger.error(f"Discovery cycle error: {e}")
                
                # Run processing
                if current_time - last_processing >= processing_interval:
                    try:
                        self.run_processing(batch_size=10)
                        last_processing = current_time
                    except Exception as e:
                        logger.error(f"Processing cycle error: {e}")
                
                # Print stats periodically
                if self.stats['scraped'] > 0 and self.stats['scraped'] % 10 == 0:
                    self.print_stats()
                
                # Sleep to avoid busy loop
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            logger.info("Shutting down gracefully...")
            self.cleanup()
    
    def run_once(self):
        """Run one cycle of discovery and processing."""
        logger.info("Running single cycle...")
        
        self.run_discovery()
        time.sleep(5)
        self.run_processing(batch_size=20)
        
        self.print_stats()
    
    def cleanup(self):
        """Cleanup resources."""
        logger.info("Cleaning up...")
        self.executor.shutdown(wait=True)
        self.db.close()
        logger.info("Cleanup complete")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Job AI Agent - Autonomous Job Hunter with AI")
    parser.add_argument('--config', default='config/config.json', help='Config file path')
    
    # Mode selection (mutually exclusive)
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument('--parse-cv', action='store_true', help='Parse CV and cache profile')
    mode_group.add_argument('--discover', action='store_true', help='Run discovery only')
    mode_group.add_argument('--process', action='store_true', help='Process queued jobs only')
    mode_group.add_argument('--run', action='store_true', help='Run full cycle (discover + process)')
    mode_group.add_argument('--test', action='store_true', help='Run single test cycle')
    mode_group.add_argument('--continuous', action='store_true', help='Run continuously')
    
    # Options
    parser.add_argument('--batch-size', type=int, default=20, help='Number of jobs to process')
    parser.add_argument('--force-reparse', action='store_true', help='Force re-parse CV even if cached')
    parser.add_argument('--discovery-interval', type=int, default=3600, help='Discovery interval (seconds)')
    parser.add_argument('--processing-interval', type=int, default=300, help='Processing interval (seconds)')
    
    args = parser.parse_args()
    
    # Initialize agent
    agent = JobAIAgent(config_path=args.config)
    
    try:
        if args.parse_cv:
            # Parse CV only
            logger.info("=== CV Parsing Mode ===")
            if agent.cv_parser:
                profile = agent.cv_parser.get_or_parse_cv(force_reparse=args.force_reparse)
                if profile:
                    logger.success(f"✓ CV parsed successfully!")
                    logger.info(f"Name: {profile.get('personal', {}).get('name', 'Unknown')}")
                    
                    # Handle skills that might be nested lists
                    skills = profile.get('primary_skills', [])
                    if skills and isinstance(skills[0], list):
                        skills = [item for sublist in skills for item in sublist]
                    skills_str = ', '.join(str(s) for s in skills[:5]) if skills else 'None'
                    logger.info(f"Primary Skills: {skills_str}")
                    
                    # Handle job titles
                    roles = profile.get('primary_job_titles', [])
                    roles_str = ', '.join(str(r) for r in roles[:3]) if roles else 'None'
                    logger.info(f"Primary Roles: {roles_str}")
                    
                    logger.info(f"Experience: {profile.get('years_of_experience', 0)} years")
                    logger.info(f"Profile cached at: {agent.cv_parser.profile_cache_path}")
                else:
                    logger.error("Failed to parse CV")
            else:
                logger.error("CV parser not initialized. Check config and dependencies.")
        
        elif args.discover:
            # Discovery only
            logger.info("=== Discovery Mode ===")
            agent.run_discovery()
            agent.print_stats()
        
        elif args.process:
            # Processing only
            logger.info("=== Processing Mode ===")
            agent.run_processing(batch_size=args.batch_size)
            agent.print_stats()
        
        elif args.run:
            # Full cycle
            logger.info("=== Full Run Mode ===")
            agent.run_once()
        
        elif args.test:
            # Test mode
            agent.run_once()
        
        elif args.continuous:
            # Continuous mode
            agent.run_continuous(
                discovery_interval=args.discovery_interval,
                processing_interval=args.processing_interval
            )
        
        else:
            # Default: continuous mode
            logger.info("No mode specified, running continuous mode (use --help for options)")
            agent.run_continuous(
                discovery_interval=args.discovery_interval,
                processing_interval=args.processing_interval
            )
    
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        agent.cleanup()
    except Exception as e:
        logger.critical(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        agent.cleanup()
        sys.exit(1)


if __name__ == "__main__":
    main()
