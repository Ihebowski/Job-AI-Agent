"""
CV Re-parsing Tool - Force reparse your CV with better prompting
Helps diagnose and fix CV parsing issues
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, 'src')

from loguru import logger
from cv_parser import CVParser


def main():
    print("\n" + "="*70)
    print("  CV RE-PARSING TOOL")
    print("="*70 + "\n")
    
    # Load config
    with open('config/config.json', 'r') as f:
        config = json.load(f)
    
    # Check CV file
    cv_path = Path(config.get('cv_profile', {}).get('cv_path', 'data/cv.pdf'))
    
    print(f"📄 Checking CV file: {cv_path}")
    
    if not cv_path.exists():
        print(f"\n❌ CV file not found at: {cv_path}")
        print("\nPlease:")
        print("  1. Add your CV file to the data/ folder")
        print("  2. Update config.json -> cv_profile.cv_path")
        print("\nSupported formats: PDF, DOCX, TXT")
        return
    
    print(f"✅ CV file found: {cv_path.name} ({cv_path.stat().st_size / 1024:.1f} KB)")
    
    # Show current profile
    profile_path = Path(config.get('cv_profile', {}).get('profile_cache', 'data/cv_profile.json'))
    if profile_path.exists():
        print(f"\n📋 Current cached profile found")
        with open(profile_path, 'r', encoding='utf-8') as f:
            current = json.load(f)
        print(f"   Name: {current.get('personal', {}).get('name', 'N/A')}")
        print(f"   Parsed: {current.get('_metadata', {}).get('parsed_at', 'Unknown')}")
    
    # Ask to reparse
    print("\n" + "-"*70)
    response = input("Do you want to FORCE RE-PARSE your CV? (yes/no): ").strip().lower()
    
    if response not in ['yes', 'y']:
        print("\n❌ Cancelled. No changes made.")
        return
    
    # Initialize parser
    print("\n🔄 Initializing CV Parser...")
    cv_parser = CVParser(config)
    
    # Extract text first to show what was read
    print("\n📖 Extracting text from CV...")
    cv_text = cv_parser._extract_text_from_cv()
    
    if not cv_text:
        print("❌ Could not extract text from CV!")
        print("\nPossible issues:")
        print("  • PDF is encrypted or image-based (needs OCR)")
        print("  • DOCX file is corrupted")
        print("  • File format not supported")
        return
    
    print(f"✅ Extracted {len(cv_text)} characters")
    print(f"\n📝 First 500 characters of your CV:")
    print("-"*70)
    print(cv_text[:500])
    print("-"*70)
    
    # Confirm the text looks right
    print("\n❓ Does the extracted text look correct? (yes/no): ", end='')
    text_check = input().strip().lower()
    
    if text_check not in ['yes', 'y']:
        print("\n⚠️  Text extraction issue detected!")
        print("\nTroubleshooting:")
        print("  • If PDF is image-based, convert to text-based PDF first")
        print("  • Try saving your CV as .docx or .txt format")
        print("  • Check if PDF has copy protection")
        return
    
    # Parse with AI
    print("\n🤖 Parsing CV with AI (this may take 30-60 seconds)...")
    print(f"   Using: {config['ai_integration']['provider']} - {config['ai_integration'].get('ollama', {}).get('model', 'N/A')}")
    print("   ⏳ Please wait...\n")
    
    try:
        profile = cv_parser.get_or_parse_cv(force_reparse=True)
        
        if not profile:
            print("❌ Parsing failed!")
            print("\nCheck:")
            print("  • Is Ollama running? (ollama serve)")
            print("  • Is TinyLlama installed? (ollama list)")
            print("  • Check logs in logs/ directory")
            return
        
        print("✅ CV parsed successfully!")
        
        # Display results
        print("\n" + "="*70)
        print("  PARSED CV PROFILE")
        print("="*70)
        
        print("\n👤 PERSONAL INFO:")
        personal = profile.get('personal', {})
        for key, value in personal.items():
            print(f"   {key.title()}: {value}")
        
        print("\n📝 SUMMARY:")
        print(f"   {profile.get('summary', 'N/A')[:200]}")
        
        print(f"\n💻 PRIMARY SKILLS ({len(profile.get('primary_skills', []))}):")
        for skill in profile.get('primary_skills', [])[:10]:
            print(f"   • {skill}")
        
        print(f"\n🔧 SECONDARY SKILLS ({len(profile.get('secondary_skills', []))}):")
        for skill in profile.get('secondary_skills', [])[:8]:
            print(f"   • {skill}")
        
        print(f"\n💼 EXPERIENCE:")
        for exp in profile.get('experience', [])[:3]:
            print(f"   • {exp.get('title', 'N/A')} at {exp.get('company', 'N/A')}")
            print(f"     Duration: {exp.get('duration', 'N/A')}")
        
        print(f"\n🎓 EDUCATION:")
        for edu in profile.get('education', []):
            print(f"   • {edu.get('degree', 'N/A')} - {edu.get('institution', 'N/A')}")
        
        print(f"\n🎯 JOB TITLES:")
        print(f"   Primary: {', '.join(profile.get('primary_job_titles', [])[:5])}")
        print(f"   Acceptable: {', '.join(profile.get('acceptable_job_titles', [])[:5])}")
        
        print(f"\n⚙️ WORK PREFERENCES:")
        prefs = profile.get('work_preferences', {})
        print(f"   Remote: {prefs.get('remote', 'N/A')}")
        print(f"   Relocation: {prefs.get('relocation', 'N/A')}")
        print(f"   Contract: {', '.join(prefs.get('contract_type', []))}")
        
        print("\n" + "="*70)
        
        # Validation check
        issues = []
        if personal.get('name', '').lower() in ['full name', 'name', 'n/a']:
            issues.append("⚠️  Name looks like template data")
        if not profile.get('primary_skills'):
            issues.append("⚠️  No primary skills found")
        if not profile.get('experience'):
            issues.append("⚠️  No experience found")
        if profile.get('years_of_experience', 0) == 0:
            issues.append("⚠️  Years of experience is 0")
        
        if issues:
            print("\n⚠️  POTENTIAL ISSUES DETECTED:")
            for issue in issues:
                print(f"   {issue}")
            print("\nThe AI may not have parsed your CV correctly.")
            print("Consider:")
            print("  • Check if CV text extraction is correct")
            print("  • Try a different AI model (e.g., llama3.2)")
            print("  • Manually edit data/cv_profile.json")
        else:
            print("\n✅ Profile looks good!")
        
        print("\n💾 Profile saved to: data/cv_profile.json")
        print("\n🎯 Next steps:")
        print("   1. Review the profile above")
        print("   2. If incorrect, manually edit data/cv_profile.json")
        print("   3. Run: python test_cv_adaptive_search.py")
        print("   4. Run: python src/main.py")
        
    except Exception as e:
        print(f"\n❌ Error during parsing: {e}")
        import traceback
        traceback.print_exc()
        print("\nCheck logs/agent_*.log for details")


if __name__ == "__main__":
    main()
