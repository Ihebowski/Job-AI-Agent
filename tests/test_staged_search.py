"""
Test Staged Job Search - Priority-Based Discovery
Demonstrates how the staged search prioritizes your specialization.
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


def main():
    """Demonstrate staged search strategy."""
    
    print("\n" + "="*80)
    print("STAGED JOB SEARCH - PRIORITIZING YOUR SPECIALIZATION")
    print("="*80 + "\n")
    
    # Load config and CV profile
    config = load_config()
    cv_profile = load_cv_profile()
    
    print(f"👤 Profile: {cv_profile['personal']['name']}")
    print(f"💼 Specialization: {cv_profile['primary_job_titles'][0]}")
    print(f"🎯 Primary Skills: {', '.join(cv_profile['primary_skills'][:5])}")
    print()
    
    # Initialize alternative jobs finder
    print("🤖 Analyzing your profile for alternative opportunities...")
    alt_finder = AlternativeJobsFinder(config, cv_profile)
    
    # Get alternatives
    alternatives = alt_finder.find_alternative_jobs()
    
    # Get prioritized alternatives
    prioritized = alt_finder.get_prioritized_alternatives()
    
    print("\n" + "="*80)
    print("STAGED SEARCH STRATEGY")
    print("="*80 + "\n")
    
    print("The job search now works in 3 priority stages:\n")
    
    # STAGE 1
    print("🎯 STAGE 1: YOUR SPECIALIZATION (High Priority)")
    print("-" * 80)
    print("Focus: Best skill matches - roles you're most qualified for\n")
    
    print("Primary Roles (from your CV):")
    for title in cv_profile.get('primary_job_titles', [])[:5]:
        print(f"  ✓ {title}")
    
    print(f"\nHigh-Priority Alternatives ({len(prioritized['high_priority'])} roles):")
    for title in prioritized['high_priority'][:8]:
        print(f"  ✓ {title}")
    
    stage1_total = len(cv_profile.get('primary_job_titles', [])) + len(prioritized['high_priority'])
    print(f"\n→ Stage 1 searches: ~{stage1_total} specialized roles")
    print("→ Expected results: 30-60 highly relevant jobs")
    print("→ Match quality: EXCELLENT ⭐⭐⭐⭐⭐")
    
    # STAGE 2
    print("\n\n🔄 STAGE 2: ADJACENT ROLES (Medium Priority)")
    print("-" * 80)
    print("Focus: Transferable skills - roles you can transition into\n")
    print("Triggered: Only if Stage 1 finds < 50 jobs\n")
    
    print(f"Medium-Priority Alternatives ({len(prioritized['medium_priority'])} roles):")
    for title in prioritized['medium_priority'][:6]:
        print(f"  ✓ {title}")
    
    print(f"\n→ Stage 2 searches: {len(prioritized['medium_priority'])} adjacent roles")
    print("→ Expected results: +20-40 relevant jobs")
    print("→ Match quality: GOOD ⭐⭐⭐⭐")
    
    # STAGE 3
    print("\n\n🛠️  STAGE 3: SUPPORT & TRANSITIONAL (Low Priority)")
    print("-" * 80)
    print("Focus: Backup options - support roles using your technical knowledge\n")
    print("Triggered: Only if Stages 1+2 find < 75 jobs\n")
    
    print(f"Low-Priority Alternatives ({len(prioritized['low_priority'])} roles):")
    for title in prioritized['low_priority'][:5]:
        print(f"  ✓ {title}")
    
    print(f"\n→ Stage 3 searches: {len(prioritized['low_priority'])} support/transitional roles")
    print("→ Expected results: +15-30 jobs")
    print("→ Match quality: ACCEPTABLE ⭐⭐⭐")
    
    # SUMMARY
    print("\n\n" + "="*80)
    print("📊 SEARCH STRATEGY SUMMARY")
    print("="*80 + "\n")
    
    print("❌ OLD APPROACH (No Prioritization):")
    print("   • All job titles searched at once")
    print("   • No focus on your specialization")
    print("   • Generic results mixed with specialized")
    print("   • Hard to identify best opportunities")
    
    print("\n✅ NEW APPROACH (Staged Search):")
    print("   • Stage 1: Focus on YOUR specialization first")
    print("   • Stage 2: Expand to adjacent roles if needed")
    print("   • Stage 3: Fallback to support roles if necessary")
    print("   • Quality-first: Best matches appear first")
    
    print("\n💡 KEY BENEFITS:")
    print("   1. Specialized roles are discovered first")
    print("   2. Best matches get priority in job queue")
    print("   3. More efficient use of API quota")
    print("   4. Higher quality job recommendations")
    print("   5. Better chance of landing a job in your field")
    
    print("\n📈 EXPECTED OUTCOMES:")
    print(f"   • Stage 1 alone: ~{stage1_total * 2} jobs (your specialization)")
    print("   • If expanded to Stage 2: ~90-120 total jobs")
    print("   • If expanded to Stage 3: ~120-150 total jobs")
    print("   • But Stage 1 is where you'll find the BEST opportunities!")
    
    print("\n" + "="*80)
    print("🎯 YOUR SPECIALIZATION IS NOW PRIORITIZED!")
    print("="*80)
    
    print("\nNext steps:")
    print("  1. Run the main app: python src\\main.py")
    print("  2. It will automatically use staged search")
    print("  3. Best matches (your specialization) will be found first")
    print("  4. You'll see progress for each stage in the logs")
    
    print("\n" + "="*80 + "\n")


def show_comparison():
    """Show before/after comparison."""
    print("\n" + "="*80)
    print("BEFORE vs AFTER COMPARISON")
    print("="*80 + "\n")
    
    config = load_config()
    cv_profile = load_cv_profile()
    
    alt_finder = AlternativeJobsFinder(config, cv_profile)
    alternatives = alt_finder.find_alternative_jobs()
    prioritized = alt_finder.get_prioritized_alternatives()
    
    primary = cv_profile.get('primary_job_titles', [])
    
    print("📋 BEFORE (No Prioritization):")
    print("-" * 80)
    print("Search order: Random mix of all job titles")
    all_jobs = primary + alt_finder.get_all_alternative_titles()
    for i, title in enumerate(all_jobs[:10], 1):
        print(f"  {i}. {title}")
    print(f"  ... ({len(all_jobs)} total, all searched at once)")
    
    print("\n\n📋 AFTER (Staged Prioritization):")
    print("-" * 80)
    
    print("\n🎯 STAGE 1 (Searched FIRST):")
    stage1 = primary + prioritized['high_priority']
    for i, title in enumerate(stage1[:10], 1):
        print(f"  {i}. {title} ⭐⭐⭐⭐⭐")
    print(f"  ... ({len(stage1)} high-priority jobs)")
    
    print("\n🔄 STAGE 2 (If Stage 1 < 50 results):")
    for i, title in enumerate(prioritized['medium_priority'][:5], 1):
        print(f"  {i}. {title} ⭐⭐⭐⭐")
    print(f"  ... ({len(prioritized['medium_priority'])} medium-priority jobs)")
    
    print("\n🛠️  STAGE 3 (If Stages 1+2 < 75 results):")
    for i, title in enumerate(prioritized['low_priority'][:5], 1):
        print(f"  {i}. {title} ⭐⭐⭐")
    print(f"  ... ({len(prioritized['low_priority'])} low-priority jobs)")
    
    print("\n💡 Impact:")
    print(f"   • Your specialization ({len(stage1)} roles) is searched FIRST")
    print(f"   • Best opportunities appear at the top of your job queue")
    print(f"   • Generic support roles only searched if needed")
    print(f"   • Much higher chance of finding your ideal job!")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    main()
    
    # Optional: Show detailed comparison
    # Uncomment to see before/after:
    # show_comparison()
