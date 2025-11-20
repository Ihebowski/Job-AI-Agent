# Job AI Agent - Complete Project Structure

```
Job-AI-Agent/
│
├── 📄 START_HERE.md              ⭐ BEGIN HERE - Quick start guide
├── 📄 GETTING_STARTED.md         Complete setup instructions
├── 📄 QUICK_REFERENCE.md         Daily commands & troubleshooting
├── 📄 ARCHITECTURE.md            System design & internals
├── 📄 README.md                  Project overview
├── 📄 LICENSE                    MIT License
│
├── ⚙️  Configuration Files
│   ├── .env.example              Template for credentials
│   ├── .env                      Your credentials (create from .example)
│   ├── requirements.txt          Python dependencies
│   ├── .gitignore                Git ignore rules
│   └── config/
│       ├── config.json           Main configuration
│       └── service_account.json  Google Sheets credentials (you add)
│
├── 🚀 Setup Scripts
│   ├── setup.ps1                 Windows setup automation
│   ├── setup.sh                  Linux setup automation
│   └── test_components.py        Test individual components
│
├── 💻 Source Code (src/)
│   ├── main.py                   🎯 Main orchestrator & entry point
│   ├── serp_manager.py           SerpAPI quota management
│   ├── discovery.py              Multi-source job discovery
│   ├── scraper.py                Adaptive web scraper
│   ├── classifier.py             AI language classifier
│   ├── storage.py                SQLite + Google Sheets
│   └── monitoring.py             Dashboard & alerts
│
├── 📦 Data (data/)
│   ├── jobs.db                   SQLite database (auto-created)
│   ├── serp_usage.json           SerpAPI quota tracking (auto-created)
│   └── raw_html/                 Saved HTML snapshots (auto-created)
│
├── 🗂️  Strategies (strategies/)
│   └── example.com.json          Per-domain scraping rules
│
├── 📋 Logs (logs/)
│   └── agent_*.log               Application logs (auto-created)
│
├── 🧪 Tests (tests/)
│   └── (unit tests - optional)
│
└── 🚢 Deployment (deployment/)
    ├── job-ai-agent.service      Linux systemd service file
    ├── LINUX_DEPLOYMENT.md       Linux deployment guide
    └── WINDOWS_DEPLOYMENT.md     Windows (NSSM) deployment guide
```

## 📚 Documentation Hierarchy

### Start Here
1. **START_HERE.md** - Your first stop
2. **GETTING_STARTED.md** - Complete setup walkthrough
3. Run test: `python src\main.py --test`

### Daily Use
- **QUICK_REFERENCE.md** - Commands & quick fixes
- Dashboard: `http://localhost:8080/dashboard`
- Logs: `logs/agent_*.log`

### Deep Dive
- **ARCHITECTURE.md** - How it all works
- **README.md** - Feature overview
- Source code with detailed docstrings

### Deployment
- **deployment/WINDOWS_DEPLOYMENT.md** - Windows service
- **deployment/LINUX_DEPLOYMENT.md** - Linux systemd

## 🎯 Key Files by Purpose

### Configuration
| File | Purpose |
|------|---------|
| `.env` | API keys, limits, credentials |
| `config/config.json` | Target companies, thresholds, sources |
| `strategies/*.json` | Custom scraping rules per domain |

### Core Logic
| File | Purpose |
|------|---------|
| `main.py` | Orchestrator, scheduler, workers |
| `discovery.py` | Find job URLs from multiple sources |
| `scraper.py` | Extract job details from pages |
| `classifier.py` | Determine language requirements |
| `storage.py` | Save to database & Google Sheets |

### Management
| File | Purpose |
|------|---------|
| `serp_manager.py` | Track & enforce SerpAPI quota |
| `monitoring.py` | Dashboard, health checks, alerts |

### Data
| File | Purpose |
|------|---------|
| `data/jobs.db` | All discovered jobs (SQLite) |
| `data/serp_usage.json` | Daily/monthly quota tracking |
| `data/raw_html/` | Saved HTML for debugging |

## 🔄 Typical Workflow

