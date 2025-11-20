"""
Test Alternative Jobs Finder
Tests the AI-powered alternative job suggestions feature.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from alternative_jobs_finder import AlternativeJobsFinder
from loguru import logger

# Configure logger
logger.remove()
logger.add(sys.stderr, level="INFO")


def load_config():
    """Load configuration file."""
    config_path = Path(__file__).parent.parent / 'config' / 'config.json'
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_cv_profile():
    """Load CV profile."""
    cv_path = Path(__file__).parent.parent / 'data' / 'cv_profile_corrected.json'
    with open(cv_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def test_alternative_jobs():
    """Test the alternative jobs finder."""
    print("\n" + "="*80)
    print("TESTING ALTERNATIVE JOBS FINDER")
    print("="*80 + "\n")
    
    # Load config and CV profile
    print("📋 Loading configuration and CV profile...")
    config = load_config()
    cv_profile = load_cv_profile()
    
    print(f"✓ CV Profile loaded: {cv_profile['personal']['name']}")
    print(f"✓ Primary Role: {cv_profile['primary_job_titles'][0]}")
    print(f"✓ Years of Experience: {cv_profile['years_of_experience']}")
    print()
    
    # Initialize alternative jobs finder
    print("🤖 Initializing Alternative Jobs Finder...")
    alt_finder = AlternativeJobsFinder(config, cv_profile)
    print(f"✓ Using AI provider: {alt_finder.provider}")
    print(f"✓ Using model: {alt_finder.model}")
    print()
    
    # Test domain inference
    print("🔍 Testing domain inference...")
    primary_skills = cv_profile.get('primary_skills', [])
    primary_titles = cv_profile.get('primary_job_titles', [])
    summary = cv_profile.get('summary', '')
    
    domain = alt_finder._infer_domain(primary_skills, primary_titles, summary)
    print(f"✓ Inferred domain: {domain}")
    print()
    
    # Generate alternative jobs
    print("🚀 Generating alternative job suggestions (this may take a moment)...")
    print("-" * 80)
    
    alternatives = alt_finder.find_alternative_jobs()
    
    if alternatives:
        print("\n✓ Alternative jobs generated successfully!")
        
        # Print formatted summary
        alt_finder.print_alternatives_summary()
        
        # Test getting all titles
        all_titles = alt_finder.get_all_alternative_titles()
        print(f"\n📊 Statistics:")
        print(f"  • Total alternative roles: {len(all_titles)}")
        
        categorized = alt_finder.get_categorized_alternatives()
        for category, titles in categorized.items():
            print(f"  • {category}: {len(titles)} roles")
        
        # Show reasoning
        print(f"\n💡 Reasoning:")
        reasoning = alt_finder.get_reasoning()
        for category, explanation in reasoning.items():
            print(f"  • {category}: {explanation}")
        
        print("\n" + "="*80)
        print("✅ TEST COMPLETED SUCCESSFULLY")
        print("="*80 + "\n")
        
        # Example: How these would be used in job searches
        print("\n📝 Example: Enhanced Job Search Queries")
        print("-" * 80)
        
        # Original primary titles
        original_titles = cv_profile.get('primary_job_titles', [])
        print(f"\nOriginal search titles ({len(original_titles)}):")
        for title in original_titles[:5]:
            print(f"  • {title}")
        
        # Alternative titles
        print(f"\nAlternative search titles ({len(all_titles)}):")
        for title in all_titles[:10]:
            print(f"  • {title}")
        
        # Combined coverage
        combined = list(set(original_titles + all_titles))
        print(f"\n📈 Search Coverage Expansion:")
        print(f"  Original: {len(original_titles)} job titles")
        print(f"  With alternatives: {len(combined)} job titles")
        print(f"  Increase: +{len(combined) - len(original_titles)} titles ({((len(combined) / len(original_titles)) - 1) * 100:.1f}% more coverage)")
        
    else:
        print("\n❌ Failed to generate alternative jobs")
        print("Check logs above for errors")
    
    print("\n" + "="*80 + "\n")


def test_with_specific_domain():
    """Test with a specific domain override."""
    print("\n" + "="*80)
    print("TESTING WITH SPECIFIC DOMAIN: IT Support")
    print("="*80 + "\n")
    
    config = load_config()
    cv_profile = load_cv_profile()
    
    alt_finder = AlternativeJobsFinder(config, cv_profile)
    
    # Force a specific domain
    print("🎯 Finding alternatives for IT Support domain...")
    alternatives = alt_finder.find_alternative_jobs(domain="IT Support", force_regenerate=True)
    
    if alternatives:
        alt_finder.print_alternatives_summary()
    else:
        print("❌ Failed to generate alternatives for IT Support domain")
    
    print("\n" + "="*80 + "\n")


def test_fallback():
    """Test fallback alternatives when AI is not available."""
    print("\n" + "="*80)
    print("TESTING FALLBACK ALTERNATIVES")
    print("="*80 + "\n")
    
    config = load_config()
    cv_profile = load_cv_profile()
    
    alt_finder = AlternativeJobsFinder(config, cv_profile)
    
    print("🔄 Testing fallback mechanism...")
    fallback = alt_finder._fallback_alternatives(
        domain="IT & Software Development",
        skills=cv_profile.get('primary_skills', []),
        titles=cv_profile.get('primary_job_titles', [])
    )
    
    print(f"✓ Fallback alternatives generated")
    print(f"Domain: {fallback['domain']}")
    print(f"Categories: {len(fallback['alternative_jobs'])}")
    
    for category, titles in fallback['alternative_jobs'].items():
        print(f"\n{category.replace('_', ' ').title()}:")
        for title in titles[:5]:
            print(f"  • {title}")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    print("\n" + "="*80)
    print("ALTERNATIVE JOBS FINDER - TEST SUITE")
    print("="*80)
    
    # Run all tests
    test_alternative_jobs()
    
    # Optional: Test with specific domain
    # Uncomment to test:
    # test_with_specific_domain()
    
    # Optional: Test fallback
    # Uncomment to test:
    # test_fallback()
    
    print("✅ All tests completed!")
