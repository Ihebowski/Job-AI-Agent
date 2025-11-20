# Job AI Agent - Autonomous Job Hunter

A resilient Python agent that continuously discovers job pages across the web, scrapes them, semantically classifies language requirements (English-only vs German), deduplicates, enriches, and appends results to Google Sheets.

## Features

- **🧠 AI-Powered CV Analysis**: Detailed CV breakdown with career trajectory analysis
- **🎯 Adaptive Job Search**: TinyLlama generates intelligent, contextual search queries
- **🔍 Intelligent Discovery**: RSS feeds, company career pages, APIs, and SerpAPI (throttled)
- **📊 Smart Language Classification**: Regex + Embedding-based + LLM fallback
- **🌐 Robust Scraping**: Adaptive strategies with Playwright fallback for JS sites
- **💰 SerpAPI Budget Management**: 250 requests/month, evenly distributed
- **✨ Deduplication**: Content hash + embedding similarity
- **⚙️ 24/7 Operation**: Queue-based worker system for continuous operation
- **📋 Google Sheets Integration**: Automated job listing updates
- **🔔 Monitoring & Alerts**: Health checks, Telegram/Email notifications

### ✨ New: Adaptive Search with TinyLlama

The CV parser now uses **TinyLlama AI** to generate intelligent job search queries based on your complete profile:

- Analyzes your skills, experience, career level, and preferences
- Generates 15-20 contextual, market-aware search queries
- Considers skill combinations and industry trends
- Balances broad reach with targeted specificity

**Example:** Instead of basic "Python developer jobs Germany", get queries like:
- "Senior Python Backend Engineer Django REST API Berlin English"
- "Cloud Architecture Python AWS Kubernetes remote Germany"
- "Full Stack Python React Developer startup Munich"

👉 **See:** [CV Adaptive Search Documentation](docs/CV_ADAPTIVE_SEARCH.md)

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Orchestrator (main.py)                    │
│                  Scheduler + Queue Manager                   │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼────────┐ ┌───▼─────────┐ ┌──▼──────────┐
│   Discovery    │ │   Scraper   │ │  Classifier │
│   Layer        │ │   Workers   │ │  & Enricher │
│ (RSS/API/SERP) │ │ (HTTP/Play) │ │  (AI/NLP)   │
└────────┬───────┘ └──────┬──────┘ └──────┬──────┘
         │                │               │
         └────────────────┼───────────────┘
                          │
         ┌────────────────▼────────────────┐
         │     Storage & Deduplication     │
         │   SQLite + Google Sheets        │
         └─────────────────────────────────┘
```

## Quick Start

### 1. Setup Environment

```powershell
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### 2. Configure

```powershell
# Copy environment template
copy .env.example .env

# Edit .env with your credentials
# - SERPAPI_KEY
# - GOOGLE_SHEET_ID
# - Add config/service_account.json for Google Sheets
```

### 3. Setup AI (TinyLlama for Adaptive Search)

```powershell
# Install Ollama (if not already installed)
# Download from: https://ollama.ai
# Or: winget install Ollama.Ollama

# Pull TinyLlama model
ollama pull tinyllama

# Start Ollama server (in separate terminal)
ollama serve

# Test the CV adaptive search
python test_cv_adaptive_search.py
```

### 4. Run

```powershell
# Test mode (single run)
python src/main.py --test

# Production mode (continuous)
python src/main.py

# With dashboard
python src/main.py --dashboard
```

## Configuration

### SerpAPI Budget
- **Monthly limit**: 250 requests
- **Daily average**: 8 requests
- **Cooldown**: 3 hours between requests
- Adaptive allocation based on discovery success

### Discovery Sources (Priority Order)
1. Company career pages (24h interval)
2. RSS/Atom feeds (6h interval)
3. Public APIs (12h interval)
4. SerpAPI web search (fallback only)

### Language Classification
- **Fast path**: Regex patterns for obvious cases
- **Primary**: Multilingual sentence embeddings (0.35 threshold)
- **Fallback**: Local LLM for ambiguous cases

## Project Structure

```
job-ai-agent/
├── src/
│   ├── main.py              # Orchestrator & queue manager
│   ├── serp_manager.py      # SerpAPI quota & throttling
│   ├── classifier.py        # Language classification AI
│   ├── scraper.py           # Adaptive web scraping
│   ├── discovery.py         # Multi-source job discovery
│   ├── storage.py           # SQLite + Google Sheets
│   ├── enricher.py          # Skills & seniority extraction
│   ├── deduper.py           # Duplicate detection
│   ├── notifier.py          # Alerts & notifications
│   └── monitoring.py        # Health checks & dashboard
├── data/
│   ├── jobs.db              # SQLite database
│   ├── serp_usage.json      # SerpAPI usage tracking
│   └── raw_html/            # Archived HTML snapshots
├── strategies/              # Per-domain scraping strategies
├── logs/                    # Rotation logs
├── config/
│   ├── config.json          # Main configuration
│   └── service_account.json # Google credentials (not in git)
└── tests/                   # Unit & integration tests
```

## Deployment

### Windows (NSSM)
```powershell
# Install NSSM
# Download from https://nssm.cc/

# Create service
nssm install JobAIAgent "C:\Path\To\.venv\Scripts\python.exe" "C:\Path\To\src\main.py"
nssm set JobAIAgent AppDirectory "C:\Path\To\Job-AI-Agent"
nssm start JobAIAgent
```

### Linux (systemd)
```bash
# Create service file
sudo nano /etc/systemd/system/job-ai-agent.service

# Enable and start
sudo systemctl enable job-ai-agent
sudo systemctl start job-ai-agent
```

## Monitoring

- **Web Dashboard**: `http://localhost:8080/dashboard`
- **Health Check**: `http://localhost:8080/health`
- **Logs**: `logs/agent.log` (rotating, 30-day retention)

## Google Sheets Schema

Columns:
- scrape_date, job_post_date, source_domain, job_url
- job_id, title, company, location, remote
- employment_type, description, requirements
- language_requirement, language_evidence
- skills_extracted, seniority, salary
- duplicate_of, content_hash, notes

## Legal & Ethics

- Respects `robots.txt` and site Terms of Service
- Throttles requests (2s delay between same-domain requests)
- No personal data harvesting
- Manual review for auto-apply features

## Testing

```powershell
# Run unit tests
pytest tests/

# Test classifier accuracy
pytest tests/test_classifier.py -v

# Integration test
python src/main.py --test --domains=google.com
```

## Troubleshooting

### SerpAPI quota exhausted
Check `data/serp_usage.json` and adjust `MAX_SERP_DAY` in `.env`

### Scraper failing
Review `logs/agent.log` and check `data/raw_html/` for saved snapshots

### Classifier uncertain
Review jobs with `language_requirement=Unknown` and add patterns to `config.json`

## License

MIT License - See LICENSE file for details

## Support

For issues and questions, check the logs first, then review the configuration.
