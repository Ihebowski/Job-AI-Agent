# Job AI Agent - Architecture & Design Document

## System Overview

The Job AI Agent is an autonomous system that continuously discovers, scrapes, classifies, and stores job postings from across the web, with a focus on identifying English-only positions in Germany.

## Core Principles

### 1. Resource Efficiency
- **SerpAPI Budget**: 250 requests/month spread evenly (8/day average)
- **Adaptive Discovery**: Prioritize free sources (RSS, company pages) over paid (SerpAPI)
- **Smart Throttling**: 3-hour cooldown between SerpAPI requests

### 2. Robust Operation
- **24/7 Uptime**: Designed to run continuously on a single PC
- **Error Recovery**: Exponential backoff, automatic retry, graceful degradation
- **State Persistence**: SQLite for queue/cache, JSON for usage tracking

### 3. Intelligent Classification
- **Hybrid AI**: Regex (fast) → Embeddings (accurate) → LLM (fallback)
- **Explainable**: Every classification includes evidence
- **Tunable**: Thresholds and templates configurable

### 4. Data Quality
- **Deduplication**: Content hash + embedding similarity
- **Validation**: Required fields checked before storage
- **Audit Trail**: Raw HTML saved, full logs maintained

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         ORCHESTRATOR                            │
│                          (main.py)                              │
│  ┌────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │  Scheduler │  │  Worker Pool │  │  Queue Manager       │   │
│  │  (APScheduler) (ThreadPool)   │  (SQLite + in-memory) │   │
│  └────────────┘  └──────────────┘  └──────────────────────┘   │
└───────┬─────────────────┬─────────────────┬────────────────────┘
        │                 │                 │
        │                 │                 │
┌───────▼────────┐ ┌──────▼──────┐ ┌───────▼────────┐
│   DISCOVERY    │ │   SCRAPER   │ │  CLASSIFIER    │
│  (discovery.py)│ │ (scraper.py)│ │(classifier.py) │
│                │ │             │ │                │
│ • RSS Feeds    │ │ • Requests  │ │ • Regex        │
│ • Company Pg   │ │ • Playwright│ │ • Embeddings   │
│ • APIs         │ │ • Strategies│ │ • LLM Fallback │
│ • SerpAPI ⚡    │ │ • Robots.txt│ │ • Evidence     │
└───────┬────────┘ └──────┬──────┘ └───────┬────────┘
        │                 │                 │
        │    ┌────────────▼─────────────────▼────────┐
        │    │         SERP MANAGER                   │
        │    │      (serp_manager.py)                 │
        │    │   • Daily/Monthly Tracking             │
        │    │   • Cooldown Management                │
        │    │   • Adaptive Allocation                │
        │    └────────────────────────────────────────┘
        │
        │
┌───────▼─────────────────────────────────────────────┐
│              STORAGE LAYER                          │
│             (storage.py)                            │
│  ┌──────────────┐          ┌──────────────────┐    │
│  │   SQLite     │          │ Google Sheets    │    │
│  │              │          │                  │    │
│  │ • Jobs       │   sync   │ • Job Listings   │    │
│  │ • Queue      │  ───────>│ • Human Review   │    │
│  │ • Strategies │          │ • Collaboration  │    │
│  │ • Logs       │          │                  │    │
│  └──────────────┘          └──────────────────┘    │
└─────────────────────────────────────────────────────┘
        │
        │
┌───────▼─────────────────────────────────────────────┐
│           MONITORING & ALERTING                     │
│            (monitoring.py)                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────┐  │
│  │   Dashboard  │  │   Telegram   │  │  Email   │  │
│  │  (Flask Web) │  │    Alerts    │  │  Alerts  │  │
│  └──────────────┘  └──────────────┘  └──────────┘  │
└─────────────────────────────────────────────────────┘
```

## Data Flow

### Discovery Phase
1. **Scheduler** triggers discovery at configured interval (default: 1 hour)
2. **Discovery** layer polls all sources in priority order:
   - Priority 1: RSS feeds, company career pages
   - Priority 2: Public APIs (GitHub Jobs, etc.)
   - Priority 3: SerpAPI (if quota available)
3. Discovered URLs added to **Queue** with priority
4. **SerpManager** updates usage counters

### Processing Phase
1. **Scheduler** triggers processing every 5 minutes
2. **Orchestrator** fetches next batch from queue (10 URLs)
3. **Worker Pool** processes URLs in parallel (3 workers):
   - **Scraper** fetches HTML (requests → Playwright fallback)
   - **Classifier** analyzes description for language requirements
   - **Storage** deduplicates and saves to SQLite + Google Sheets
4. Queue status updated (completed/failed/duplicate)

### Continuous Operation
- Main loop checks time-based triggers every 60 seconds
- Statistics printed every 10 successful scrapes
- Health monitor checks conditions and sends alerts
- Graceful shutdown on Ctrl+C

## Component Details

### SerpAPI Manager
**Purpose**: Enforce 250 requests/month limit

**Key Features**:
- Daily counter (max 8/day)
- Monthly counter (max 250/month)
- 3-hour cooldown between requests
- Automatic reset at day/month boundaries
- Persistent state in `data/serp_usage.json`

**Adaptive Behavior**:
```python
if rss_feeds_successful:
    reduce_serp_usage_today()
