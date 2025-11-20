# Getting Started with Job AI Agent

Welcome! This guide will help you get the Job AI Agent up and running in under 10 minutes.

## 📋 Prerequisites

- **Python 3.10+** installed on your system
- **SerpAPI account** (free tier: 100 searches/month, paid: 250+)
- **Google Cloud project** with Sheets API enabled (optional but recommended)
- **Windows PC** (or Linux) that can run 24/7

## 🚀 Quick Start (5 minutes)

### Step 1: Setup Environment

**Windows:**
```powershell
# Run the setup script
.\setup.ps1
```

**Linux/Mac:**
```bash
# Make script executable and run
chmod +x setup.sh
./setup.sh
```

This will:
- Create a virtual environment
- Install all dependencies
- Download Playwright browser
- Create configuration files

### Step 2: Configure Credentials

Edit the `.env` file with your credentials:

```bash
# Required
SERPAPI_KEY=your_serpapi_key_here

# Optional but recommended
GOOGLE_SHEET_ID=your_google_sheet_id_here
GOOGLE_SERVICE_ACCOUNT_FILE=config/service_account.json
```

#### Getting SerpAPI Key:
1. Sign up at https://serpapi.com/
2. Go to Dashboard → API Key
3. Copy your key

#### Getting Google Sheets Access:
1. Go to https://console.cloud.google.com/
2. Create a new project
3. Enable Google Sheets API
4. Create a Service Account
5. Download JSON key file → save as `config/service_account.json`
6. Create a Google Sheet and share it with the service account email
7. Copy the Sheet ID from the URL

### Step 3: Test Run

**Windows:**
```powershell
.venv\Scripts\activate
python src\main.py --test
```

**Linux:**
```bash
source .venv/bin/activate
python src/main.py --test
```

This will:
- Discover a few job URLs
- Scrape them
- Classify language requirements
- Store in database and Google Sheets
- Show statistics

Expected output:
```
=== Starting Discovery Cycle ===
Found 15 new URLs
=== Starting Processing Cycle ===
✓ Processed: Senior Python Developer [EnglishOnly]
✓ Processed: Software Engineer [GermanRequired]
...
```

### Step 4: Run Continuously

**Windows:**
```powershell
python src\main.py --continuous
```

**Linux:**
```bash
python src/main.py --continuous
```

The agent will now run 24/7:
- Discovery every 1 hour
- Processing every 5 minutes
- Auto-restart on errors

### Step 5: View Dashboard

Open your browser: **http://localhost:8080/dashboard**

You'll see:
- Jobs discovered and processed
- Language classification breakdown
- SerpAPI quota usage
- Real-time statistics

## 📊 Understanding the System

### Discovery Sources (Priority Order)

1. **RSS Feeds** - Fast, free, reliable
2. **Company Career Pages** - Direct from source
3. **Public APIs** - GitHub, StackOverflow, etc.
4. **SerpAPI** - Google search (throttled to 8/day)

### Language Classification

Jobs are classified as:
- **EnglishOnly** - No German required ✓
- **GermanRequired** - German skills needed ✗
- **Both** - Bilingual required
- **Unknown** - Can't determine

### SerpAPI Budget Management

- **250 requests/month** maximum
- **8 requests/day** average (250/30)
- **3 hour cooldown** between requests
- Adaptive: uses less if other sources succeed

## ⚙️ Configuration

Edit `config/config.json` to customize:

```json
{
  "discovery": {
    "target_companies": [
      "google.com",
      "microsoft.com",
      "your-target-company.com"
    ],
    "rss_feeds": [
      "https://stackoverflow.com/jobs/feed"
    ]
  },
  "classifier": {
    "similarity_threshold": 0.35
  },
  "scraping": {
    "politeness_delay_seconds": 2
  }
}
```

## 🔧 Common Tasks

### Add Target Companies

Edit `config/config.json`:
```json
"target_companies": [
  "zalando.com",
  "n26.com",
  "delivery-hero.com"
]
```

### Adjust SerpAPI Usage

Edit `.env`:
```
MAX_SERP_DAY=6    # Reduce to save quota
MAX_SERP_MONTH=250
```

### Export Jobs

```sql
# SQLite database at: data/jobs.db
sqlite3 data/jobs.db
SELECT title, company, language_requirement FROM jobs WHERE language_requirement='EnglishOnly';
```

Or check Google Sheets!

### View Logs

```bash
# Application logs
tail -f logs/agent_*.log

# Errors only
grep ERROR logs/agent_*.log
```

## 🎯 Install as Service (Run Forever)

**Windows (NSSM):**
```powershell
# See detailed guide
Get-Content deployment\WINDOWS_DEPLOYMENT.md
```

**Linux (systemd):**
```bash
# See detailed guide
cat deployment/LINUX_DEPLOYMENT.md
```

## 🐛 Troubleshooting

### "Import could not be resolved"
This is just VS Code linting. Dependencies will install when you run setup.

### SerpAPI quota exhausted
```bash
# Check usage
cat data/serp_usage.json

# Reduce daily limit
# Edit .env: MAX_SERP_DAY=5
```

### Scraping fails for certain sites
```bash
# Check saved HTML
ls data/raw_html/

# Add custom strategy
# Create: strategies/example.com.json
```

### Database locked error
```bash
# Only one instance should run at a time
# Kill existing process or wait
```

## 📈 Performance Tips

### Run Faster
- Increase `MAX_WORKERS` (default: 3)
- Reduce `politeness_delay_seconds`
- Disable Playwright for non-JS sites

### Use Less Resources
- Reduce `MAX_WORKERS` to 1-2
- Disable raw HTML saving
- Use regex classifier only (skip embeddings)

### Save SerpAPI Quota
- Focus on RSS feeds and company pages
- Reduce `MAX_SERP_DAY` to 5-6
- Use more specific search queries

## 🎓 Next Steps

1. ✅ Run test successfully
2. ✅ Verify jobs appear in Google Sheets
3. ✅ Adjust target companies
4. ✅ Install as service for 24/7 operation
5. ✅ Monitor via dashboard
6. ✅ Review "EnglishOnly" jobs daily
7. ✅ Apply to positions!

## 📚 Additional Resources

- `README.md` - Full system documentation
- `deployment/` - Production deployment guides
- `config/config.json` - All configuration options
- `src/` - Source code with docstrings

## 💡 Tips for Best Results

1. **Start conservative** - Run in test mode for a day
2. **Monitor quota** - Check SerpAPI usage daily
3. **Tune classifier** - Review "Unknown" jobs and add patterns
4. **Company pages first** - More reliable than search
5. **RSS feeds** - Update list with German job boards
6. **Be patient** - It takes time to build a good database

## 🆘 Need Help?

- Check logs: `logs/agent_*.log`
- View dashboard: `http://localhost:8080/dashboard`
- Test components individually (see `if __main__` blocks in source files)

---

**Ready to begin?** Run `./setup.ps1` (Windows) or `./setup.sh` (Linux) now!
