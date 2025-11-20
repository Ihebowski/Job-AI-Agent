# Quick Reference - Job AI Agent

## 🚀 Common Commands

### Setup
```powershell
# Windows
.\setup.ps1

# Linux
./setup.sh
```

### Run
```powershell
# Test (single cycle)
python src\main.py --test

# Continuous (24/7)
python src\main.py --continuous

# Custom intervals
python src\main.py --continuous --discovery-interval=7200 --processing-interval=600
```

### Monitor
```
Dashboard:  http://localhost:8080/dashboard
Health:     http://localhost:8080/health
Stats:      http://localhost:8080/stats
Logs:       tail -f logs/agent_*.log
```

## ⚙️ Configuration Quick Edits

### Reduce SerpAPI usage
Edit `.env`:
```
MAX_SERP_DAY=5
```

### Add target companies
Edit `config/config.json`:
```json
"target_companies": [
  "yourcompany.com",
  "another.com"
]
```

### Adjust classification threshold
Edit `config/config.json`:
```json
"classifier": {
  "similarity_threshold": 0.40  // Higher = stricter
}
```

### Increase workers (faster processing)
Edit `.env`:
```
MAX_WORKERS=5
```

## 📊 Database Queries

```bash
# Open database
sqlite3 data/jobs.db

# Count jobs by language
SELECT language_requirement, COUNT(*) FROM jobs GROUP BY language_requirement;

# List English-only jobs
SELECT title, company, job_url FROM jobs WHERE language_requirement='EnglishOnly';

# Recent jobs
SELECT title, company, scrape_date FROM jobs ORDER BY scrape_date DESC LIMIT 20;

# Exit
.exit
```

## 🐛 Troubleshooting Quick Fixes

### SerpAPI quota exhausted
```bash
# Check usage
cat data/serp_usage.json

# Reset (if new month)
echo '{"month":0,"day":0,"last_day":"","last_request":0,"last_reset_month":""}' > data/serp_usage.json
```

### Clear queue and retry
```bash
sqlite3 data/jobs.db "UPDATE url_queue SET status='pending', fetch_attempts=0 WHERE status='failed';"
```

### View only errors in logs
```bash
grep ERROR logs/agent_*.log | tail -50
```

### Test single component
```bash
python src/serp_manager.py
python src/classifier.py
python src/scraper.py
```

## 📁 Important Files

| File | Purpose |
|------|---------|
| `.env` | Credentials and limits |
| `config/config.json` | Main configuration |
| `data/jobs.db` | SQLite database |
| `data/serp_usage.json` | SerpAPI quota tracking |
| `logs/agent_*.log` | Application logs |
| `strategies/*.json` | Per-domain scraping rules |

## 🎯 Workflow

### Daily
1. Check dashboard quota
2. Review English-only jobs
3. Apply to positions

### Weekly  
1. Add new target companies
2. Check "Unknown" jobs
3. Update RSS feeds

### Monthly
1. Review SerpAPI usage
2. Tune classifier
3. Backup database

## 🔧 Service Management

### Windows (NSSM)
```powershell
nssm start JobAIAgent
nssm stop JobAIAgent
nssm restart JobAIAgent
nssm status JobAIAgent
```

### Linux (systemd)
```bash
sudo systemctl start job-ai-agent
sudo systemctl stop job-ai-agent
sudo systemctl restart job-ai-agent
sudo systemctl status job-ai-agent
```

## 📈 Performance Tuning

### Faster (more resources)
```
MAX_WORKERS=5
politeness_delay_seconds: 1
```

### Slower (less resources)
```
MAX_WORKERS=1
politeness_delay_seconds: 5
```

### Save SerpAPI quota
```
MAX_SERP_DAY=5
"serpapi": {"enabled": false}
```

## 💡 Pro Tips

1. **Start conservative**: Run test mode for a day first
2. **Company pages > Search**: More reliable, free
3. **Monitor quota daily**: Avoid exhaustion mid-month
4. **Review Unknown jobs**: Improve classifier accuracy
5. **Backup weekly**: `cp data/jobs.db backups/jobs_$(date +%F).db`

## 🆘 Emergency Commands

### Stop everything
```powershell
# Windows
taskkill /F /IM python.exe

# Linux
pkill -f "python.*main.py"
```

### Reset and restart
```bash
# Stop service
# Delete data/serp_usage.json if needed
# Clear failed URLs: sqlite3 data/jobs.db "DELETE FROM url_queue WHERE status='failed';"
# Restart service
```

### Check what's running
```powershell
# Windows
Get-Process python

# Linux
ps aux | grep python
```

## 📞 Need Help?

1. Check `GETTING_STARTED.md`
2. Review `ARCHITECTURE.md`
3. Check logs: `logs/agent_*.log`
4. View dashboard: `localhost:8080`
5. Test components: `python test_components.py`

---

**Last Updated**: 2025-11-19