if critical_search_needed and quota_available:
    burst_mode()
```

### Discovery Layer
**Sources Implemented**:

1. **RSS Feeds** (Free, Fast)
   - StackOverflow Jobs Feed
   - Custom feeds from target companies
   - Parsed with `feedparser`

2. **Company Pages** (Free, Accurate)
   - Direct scraping of `/careers` pages
   - Heuristic link extraction for job postings
   - Respects robots.txt

3. **APIs** (Free/Rate-limited)
   - GitHub Jobs API
   - StackOverflow API
   - Lever/Greenhouse (if company uses them)

4. **SerpAPI** (Paid, Throttled)
   - Targeted queries: "Python jobs Germany English"
   - Only used when other sources exhausted
   - Results cached for 24 hours

### Scraper
**Adaptive Strategy System**:

Each domain can have a custom strategy stored in `strategies/{domain}.json`:
```json
{
  "type": "custom",
  "use_playwright": true,
  "selectors": {
    "title": [".job-title", "h1"],
    "description": [".description", "article"]
  }
}
```

**Fallback Chain**:
1. Try requests library (fast, low resource)
2. If fails or JS detected → Playwright (slower, accurate)
3. If extraction fails → Save HTML for manual strategy creation
4. If robots.txt forbids → Skip

**Politeness**:
- 2-second delay between requests to same domain
- User-Agent rotation (configurable)
- Honors robots.txt by default

### Language Classifier

**Three-tier Classification**:

#### Tier 1: Regex (Fast Path)
- Pattern matching for obvious cases
- English: "fluent English", "English required"
- German: "Deutschkenntnisse", "fließendes Deutsch"
- Confidence: 1.0
- Speed: ~1ms per job

#### Tier 2: Embeddings (Primary)
- Model: `paraphrase-multilingual-MiniLM-L12-v2`
- Precomputed template embeddings for each category
- Cosine similarity threshold: 0.35 (tunable)
- Confidence: 0.35-1.0
- Speed: ~50ms per job (CPU), ~5ms (GPU)

#### Tier 3: LLM (Fallback)
- For cases where similarity < 0.25 (very ambiguous)
- Can use local llama.cpp or OpenAI API
- Prompt: "Classify language requirement: [description]"
- Confidence: 0.8
- Speed: ~500ms (local), ~1000ms (API)

**Output Format**:
```python
{
  'label': 'EnglishOnly',
  'confidence': 0.87,
  'evidence': 'embedding (0.87): English proficiency required',
  'method': 'embedding'
}
```

### Storage Layer

**SQLite Schema**:

```sql
-- Main jobs table
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY,
    job_url TEXT UNIQUE,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    description TEXT,
    language_requirement TEXT,
    language_evidence TEXT,
    content_hash TEXT,  -- For deduplication
    duplicate_of TEXT,  -- Link to original if duplicate
    embedding_vector TEXT,  -- Serialized vector for similarity
    last_seen_at TEXT,
    created_at TEXT,
    updated_at TEXT
);

-- URL processing queue
CREATE TABLE url_queue (
    id INTEGER PRIMARY KEY,
    url TEXT UNIQUE,
    priority INTEGER,
    status TEXT,  -- pending/processing/completed/failed
    fetch_attempts INTEGER,
    last_checked_at TEXT
);

-- Scraping strategies
CREATE TABLE scraping_strategies (
    domain TEXT PRIMARY KEY,
    selectors TEXT,  -- JSON
    validated BOOLEAN,
    success_count INTEGER,
    failure_count INTEGER
);
```

**Deduplication Strategy**:
1. **Content Hash**: SHA256(title + company + location + desc[:400])
2. **Embedding Similarity**: Cosine > 0.92 + fuzzy title match > 85%
3. **URL Exact Match**: Same URL seen before

**Google Sheets Integration**:
- Service account authentication
- Batch append for efficiency
- One row per job (no duplicates)
- Columns match database schema
- Updates human-readable

### Monitoring

**Web Dashboard** (`http://localhost:8080/dashboard`):
- Real-time statistics
- SerpAPI quota meters (visual progress bars)
- Language classification breakdown
- Error rate tracking
- Auto-refresh every 60 seconds

