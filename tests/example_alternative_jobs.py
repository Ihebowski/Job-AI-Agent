"""
Simple Example: Alternative Jobs Finder
Demonstrates how to use the alternative jobs feature.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from alternative_jobs_finder import AlternativeJobsFinder


def main():
    """Simple demonstration of alternative jobs feature."""
    
    # Load configuration
    config_path = Path(__file__).parent.parent / 'config' / 'config.json'
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    # Load CV profile
    cv_path = Path(__file__).parent.parent / 'data' / 'cv_profile_corrected.json'
    with open(cv_path, 'r', encoding='utf-8') as f:
        cv_profile = json.load(f)
    
    print("\n" + "="*80)
    print("ALTERNATIVE JOBS FINDER - SIMPLE EXAMPLE")
    print("="*80 + "\n")
    
    # Show current profile
    print(f"👤 Name: {cv_profile['personal']['name']}")
    print(f"💼 Current Role: {cv_profile['primary_job_titles'][0]}")
    print(f"📅 Experience: {cv_profile['years_of_experience']} years")
    print(f"🎯 Primary Skills: {', '.join(cv_profile['primary_skills'][:5])}")
    print()
    
    # Create alternative jobs finder
    print("🤖 Initializing Alternative Jobs Finder...")
    alt_finder = AlternativeJobsFinder(config, cv_profile)
    print()
    
    # Find alternatives
    print("🔍 Finding alternative job opportunities...")
    alternatives = alt_finder.find_alternative_jobs()
    print()
    
    # Display results
    alt_finder.print_alternatives_summary()
    
    # Show how this helps in job search
    print("\n💡 HOW THIS HELPS YOUR JOB SEARCH:")
    print("-" * 80)
    
    original_titles = cv_profile['primary_job_titles']
    all_alternatives = alt_finder.get_all_alternative_titles()
    
    print(f"\n1️⃣ BEFORE (Original titles only):")
    print(f"   Searching for: {len(original_titles)} job titles")
    for title in original_titles[:3]:
        print(f"   • {title}")
    
    print(f"\n2️⃣ AFTER (With alternatives):")
    print(f"   Searching for: {len(original_titles) + len(all_alternatives)} job titles")
    print(f"   Original: {len(original_titles)} titles")
    print(f"   Alternative: {len(all_alternatives)} titles")
    
    print(f"\n3️⃣ COVERAGE INCREASE:")
    increase_pct = (len(all_alternatives) / len(original_titles)) * 100
    print(f"   +{len(all_alternatives)} more job titles to search")
    print(f"   That's {increase_pct:.0f}% more opportunities!")
    
    print("\n" + "="*80)
    print("✅ EXAMPLE COMPLETED")
    print("="*80 + "\n")
    
    # Practical examples
    print("\n📝 PRACTICAL EXAMPLES:")
    print("-" * 80)
    print("\nAs a Flutter Developer, you can also apply for:")
    print()
    
    categorized = alt_finder.get_categorized_alternatives()
    
    # Show a few from each category
    print("🎯 Closely Related (direct fits):")
    for title in categorized.get('closely_related', [])[:3]:
        print(f"   ✓ {title}")
    
    print("\n🛠️ Technical Support (using your tech knowledge):")
    for title in categorized.get('support_operations', [])[:3]:
        print(f"   ✓ {title}")
    
    print("\n🔄 Adjacent Roles (transferable skills):")
    for title in categorized.get('adjacent_roles', [])[:3]:
        print(f"   ✓ {title}")
    
    print("\n⭐ Specialized (your domain expertise):")
    for title in categorized.get('specialized_niches', [])[:3]:
        print(f"   ✓ {title}")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    main()