```
1. Setup
   └─> run setup.ps1
   └─> edit .env
   └─> add service_account.json

2. Test
   └─> python test_components.py
   └─> python src\main.py --test
   └─> check Google Sheets

3. Run
   └─> python src\main.py --continuous
   └─> open dashboard (localhost:8080)
   └─> monitor logs

4. Deploy (Optional)
   └─> install as Windows/Linux service
   └─> runs 24/7 automatically
   └─> check dashboard daily

5. Maintain
   └─> review English-only jobs daily
   └─> tune config weekly
   └─> backup database monthly
```

## 📊 Data Flow

```
Discovery Sources → URL Queue → Scraper → Classifier → Storage
     ↓                  ↓            ↓          ↓          ↓
[RSS/Company/     [SQLite      [HTTP/    [AI        [SQLite +
 API/SerpAPI]      queue]       Playwright] Hybrid]    Sheets]
```

## 🎨 Component Dependencies

```
main.py
  ├─ requires: serp_manager, discovery, scraper, classifier, storage
  └─ optional: monitoring

discovery.py
  ├─ requires: serp_manager
  └─ uses: requests, feedparser, beautifulsoup

scraper.py
  ├─ uses: requests, playwright, beautifulsoup
  └─ stores: strategies/*.json

classifier.py
  ├─ uses: sentence-transformers, sklearn
  └─ config: config.json

storage.py
  ├─ uses: sqlite3, gspread
  └─ creates: data/jobs.db

monitoring.py
  ├─ uses: flask
  └─ optional: telegram
```

## 🚀 Quick Commands Reference

```bash
# Setup
.\setup.ps1                    # Windows
./setup.sh                     # Linux

# Test
python test_components.py      # Test all components
python src\main.py --test      # Single run

# Run
python src\main.py --continuous               # 24/7 mode
python src\main.py --continuous \
  --discovery-interval=7200 \
  --processing-interval=300                   # Custom intervals

# Monitor
http://localhost:8080/dashboard               # Web UI
tail -f logs/agent_*.log                      # Logs

# Database
sqlite3 data/jobs.db                          # SQL queries
```

## 📈 Expected File Sizes

| File/Folder | Initial | After 1 Week | After 1 Month |
|-------------|---------|--------------|---------------|
| `data/jobs.db` | 20 KB | 500 KB | 2-5 MB |
| `logs/` | 0 | 10 MB | 50 MB |
| `data/raw_html/` | 0 | 100 MB | 500 MB |
| Total | <1 MB | ~110 MB | ~550 MB |

## 🎓 Learning the Codebase

### Beginner
1. Read `main.py` - understand orchestration
2. Read `serp_manager.py` - quota management
3. Run test mode and watch logs

### Intermediate
1. Examine `discovery.py` - multi-source strategy
2. Study `classifier.py` - AI pipeline
3. Understand `storage.py` - persistence

### Advanced
1. Customize `scraper.py` - add new strategies
2. Enhance `classifier.py` - improve accuracy
3. Extend `monitoring.py` - add metrics

## 🔧 Customization Points

### Easy (No code)
- Add companies: `config/config.json`
- Adjust limits: `.env`
- Add RSS feeds: `config/config.json`

### Medium (JSON)
- Scraping strategy: `strategies/domain.json`
- Classifier templates: `config/config.json`

### Advanced (Python)
- New discovery source: `discovery.py`
- Custom enrichment: Add new module
- Advanced classification: `classifier.py`

## 📦 Dependencies Summary

**Core**: requests, beautifulsoup4, sqlite3 (built-in)  
**Scraping**: playwright, lxml  
**AI/ML**: sentence-transformers, torch  
**Storage**: gspread, google-auth  
**Utilities**: loguru, python-dotenv, feedparser  
**Monitoring**: flask  
**Optional**: telegram (alerts)

## 🎯 Next Actions

1. ✅ Read `START_HERE.md`
2. ✅ Run `setup.ps1` or `setup.sh`
3. ✅ Configure `.env`
4. ✅ Test: `python src\main.py --test`
5. ✅ Run: `python src\main.py --continuous`
6. ✅ Monitor: `http://localhost:8080/dashboard`
7. ✅ Deploy as service (see deployment/)

---

**You have everything you need to start!** 🚀

Navigate to `START_HERE.md` for your first steps.
