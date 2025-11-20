"""
CV Profile Viewer - Display parsed CV information in readable format
"""

import json
import sys
from pathlib import Path
from datetime import datetime


def format_section(title, content, indent=0):
    """Format a section with title and content."""
    indent_str = "  " * indent
    print(f"\n{indent_str}{'=' * 60}")
    print(f"{indent_str}{title}")
    print(f"{indent_str}{'=' * 60}")
    
    if isinstance(content, dict):
        for key, value in content.items():
            if isinstance(value, (list, dict)):
                print(f"{indent_str}{key}:")
                format_value(value, indent + 1)
            else:
                print(f"{indent_str}{key}: {value}")
    elif isinstance(content, list):
        format_value(content, indent)
    else:
        print(f"{indent_str}{content}")


def format_value(value, indent=0):
    """Format a value with proper indentation."""
    indent_str = "  " * indent
    
    if isinstance(value, list):
        for i, item in enumerate(value, 1):
            if isinstance(item, dict):
                print(f"{indent_str}[{i}]")
                for k, v in item.items():
                    print(f"{indent_str}  {k}: {v}")
            elif isinstance(item, list):
                print(f"{indent_str}[{i}] {', '.join(str(x) for x in item)}")
            else:
                print(f"{indent_str}• {item}")
    elif isinstance(value, dict):
        for key, val in value.items():
            if isinstance(val, (list, dict)):
                print(f"{indent_str}{key}:")
                format_value(val, indent + 1)
            else:
                print(f"{indent_str}{key}: {val}")
    else:
        print(f"{indent_str}{value}")


def view_cv_profile(profile_path="data/cv_profile.json"):
    """Display CV profile in a readable format."""
    
    profile_file = Path(profile_path)
    
    if not profile_file.exists():
        print(f"❌ Error: CV profile not found at {profile_path}")
        print("\nPlease run first:")
        print("  python src/main.py --parse-cv")
        return False
    
    try:
        with open(profile_file, 'r', encoding='utf-8') as f:
            profile = json.load(f)
    except Exception as e:
        print(f"❌ Error reading profile: {e}")
        return False
    
    # Header
    print("\n" + "=" * 70)
    print("CV PROFILE VIEWER - Parsed Information")
    print("=" * 70)
    
    # Metadata
    if '_metadata' in profile:
        meta = profile['_metadata']
        print(f"\nParsed: {meta.get('parsed_at', 'Unknown')}")
        print(f"Source: {meta.get('cv_path', 'Unknown')}")
        print(f"Parser Version: {meta.get('parser_version', 'Unknown')}")
    
    # Personal Information
    if 'personal' in profile:
        format_section("📋 PERSONAL INFORMATION", profile['personal'])
    
    # Summary
    if 'summary' in profile:
        format_section("📝 PROFESSIONAL SUMMARY", profile['summary'])
    
    # Primary Skills
    if 'primary_skills' in profile:
        format_section("🔧 PRIMARY SKILLS", profile['primary_skills'])
    
    # Secondary Skills
    if 'secondary_skills' in profile:
        format_section("🛠️  SECONDARY SKILLS", profile['secondary_skills'])
    
    # Soft Skills
    if 'soft_skills' in profile:
        format_section("💡 SOFT SKILLS", profile['soft_skills'])
    
    # Experience
    if 'experience' in profile:
        format_section("💼 WORK EXPERIENCE", profile['experience'])
    
    # Education
    if 'education' in profile:
        format_section("🎓 EDUCATION", profile['education'])
    
    # Certifications
    if 'certifications' in profile:
        format_section("📜 CERTIFICATIONS", profile['certifications'])
    
    # Languages
    if 'languages' in profile:
        format_section("🌍 LANGUAGES", profile['languages'])
    
    # Years of Experience
    if 'years_of_experience' in profile:
        print(f"\n{'=' * 70}")
        print(f"⏱️  YEARS OF EXPERIENCE: {profile['years_of_experience']}")
        print(f"{'=' * 70}")
    
    # Primary Job Titles
    if 'primary_job_titles' in profile:
        format_section("🎯 PRIMARY JOB TITLES", profile['primary_job_titles'])
    
    # Acceptable Job Titles
    if 'acceptable_job_titles' in profile:
        format_section("✅ ACCEPTABLE JOB TITLES (Related Roles)", profile['acceptable_job_titles'])
    
    # Work Preferences
    if 'work_preferences' in profile:
        format_section("⚙️  WORK PREFERENCES", profile['work_preferences'])
    
    # Generated Search Queries
    print(f"\n{'=' * 70}")
    print("🔍 GENERATED SEARCH QUERIES")
    print(f"{'=' * 70}")
    
    # Load and generate queries
    try:
        import sys
        sys.path.insert(0, 'src')
        from cv_parser import CVParser
        
        with open('config/config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        parser = CVParser(config)
        queries = parser.generate_search_queries(profile)
        
        if queries:
            for i, query in enumerate(queries, 1):
                print(f"  {i}. {query}")
        else:
            print("  No queries generated")
    except Exception as e:
        print(f"  Could not generate queries: {e}")
    
    # Footer
    print(f"\n{'=' * 70}")
    print("✅ CV Profile Loaded Successfully")
    print(f"{'=' * 70}\n")
    
    # Tips
    print("💡 TIPS:")
    print("  • If information looks incorrect, update your CV and re-parse:")
    print("    python src/main.py --parse-cv --force-reparse")
    print("\n  • To start job hunting with this profile:")
    print("    python src/main.py --run")
    print()
    
    return True


def compare_with_raw_cv(cv_path="data/cv.pdf"):
    """Show raw CV text for comparison."""
    cv_file = Path(cv_path)
    
    if not cv_file.exists():
        print(f"CV file not found: {cv_path}")
        return
    
    print("\n" + "=" * 70)
    print("RAW CV TEXT (First 2000 characters)")
    print("=" * 70)
    
    try:
        if cv_path.endswith('.pdf'):
            try:
                import PyPDF2
                with open(cv_file, 'rb') as f:
                    pdf_reader = PyPDF2.PdfReader(f)
                    text = ""
                    for page in pdf_reader.pages[:3]:  # First 3 pages
                        text += page.extract_text()
                    print(text[:2000])
            except ImportError:
                print("PyPDF2 not installed. Cannot read PDF.")
        elif cv_path.endswith('.txt'):
            with open(cv_file, 'r', encoding='utf-8') as f:
                print(f.read(2000))
        else:
            print(f"Unsupported format: {cv_path}")
    except Exception as e:
        print(f"Error reading CV: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="View parsed CV profile")
    parser.add_argument('--profile', default='data/cv_profile.json', help='Path to CV profile JSON')
    parser.add_argument('--raw', action='store_true', help='Also show raw CV text')
    parser.add_argument('--cv', default='data/cv.pdf', help='Path to original CV')
    
    args = parser.parse_args()
    
    # View parsed profile
    success = view_cv_profile(args.profile)
    
    # Optionally show raw CV
    if success and args.raw:
        compare_with_raw_cv(args.cv)