**Health Endpoints**:
- `/health` - JSON status
- `/stats` - Current statistics
- `/serp` - SerpAPI quota details

**Alerting** (optional):
- **Telegram**: Quota low, high error rate, English job matches
- **Email**: Critical errors, daily summaries

## Configuration

### Environment Variables (`.env`)
```bash
# Required
SERPAPI_KEY=your_key
MAX_SERP_MONTH=250
MAX_SERP_DAY=8
SERP_DELAY_HOURS=3

# Optional
GOOGLE_SHEET_ID=sheet_id
TELEGRAM_BOT_TOKEN=token
MAX_WORKERS=3
LOG_LEVEL=INFO
```

### Main Config (`config/config.json`)
```json
{
  "discovery": {
    "target_companies": [...],
    "rss_feeds": [...],
    "sources": {
      "company_pages": {"enabled": true, "priority": 1},
      "serpapi": {"enabled": true, "priority": 3}
    }
  },
  "classifier": {
    "similarity_threshold": 0.35,
    "use_regex_fast_path": true,
    "use_llm_fallback": true
  },
  "scraping": {
    "timeout_seconds": 30,
    "politeness_delay_seconds": 2,
    "respect_robots_txt": true
  }
}
```

## Performance Characteristics

### Resource Usage (Typical)
- **CPU**: 5-15% (3 workers, CPU inference)
- **Memory**: 500MB-1.5GB (with embeddings loaded)
- **Disk**: ~100MB/day (raw HTML + logs)
- **Network**: ~10-50 requests/hour

### Throughput
- **Discovery**: 50-200 URLs/hour (source dependent)
- **Scraping**: 10-30 jobs/hour (politeness delays)
- **Classification**: 100+ jobs/minute (if batched)

### Scalability Limits
- **Single PC**: 1000-2000 jobs/day sustainable
- **Bottleneck**: SerpAPI quota (with workarounds: 5000+/day)
- **Storage**: SQLite handles 100K+ jobs without issues

## Error Handling

### Retry Strategy
```python
# Exponential backoff
delays = [5, 15, 45, 135]  # seconds
max_attempts = 4

for attempt in range(max_attempts):
    try:
        result = scrape(url)
        break
    except Exception as e:
        if attempt < max_attempts - 1:
            sleep(delays[attempt])
```

### Failure Modes
1. **Network Error**: Retry with backoff
2. **Timeout**: Switch to Playwright
3. **Parse Error**: Save HTML, mark for manual review
4. **Rate Limit**: Back off for 1 hour
5. **Quota Exhausted**: Skip SerpAPI, continue with other sources

### Recovery
- Queue status persists across restarts
- Partially processed batches resume
- Usage counters survive crashes

## Security & Compliance

### Responsible Scraping
- ✅ Respect robots.txt
- ✅ Politeness delays (2s default)
- ✅ User-Agent identification
- ✅ Rate limiting per domain
- ❌ Don't scrape personal data
- ❌ Don't overwhelm servers

### Data Privacy
- No PII collected (job postings are public)
- Service account keys stored securely
- Credentials never logged
- Option to disable raw HTML storage

### Legal Considerations
- Job postings typically public information
- Fair use for personal job searching
- Terms of Service respected (partner APIs preferred)
- GDPR compliant (no personal data processing)

## Future Enhancements

### Phase 2
- [ ] AI-powered auto-apply (with review)
- [ ] Salary range extraction and analysis
- [ ] Skills matching with user profile
- [ ] Email digests (daily/weekly)
- [ ] Machine learning for quality scoring

### Phase 3
- [ ] Multi-user support
- [ ] Cloud deployment (AWS/Azure)
- [ ] Mobile app for job review
- [ ] Integration with job trackers (Notion, Trello)
- [ ] Advanced analytics dashboard

## Maintenance

### Daily
- Check SerpAPI quota usage
- Review "Unknown" language classifications
- Monitor error rate

### Weekly
- Review and label edge cases for classifier
- Update target company list
- Check for new RSS feeds
- Backup database

### Monthly
- Analyze SerpAPI usage patterns
- Tune discovery intervals
- Update scraping strategies for changed sites
- Clean old raw HTML files

## Troubleshooting Guide

See `GETTING_STARTED.md` for common issues and solutions.

---

**Version**: 1.0  
**Last Updated**: 2025-11-19  
**Maintainer**: Job AI Agent Project
