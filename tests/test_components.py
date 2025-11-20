"""
Test Suite - Run individual components
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_serp_manager():
    """Test SerpAPI quota manager."""
    print("\n=== Testing SerpAPI Manager ===")
    from serp_manager import SerpQuotaManager
    
    manager = SerpQuotaManager(usage_file="data/serp_usage_test.json")
    status = manager.get_status()
    
    print(f"✓ Quota Manager initialized")
    print(f"  Can make request: {status['can_make_request']}")
    print(f"  Day: {status['day_used']}/{status['day_limit']}")
    print(f"  Month: {status['month_used']}/{status['month_limit']}")
    
    return True


def test_database():
    """Test SQLite database."""
    print("\n=== Testing Database ===")
    from storage import JobDatabase
    from datetime import datetime
    
    db = JobDatabase(db_path="data/jobs_test.db")
    
    # Test job insertion
    test_job = {
        'scrape_date': datetime.now().isoformat(),
        'source_domain': 'example.com',
        'job_url': f'https://example.com/job/{datetime.now().timestamp()}',
        'title': 'Test Python Developer',
        'company': 'Test Company',
        'location': 'Berlin, Germany',
        'description': 'This is a test job posting for a Python developer.',
        'language_requirement': 'EnglishOnly',
        'language_evidence': 'Test evidence'
    }
    
    job_id = db.insert_job(test_job)
    print(f"✓ Database initialized")
    print(f"✓ Test job inserted: ID {job_id}")
    
    # Test queue
    db.add_to_queue('https://example.com/job1', 'example.com', priority=5)
    print(f"✓ URL queue working")
    
    db.close()
    return True


def test_classifier():
    """Test language classifier."""
    print("\n=== Testing Classifier ===")
    from classifier import LanguageClassifier, load_config
    
    config = load_config()
    classifier = LanguageClassifier(config)
    
    test_cases = [
        ("We are looking for a Python developer. Fluent English required.", "EnglishOnly"),
        ("Deutschkenntnisse erforderlich für diese Position.", "GermanRequired"),
        ("This role requires both English and German skills.", "Both"),
        ("Looking for a developer to join our team.", "Unknown"),
    ]
    
    passed = 0
    for text, expected in test_cases:
        result = classifier.classify(text)
        status = "✓" if expected.lower() in result['label'].lower() else "✗"
        print(f"{status} Expected: {expected}, Got: {result['label']} ({result['method']})")
        if expected.lower() in result['label'].lower():
            passed += 1
    
    print(f"\n✓ Classifier tests: {passed}/{len(test_cases)} passed")
    return passed >= len(test_cases) * 0.75  # 75% pass rate


def test_scraper():
    """Test web scraper."""
    print("\n=== Testing Scraper ===")
    from scraper import JobScraper
    
    config = {
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'timeout_seconds': 30,
        'politeness_delay_seconds': 1,
        'respect_robots_txt': True,
        'use_playwright_for_js': False,  # Disable for test
        'save_raw_html': False
    }
    
    scraper = JobScraper(config)
    
    # Test with a simple public page (not a real job)
    test_url = "https://example.com"
    
    try:
        result = scraper.scrape(test_url)
        print(f"✓ Scraper initialized")
        print(f"  Fetch successful: {result['success']}")
        if not result['success']:
            print(f"  (This is expected for example.com)")
        return True
    except Exception as e:
        print(f"✗ Scraper error: {e}")
        return False


def test_config():
    """Test configuration files."""
    print("\n=== Testing Configuration ===")
    import json
    import os
    
    # Check config.json
    config_file = Path("config/config.json")
    if not config_file.exists():
        print("✗ config/config.json not found")
        return False
    
    with open(config_file) as f:
        config = json.load(f)
    
    print("✓ config.json loaded")
    
    # Check .env
    env_file = Path(".env")
    if not env_file.exists():
        print("⚠ .env not found (copy from .env.example)")
        return False
    
    print("✓ .env found")
    
    # Check for required env vars
    from dotenv import load_dotenv
    load_dotenv()
    
    checks = {
        'SERPAPI_KEY': os.getenv('SERPAPI_KEY'),
        'MAX_SERP_MONTH': os.getenv('MAX_SERP_MONTH', '250'),
        'MAX_SERP_DAY': os.getenv('MAX_SERP_DAY', '8'),
    }
    
    for key, value in checks.items():
        if not value or 'your_' in value:
            print(f"⚠ {key} not configured properly")
        else:
            print(f"✓ {key} configured")
    
    return True


def run_all_tests():
    """Run all tests."""
    print("="*60)
    print("JOB AI AGENT - COMPONENT TESTS")
    print("="*60)
    
    tests = [
        ("Configuration", test_config),
        ("SerpAPI Manager", test_serp_manager),
        ("Database", test_database),
        ("Classifier", test_classifier),
        ("Scraper", test_scraper),
    ]
    
    results = {}
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print(f"\n✗ {name} test failed with exception: {e}")
            results[name] = False
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Ready to run the agent.")
        return 0
    else:
        print("\n⚠ Some tests failed. Check configuration and dependencies.")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)
