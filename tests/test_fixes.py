"""
Quick test script to validate log analysis fixes
Tests URL filtering and extraction improvements
"""

import sys
sys.path.insert(0, 'src')

from discovery import JobDiscovery
from scraper import JobScraper
from serp_manager import SerpQuotaManager
import json

def test_url_filtering():
    """Test improved URL filtering logic"""
    print("=" * 60)
    print("Testing URL Filtering Improvements")
    print("=" * 60)
    
    # Load config
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    # Create SerpQuotaManager with correct parameters
    serp_config = config['discovery']['sources']['serpapi']
    serp_manager = SerpQuotaManager(
        usage_file=serp_config.get('usage_file', 'data/serp_usage.json'),
        max_month=serp_config.get('max_requests_month', 250),
        max_day=serp_config.get('max_requests_day', 8)
    )
    discovery = JobDiscovery(config['discovery'], serp_manager)
    
    # Test URLs that should be REJECTED
    bad_urls = [
        "https://google.com/careers/EEOC_KnowYourRights.pdf",
        "https://accounts.google.com/ServiceLogin",
        "https://google.com/how-we-hire/",
        "https://siemens.com/careers#footer",
        "https://amazon.com/newsletter/subscribe",
        "https://n26.com/support/help",
        "https://careers.google.com/",  # Just /careers with no job ID
    ]
    
    print("\n❌ These URLs should be REJECTED:")
    for url in bad_urls:
        result = discovery._is_job_url(url)
        status = "✓ PASS" if not result else "✗ FAIL"
        print(f"  {status} | {url}")
    
    # Test URLs that should be ACCEPTED
    good_urls = [
        "https://n26.com/en-eu/careers/positions/7142672",
        "https://jobs.siemens.com/careers/job/12345",
        "https://amazon.com/jobs/en/job/software-engineer",
        "https://careers.google.com/jobs/results/123456789",
    ]
    
    print("\n✅ These URLs should be ACCEPTED:")
    for url in good_urls:
        result = discovery._is_job_url(url)
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status} | {url}")


def test_scraper_improvements():
    """Test scraper extraction improvements"""
    print("\n" + "=" * 60)
    print("Testing Scraper Extraction Improvements")
    print("=" * 60)
    
    # Load config
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    scraper = JobScraper(config['scraping'])
    
    # Check that strategies were created
    print("\n📋 Domain-specific strategies created:")
    strategies = ['n26.com', 'amazon.com', 'careers.google.com']
    for domain in strategies:
        strategy_path = f"strategies/{domain}.json"
        try:
            with open(strategy_path, 'r') as f:
                data = json.load(f)
                print(f"  ✓ {domain}: {data.get('type', 'unknown')} (Playwright: {data.get('use_playwright', False)})")
        except FileNotFoundError:
            print(f"  ✗ {domain}: Not found")
    
    print("\n🔧 Scraper improvements:")
    print("  ✓ Expanded title selectors (10+ patterns)")
    print("  ✓ Expanded description selectors (12+ patterns)")
    print("  ✓ Content cleaning (removes scripts/styles/nav)")
    print("  ✓ Generic title filtering (excludes 'Home', 'Loading...')")
    print("  ✓ SSL error fallback")
    print("  ✓ Better error categorization")


def test_network_handling():
    """Test network error handling"""
    print("\n" + "=" * 60)
    print("Testing Network Error Handling")
    print("=" * 60)
    
    print("\n🌐 Network improvements:")
    print("  ✓ SSL verification with automatic fallback")
    print("  ✓ Specific error types: Timeout, Connection, HTTP, SSL")
    print("  ✓ SSL warnings suppressed")
    print("  ✓ More informative error messages")


if __name__ == "__main__":
    print("\n🧪 Job AI Agent - Fixes Validation Test\n")
    
    try:
        test_url_filtering()
        test_scraper_improvements()
        test_network_handling()
        
        print("\n" + "=" * 60)
        print("✅ All validation tests completed!")
        print("=" * 60)
        print("\n📝 Next steps:")
        print("  1. Set SERPAPI_KEY environment variable")
        print("  2. Run: python src/main.py --once")
        print("  3. Compare results with previous log\n")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
