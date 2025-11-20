"""
Storage Layer - SQLite + Google Sheets Integration
Handles job data persistence, deduplication, and Google Sheets sync.
"""

import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import json

from loguru import logger
import gspread
from google.oauth2.service_account import Credentials


class JobDatabase:
    """SQLite database for job storage and indexing."""
    
    def __init__(self, db_path: str = "data/jobs.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self._init_db()
    
    def _init_db(self):
        """Initialize database with schema."""
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        
        cursor = self.conn.cursor()
        
        # Jobs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scrape_date TEXT NOT NULL,
                job_post_date TEXT,
                source_domain TEXT NOT NULL,
                job_url TEXT NOT NULL UNIQUE,
                job_id TEXT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT,
                remote TEXT,
                employment_type TEXT,
                description TEXT,
                requirements TEXT,
                language_requirement TEXT,
                language_evidence TEXT,
                skills_extracted TEXT,
                seniority TEXT,
                salary TEXT,
                content_hash TEXT NOT NULL,
                duplicate_of TEXT,
                embedding_vector TEXT,
                raw_html_path TEXT,
                notes TEXT,
                last_seen_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # URL queue table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS url_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL UNIQUE,
                domain TEXT NOT NULL,
                priority INTEGER DEFAULT 5,
                source TEXT,
                discovered_at TEXT DEFAULT CURRENT_TIMESTAMP,
                last_checked_at TEXT,
                fetch_attempts INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                error_message TEXT
            )
        """)
        
        # Scraping strategies table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scraping_strategies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                domain TEXT NOT NULL UNIQUE,
                strategy_type TEXT,
                selectors TEXT,
                validated BOOLEAN DEFAULT 0,
                success_count INTEGER DEFAULT 0,
                failure_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # SERP queries log
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS serp_queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                results_count INTEGER,
                urls_discovered INTEGER,
                executed_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_content_hash ON jobs(content_hash)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_job_url ON jobs(job_url)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_language ON jobs(language_requirement)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_queue_status ON url_queue(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_queue_priority ON url_queue(priority DESC)")
        
        self.conn.commit()
        logger.info("Database initialized successfully")
    
    def compute_content_hash(self, title: str, company: str, location: str, description: str) -> str:
        """Compute content hash for deduplication."""
        content = f"{title}|{company}|{location}|{description[:400]}"
        return hashlib.sha256(content.encode()).hexdigest()
    
    def insert_job(self, job_data: Dict) -> Optional[int]:
        """Insert a new job or update if exists. Returns job ID."""
        cursor = self.conn.cursor()
        
        # Compute content hash
        content_hash = self.compute_content_hash(
            job_data.get('title', ''),
            job_data.get('company', ''),
            job_data.get('location', ''),
            job_data.get('description', '')
        )
        
        # Check if duplicate exists
        cursor.execute("SELECT id, job_url FROM jobs WHERE content_hash = ?", (content_hash,))
        existing = cursor.fetchone()
        
        if existing:
            logger.debug(f"Duplicate found: {job_data.get('job_url')} -> {existing['job_url']}")
            job_data['duplicate_of'] = existing['job_url']
            # Update last_seen_at
            cursor.execute(
                "UPDATE jobs SET last_seen_at = ? WHERE id = ?",
                (datetime.now().isoformat(), existing['id'])
            )
            self.conn.commit()
            return None  # Don't insert duplicate
        
        # Insert new job
        try:
            cursor.execute("""
                INSERT INTO jobs (
                    scrape_date, job_post_date, source_domain, job_url, job_id,
                    title, company, location, remote, employment_type,
                    description, requirements, language_requirement, language_evidence,
                    skills_extracted, seniority, salary, content_hash, duplicate_of,
                    embedding_vector, raw_html_path, notes, last_seen_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job_data.get('scrape_date', datetime.now().isoformat()),
                job_data.get('job_post_date'),
                job_data.get('source_domain'),
                job_data.get('job_url'),
                job_data.get('job_id'),
                job_data.get('title'),
                job_data.get('company'),
                job_data.get('location'),
                job_data.get('remote'),
                job_data.get('employment_type'),
                job_data.get('description'),
                job_data.get('requirements'),
                job_data.get('language_requirement'),
                job_data.get('language_evidence'),
                job_data.get('skills_extracted'),
                job_data.get('seniority'),
                job_data.get('salary'),
                content_hash,
                job_data.get('duplicate_of'),
                job_data.get('embedding_vector'),
                job_data.get('raw_html_path'),
                job_data.get('notes'),
                datetime.now().isoformat()
            ))
            
            self.conn.commit()
            job_id = cursor.lastrowid
            logger.info(f"Inserted job #{job_id}: {job_data.get('title')} at {job_data.get('company')}")
            return job_id
            
        except sqlite3.IntegrityError as e:
            logger.warning(f"Job already exists: {job_data.get('job_url')}")
            return None
    
    def get_jobs(
        self,
        language_requirement: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """Get jobs with optional filtering."""
        cursor = self.conn.cursor()
        
        query = "SELECT * FROM jobs WHERE duplicate_of IS NULL"
        params = []
        
        if language_requirement:
            query += " AND language_requirement = ?"
            params.append(language_requirement)
        
        query += " ORDER BY scrape_date DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def add_to_queue(self, url: str, domain: str, priority: int = 5, source: str = "unknown") -> bool:
        """Add URL to scraping queue."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO url_queue (url, domain, priority, source)
                VALUES (?, ?, ?, ?)
            """, (url, domain, priority, source))
            self.conn.commit()
            logger.debug(f"Added to queue: {url} (priority={priority})")
            return True
        except sqlite3.IntegrityError:
            return False  # Already in queue
    
    def get_next_urls(self, limit: int = 10) -> List[Dict]:
        """Get next URLs from queue to process."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM url_queue
            WHERE status = 'pending' AND fetch_attempts < 3
            ORDER BY priority DESC, discovered_at ASC
            LIMIT ?
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]
    
    def update_queue_status(self, url: str, status: str, error_message: Optional[str] = None):
        """Update URL queue status."""
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE url_queue
            SET status = ?, last_checked_at = ?, fetch_attempts = fetch_attempts + 1,
                error_message = ?
            WHERE url = ?
        """, (status, datetime.now().isoformat(), error_message, url))
        self.conn.commit()
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()


