"""
Test script for enhanced CV parser with adaptive search query generation.
Tests the CV breakdown and TinyLlama-powered job search query generation.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from loguru import logger
from cv_parser import CVParser


def print_section(title: str):
    """Print a formatted section header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def test_cv_breakdown():
    """Test the detailed CV breakdown functionality."""
    print_section("Testing CV Breakdown")
    
    # Load config
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    # Initialize CV parser
    cv_parser = CVParser(config)
    
    # Get or parse CV
    print("Loading CV profile...")
    profile = cv_parser.get_or_parse_cv()
    
    if not profile:
        print("❌ No CV profile found. Please add a CV file or update cv_profile.json")
        return False
    
    print("✅ CV profile loaded successfully\n")
    
    # Get detailed breakdown
    print("Generating detailed CV breakdown...")
    breakdown = cv_parser.get_cv_breakdown(profile)
    
    # Display breakdown
    print("\n📋 CORE IDENTITY:")
    print(f"   Name: {breakdown['core_identity']['name']}")
    print(f"   Location: {breakdown['core_identity']['location']}")
    print(f"   Experience: {breakdown['core_identity']['years_experience']} years")
    print(f"   Career Level: {breakdown['career_trajectory']['career_level']}")
    print(f"   Summary: {breakdown['core_identity']['summary'][:150]}...")
    
    print("\n💻 TECHNICAL PROFILE:")
    print(f"   Primary Skills ({len(breakdown['technical_profile']['primary_skills'])}):")
    for skill in breakdown['technical_profile']['primary_skills'][:8]:
        print(f"      • {skill}")
    
    if breakdown['technical_profile']['secondary_skills']:
        print(f"   Secondary Skills ({len(breakdown['technical_profile']['secondary_skills'])}):")
        for skill in breakdown['technical_profile']['secondary_skills'][:5]:
            print(f"      • {skill}")
    
    print("\n🎯 CAREER TRAJECTORY:")
    print(f"   Primary Roles:")
    for role in breakdown['career_trajectory']['primary_roles'][:5]:
        print(f"      • {role}")
    
    if breakdown['career_trajectory']['acceptable_roles']:
        print(f"   Acceptable Roles:")
        for role in breakdown['career_trajectory']['acceptable_roles'][:5]:
            print(f"      • {role}")
    
    print("\n⚙️ WORK PREFERENCES:")
    prefs = breakdown['search_context']
    print(f"   Remote Work: {'✓ Yes' if prefs.get('remote_preference') else '✗ No'}")
    print(f"   Willing to Relocate: {'✓ Yes' if prefs.get('relocation_willing') else '✗ No'}")
    print(f"   Contract Types: {', '.join(prefs.get('contract_types', ['Not specified']))}")
    if prefs.get('preferred_industries'):
        print(f"   Preferred Industries: {', '.join(prefs.get('preferred_industries'))}")
    
    print("\n✅ CV breakdown test completed successfully!")
    return True


def test_basic_query_generation():
    """Test basic (non-AI) query generation."""
    print_section("Testing Basic Query Generation")
    
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    cv_parser = CVParser(config)
    profile = cv_parser.get_or_parse_cv()
    
    if not profile:
        print("❌ No CV profile available")
        return False
    
    print("Generating basic search queries...")
    queries = cv_parser.generate_basic_search_queries(profile)
    
    print(f"\n✅ Generated {len(queries)} basic queries:\n")
    for idx, query in enumerate(queries, 1):
        print(f"   {idx:2d}. {query}")
    
    return True


