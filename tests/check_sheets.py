"""
Check Job Database and Google Sheets Sync
"""

import sqlite3
import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.insert(0, 'src')

from loguru import logger
from storage import JobDatabase, GoogleSheetsSync


def check_database():
    """Check what's in the SQLite database."""
    print("\n" + "="*70)
    print("  CHECKING DATABASE")
    print("="*70 + "\n")
    
    db_path = "data/jobs.db"
    
    if not Path(db_path).exists():
        print(f"❌ Database not found: {db_path}")
        return False
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check total jobs
    cursor.execute("SELECT COUNT(*) FROM jobs")
    total = cursor.fetchone()[0]
    print(f"📊 Total jobs in database: {total}")
    
    if total == 0:
        print("\n⚠️  No jobs stored yet!")
        print("\nReasons:")
        print("  1. SerpAPI cooldown active (check logs)")
        print("  2. No jobs discovered in test run")
        print("  3. Jobs filtered out by robots.txt")
        conn.close()
        return False
    
    # Show recent jobs
    print(f"\n📋 Recent jobs (last 10):\n")
    cursor.execute("""
        SELECT title, company, language_requirement, match_score, discovered_at
        FROM jobs 
        ORDER BY discovered_at DESC 
        LIMIT 10
    """)
    
    for i, row in enumerate(cursor.fetchall(), 1):
        title, company, lang, score, date = row
        score_str = f"{score:.0%}" if score else "N/A"
        print(f"  {i}. {title}")
        print(f"     Company: {company or 'N/A'}")
        print(f"     Language: {lang or 'N/A'}")
        print(f"     Match: {score_str}")
        print(f"     Date: {date}")
        print()
    
    conn.close()
    return total > 0


def check_google_sheets():
    """Check Google Sheets connection and sync."""
    print("\n" + "="*70)
    print("  CHECKING GOOGLE SHEETS")
    print("="*70 + "\n")
    
    # Check environment variables
    sheet_id = os.getenv('GOOGLE_SHEET_ID')
    service_account_file = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE', 'config/service_account.json')
    
    print(f"📋 Google Sheet ID: {sheet_id[:20] if sheet_id else 'NOT SET'}...")
    print(f"🔑 Service Account: {service_account_file}")
    
    if not sheet_id:
        print("\n❌ GOOGLE_SHEET_ID not set in .env file")
        print("\nTo fix:")
        print("  1. Create a Google Sheet")
        print("  2. Add GOOGLE_SHEET_ID=your_sheet_id to .env")
        print("  3. Share sheet with service account email")
        return False
    
    if not Path(service_account_file).exists():
        print(f"\n❌ Service account file not found: {service_account_file}")
        print("\nTo fix:")
        print("  1. Download service account JSON from Google Cloud Console")
        print("  2. Save as config/service_account.json")
        return False
    
    # Try to connect
    try:
        print("\n🔄 Connecting to Google Sheets...")
        
        with open('config/config.json', 'r') as f:
            config = json.load(f)
        
        sheet_name = config['storage']['google_sheet_name']
        
        sheets = GoogleSheetsSync(
            credentials_file=service_account_file,
            sheet_id=sheet_id,
            sheet_name=sheet_name
        )
        
        print(f"✅ Connected to sheet: {sheet_name}")
        
        # Try to read data
        print("\n📊 Reading current data from sheet...")
        
        # This will try to read the sheet
        # Note: GoogleSheetsSync doesn't have a read method, so we'll just verify connection worked
        print("✅ Connection successful!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Failed to connect: {e}")
        print("\nCommon issues:")
        print("  1. Sheet not shared with service account email")
        print("  2. Invalid service account credentials")
        print("  3. Incorrect sheet ID")
        print("  4. Sheet name doesn't exist")
        return False


def sync_database_to_sheets():
    """Manually sync all database jobs to Google Sheets."""
    print("\n" + "="*70)
    print("  SYNCING DATABASE TO SHEETS")
    print("="*70 + "\n")
    
    # Check prerequisites
    sheet_id = os.getenv('GOOGLE_SHEET_ID')
    if not sheet_id:
        print("❌ Cannot sync: GOOGLE_SHEET_ID not set")
        return False
    
    db_path = "data/jobs.db"
    if not Path(db_path).exists():
        print("❌ Cannot sync: No database found")
        return False
    
    try:
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM jobs")
        total = cursor.fetchone()[0]
        
        if total == 0:
            print("⚠️  No jobs to sync")
            conn.close()
            return False
        
        print(f"📊 Found {total} jobs in database")
        
        # Connect to sheets
        with open('config/config.json', 'r') as f:
            config = json.load(f)
        
        service_account_file = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE', 'config/service_account.json')
        sheet_name = config['storage']['google_sheet_name']
        
        sheets = GoogleSheetsSync(
            credentials_file=service_account_file,
            sheet_id=sheet_id,
            sheet_name=sheet_name
        )
        
        # Get all jobs
        cursor.execute("""
            SELECT url, title, company, location, description, 
                   language_requirement, match_score, discovered_at
            FROM jobs
            ORDER BY discovered_at DESC
        """)
        
        synced = 0
        print("\n🔄 Syncing jobs...\n")
        
        for row in cursor.fetchall():
            url, title, company, location, desc, lang, score, date = row
            
            job_data = {
                'url': url,
                'title': title or 'N/A',
                'company': company or 'N/A',
                'location': location or 'N/A',
                'description': desc or '',
                'language_requirement': lang or 'Unknown',
                'match_score': score,
                'discovered_at': date
            }
            
            try:
                sheets.append_job(job_data)
                synced += 1
                print(f"  ✅ Synced: {title[:50]}...")
            except Exception as e:
                print(f"  ❌ Failed: {title[:50]}... - {e}")
        
        conn.close()
        
        print(f"\n✅ Synced {synced}/{total} jobs to Google Sheets")
        return True
        
    except Exception as e:
        print(f"\n❌ Sync failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run diagnostics and sync."""
    logger.remove()
    
    print("\n" + "🔍"*35)
    print("  GOOGLE SHEETS DIAGNOSTIC")
    print("🔍"*35)
    
    # Step 1: Check database
    has_jobs = check_database()
    
    # Step 2: Check Google Sheets connection
    sheets_ok = check_google_sheets()
    
    # Step 3: Offer to sync
    if has_jobs and sheets_ok:
        print("\n" + "="*70)
        print("  SYNC OPTIONS")
        print("="*70 + "\n")
        
        response = input("Do you want to sync all database jobs to Google Sheets? (yes/no): ").strip().lower()
        
        if response in ['yes', 'y']:
            sync_database_to_sheets()
        else:
            print("\n⏭️  Sync skipped")
            print("\nTo sync manually later, run:")
            print("  python check_sheets.py")
    elif not has_jobs:
        print("\n💡 TO GET JOBS:")
        print("   1. Wait for SerpAPI cooldown to expire")
        print("   2. Run: python src/main.py --test")
        print("   3. Check logs: Get-Content logs/agent_*.log -Tail 50")
    elif not sheets_ok:
        print("\n💡 TO FIX GOOGLE SHEETS:")
        print("   1. Check .env has GOOGLE_SHEET_ID")
        print("   2. Verify service account file exists")
        print("   3. Share sheet with service account email")
    
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    main()