class GoogleSheetsSync:
    """Google Sheets integration for job listings."""
    
    def __init__(self, credentials_file: str, sheet_id: str, sheet_name: str = "Job Listings"):
        self.sheet_id = sheet_id
        self.sheet_name = sheet_name
        self.credentials_file = Path(credentials_file)
        self.client = None
        self.worksheet = None
        self._init_client()
    
    def _init_client(self):
        """Initialize Google Sheets client."""
        try:
            if not self.credentials_file.exists():
                logger.error(f"Credentials file not found: {self.credentials_file}")
                return
            
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
            
            creds = Credentials.from_service_account_file(
                str(self.credentials_file),
                scopes=scopes
            )
            
            self.client = gspread.authorize(creds)
            spreadsheet = self.client.open_by_key(self.sheet_id)
            
            # Get or create worksheet
            try:
                self.worksheet = spreadsheet.worksheet(self.sheet_name)
            except gspread.WorksheetNotFound:
                self.worksheet = spreadsheet.add_worksheet(
                    title=self.sheet_name,
                    rows=1000,
                    cols=25
                )
                self._setup_headers()
            
            logger.info(f"Connected to Google Sheet: {self.sheet_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets client: {e}")
    
    def _setup_headers(self):
        """Setup column headers."""
        headers = [
            "Scrape Date", "Job Post Date", "Source Domain", "Job URL", "Job ID",
            "Title", "Company", "Location", "Remote", "Employment Type",
            "Description", "Requirements", "Language Requirement", "Language Evidence",
            "Skills Extracted", "Seniority", "Salary", "Duplicate Of",
            "Content Hash", "Notes"
        ]
        
        try:
            self.worksheet.update('A1:T1', [headers])
            logger.info("Headers set up in Google Sheet")
        except Exception as e:
            logger.error(f"Failed to set up headers: {e}")
    
    def append_job(self, job_data: Dict) -> bool:
        """Append a job to the sheet."""
        if not self.worksheet:
            logger.error("Google Sheets not initialized")
            return False
        
        try:
            row = [
                job_data.get('scrape_date', ''),
                job_data.get('job_post_date', ''),
                job_data.get('source_domain', ''),
                job_data.get('job_url', ''),
                job_data.get('job_id', ''),
                job_data.get('title', ''),
                job_data.get('company', ''),
                job_data.get('location', ''),
                job_data.get('remote', ''),
                job_data.get('employment_type', ''),
                job_data.get('description', '')[:2000],  # Truncate to 2000 chars
                job_data.get('requirements', '')[:1000],
                job_data.get('language_requirement', ''),
                job_data.get('language_evidence', ''),
                job_data.get('skills_extracted', ''),
                job_data.get('seniority', ''),
                job_data.get('salary', ''),
                job_data.get('duplicate_of', ''),
                job_data.get('content_hash', '')[:16],  # Short hash
                job_data.get('notes', '')
            ]
            
            self.worksheet.append_row(row, value_input_option='RAW')
            logger.info(f"Appended to Google Sheets: {job_data.get('title')}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to append to Google Sheets: {e}")
            return False
    
    def batch_append_jobs(self, jobs: List[Dict]) -> int:
        """Append multiple jobs at once."""
        if not self.worksheet or not jobs:
            return 0
        
        rows = []
        for job_data in jobs:
            row = [
                job_data.get('scrape_date', ''),
                job_data.get('job_post_date', ''),
                job_data.get('source_domain', ''),
                job_data.get('job_url', ''),
                job_data.get('job_id', ''),
                job_data.get('title', ''),
                job_data.get('company', ''),
                job_data.get('location', ''),
                job_data.get('remote', ''),
                job_data.get('employment_type', ''),
                job_data.get('description', '')[:2000],
                job_data.get('requirements', '')[:1000],
                job_data.get('language_requirement', ''),
                job_data.get('language_evidence', ''),
                job_data.get('skills_extracted', ''),
                job_data.get('seniority', ''),
                job_data.get('salary', ''),
                job_data.get('duplicate_of', ''),
                job_data.get('content_hash', '')[:16],
                job_data.get('notes', '')
            ]
            rows.append(row)
        
        try:
            self.worksheet.append_rows(rows, value_input_option='RAW')
            logger.info(f"Batch appended {len(rows)} jobs to Google Sheets")
            return len(rows)
        except Exception as e:
            logger.error(f"Failed to batch append: {e}")
            return 0


if __name__ == "__main__":
    # Test the storage layer
    logger.add("logs/storage.log", rotation="1 day")
    
    db = JobDatabase()
    
    # Test job insertion
    test_job = {
        'scrape_date': datetime.now().isoformat(),
        'source_domain': 'google.com',
        'job_url': 'https://careers.google.com/jobs/12345',
        'title': 'Senior Python Developer',
        'company': 'Google',
        'location': 'Munich, Germany',
        'description': 'We are looking for a senior Python developer...',
        'language_requirement': 'EnglishOnly',
        'language_evidence': 'English proficiency required'
    }
    
    job_id = db.insert_job(test_job)
    print(f"Inserted job ID: {job_id}")
    
    # Test duplicate detection
    job_id2 = db.insert_job(test_job)
    print(f"Duplicate insert result: {job_id2}")
    
    db.close()