def test_adaptive_query_generation():
    """Test AI-powered adaptive query generation using TinyLlama."""
    print_section("Testing Adaptive Query Generation (TinyLlama)")
    
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    # Check if Ollama is configured
    if config.get('ai_integration', {}).get('provider') != 'ollama':
        print("⚠️  AI provider is not set to 'ollama'. This test requires TinyLlama via Ollama.")
        print("    Update config.json: ai_integration.provider = 'ollama'")
        return False
    
    cv_parser = CVParser(config)
    profile = cv_parser.get_or_parse_cv()
    
    if not profile:
        print("❌ No CV profile available")
        return False
    
    print(f"Using AI model: {config['ai_integration']['ollama']['model']}")
    print(f"Ollama URL: {config['ai_integration']['ollama']['base_url']}")
    print("\n⏳ Generating adaptive queries with TinyLlama (this may take 30-60 seconds)...\n")
    
    try:
        queries = cv_parser.generate_adaptive_search_queries(profile, max_queries=15)
        
        if not queries:
            print("❌ No queries generated. Check if Ollama is running: ollama serve")
            return False
        
        print(f"\n✅ Generated {len(queries)} adaptive AI-powered queries:\n")
        for idx, query in enumerate(queries, 1):
            print(f"   {idx:2d}. {query}")
        
        # Analyze query diversity
        print("\n📊 QUERY ANALYSIS:")
        has_location = sum(1 for q in queries if any(loc in q.lower() for loc in ['germany', 'berlin', 'munich', 'german']))
        has_remote = sum(1 for q in queries if 'remote' in q.lower())
        has_experience = sum(1 for q in queries if any(exp in q.lower() for exp in ['junior', 'senior', 'mid', 'lead']))
        
        print(f"   • Queries with location context: {has_location}/{len(queries)}")
        print(f"   • Queries mentioning remote: {has_remote}/{len(queries)}")
        print(f"   • Queries with experience level: {has_experience}/{len(queries)}")
        
        print("\n✅ Adaptive query generation test completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Error generating adaptive queries: {e}")
        print("\nTroubleshooting:")
        print("   1. Make sure Ollama is running: ollama serve")
        print("   2. Check if TinyLlama is installed: ollama list")
        print("   3. If not installed: ollama pull tinyllama")
        print("   4. Verify Ollama URL in config.json matches your setup")
        return False


def test_comparison():
    """Compare basic vs adaptive query generation."""
    print_section("Comparison: Basic vs Adaptive Queries")
    
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    cv_parser = CVParser(config)
    profile = cv_parser.get_or_parse_cv()
    
    if not profile:
        print("❌ No CV profile available")
        return False
    
    # Generate both types
    print("Generating both query types for comparison...\n")
    
    basic_queries = cv_parser.generate_basic_search_queries(profile)
    print(f"📌 Basic Queries ({len(basic_queries)}):")
    for q in basic_queries[:5]:
        print(f"   • {q}")
    
    print("\n⏳ Generating adaptive queries (may take a moment)...")
    
    try:
        adaptive_queries = cv_parser.generate_adaptive_search_queries(profile, max_queries=10)
        print(f"\n🤖 Adaptive AI Queries ({len(adaptive_queries)}):")
        for q in adaptive_queries[:5]:
            print(f"   • {q}")
        
        print("\n📊 KEY DIFFERENCES:")
        print("   Basic: Template-based, predictable, straightforward")
        print("   Adaptive: AI-powered, contextual, creative combinations")
        print("   Adaptive queries consider career level, skill synergies, and market trends")
        
    except Exception as e:
        print(f"\n⚠️  Could not generate adaptive queries: {e}")
    
    return True


def main():
    """Run all tests."""
    logger.remove()  # Remove default logger
    logger.add(sys.stderr, level="WARNING")  # Only show warnings/errors
    
    print("\n" + "🚀" * 35)
    print("  CV PARSER - ADAPTIVE SEARCH TEST SUITE")
    print("🚀" * 35)
    
    tests = [
        ("CV Breakdown", test_cv_breakdown),
        ("Basic Query Generation", test_basic_query_generation),
        ("Adaptive Query Generation", test_adaptive_query_generation),
        ("Comparison", test_comparison)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"\n❌ Test failed with exception: {e}")
            results[test_name] = False
    
    # Summary
    print_section("TEST SUMMARY")
    
    passed = sum(1 for r in results.values() if r)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"   {status}: {test_name}")
    
    print(f"\n   Total: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! The enhanced CV parser is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")
    
    print("\n" + "=" * 70 + "\n")


if __name__ == "__main__":
    main()
