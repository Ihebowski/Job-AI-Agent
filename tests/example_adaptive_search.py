"""
Quick Example: Using the Enhanced CV Parser
Demonstrates the new adaptive search functionality.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, 'src')

from cv_parser import CVParser


def main():
    print("\n" + "="*60)
    print("  CV PARSER - ADAPTIVE SEARCH EXAMPLE")
    print("="*60 + "\n")
    
    # Load configuration
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    # Initialize CV Parser
    print("📄 Initializing CV Parser...")
    cv_parser = CVParser(config)
    
    # Load CV Profile
    print("📋 Loading CV Profile...")
    profile = cv_parser.get_or_parse_cv()
    
    if not profile:
        print("❌ No CV profile found!")
        print("   Please add your CV or update data/cv_profile.json")
        return
    
    # Show CV breakdown
    print("\n" + "-"*60)
    breakdown = cv_parser.get_cv_breakdown(profile)
    
    print(f"✅ Profile Loaded: {breakdown['core_identity']['name']}")
    print(f"   Location: {breakdown['core_identity']['location']}")
    print(f"   Experience: {breakdown['core_identity']['years_experience']} years")
    print(f"   Level: {breakdown['career_trajectory']['career_level'].title()}")
    print(f"   Skills: {len(breakdown['technical_profile']['primary_skills'])} primary + "
          f"{len(breakdown['technical_profile']['secondary_skills'])} secondary")
    
    # Generate adaptive queries
    print("\n" + "-"*60)
    print("🤖 Generating Adaptive Search Queries with TinyLlama...")
    print("   (This may take 30-60 seconds)\n")
    
    try:
        queries = cv_parser.generate_adaptive_search_queries(profile, max_queries=10)
        
        if queries:
            print(f"✅ Generated {len(queries)} adaptive queries:\n")
            for i, query in enumerate(queries, 1):
                print(f"   {i:2d}. {query}")
            
            print("\n" + "-"*60)
            print("💡 These queries can now be used for:")
            print("   • SerpAPI job searches")
            print("   • Job board discovery")
            print("   • Direct site searches")
            print("   • RSS feed monitoring")
            
            print("\n✨ Next Steps:")
            print("   1. Run main.py to start job discovery with these queries")
            print("   2. Check logs/ for search performance")
            print("   3. Review discovered jobs in Google Sheets or SQLite")
            
        else:
            print("❌ No queries generated.")
            print("   Check if Ollama is running: ollama serve")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\n🔧 Troubleshooting:")
        print("   1. Ensure Ollama is running: ollama serve")
        print("   2. Check TinyLlama is installed: ollama list")
        print("   3. Install if needed: ollama pull tinyllama")
    
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()
