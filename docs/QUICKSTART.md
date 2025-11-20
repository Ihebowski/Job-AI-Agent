# 🚀 Quick Start Guide - Job AI Agent

## ✅ Prerequisites Check

```powershell
# 1. Check Python
python --version  # Should be 3.8+

# 2. Check Ollama
ollama list  # Should show tinyllama or llama3.2

# 3. Check environment
cat .env  # Should have SERPAPI_KEY and GOOGLE_SHEET_ID
```

## 🎯 Run Commands

### Test Everything (Recommended First Time)
```powershell
# Complete system test - all components
python test_end_to_end.py
```
**Expected**: ✅ 7/7 tests pass in ~2 minutes

### Test CV & Queries Only
```powershell
# Just CV parsing and adaptive queries
python test_cv_adaptive_search.py
```
**Expected**: ✅ CV loaded, 10-20 queries generated in ~60 seconds

### Run Single Job Discovery Cycle
```powershell
# One complete cycle: discover → scrape → match → store
python src/main.py --test
```
**Expected**: 
- 5-10 jobs discovered
- 1-5 jobs matched and stored
- Results in Google Sheets + SQLite

### Run Continuous Mode
```powershell
# Runs forever, checking for new jobs
python src/main.py
```
**Use for**: Production deployment, 24/7 job hunting

## 📊 Check Results

### View in Google Sheets
Open your Google Sheet (from `.env` GOOGLE_SHEET_ID)

### Query SQLite Database
```powershell
# View all stored jobs
sqlite3 data/jobs.db "SELECT title, company, match_score FROM jobs ORDER BY match_score DESC LIMIT 10;"
```

### Check Logs
```powershell
# View latest log
Get-Content logs/agent_*.log -Tail 50
```

## 🔧 Common Tasks

### Update Your CV Profile
```powershell
# Edit directly
notepad data/cv_profile.json

# Or re-parse CV
python reparse_cv.py
```

### Force CV Re-parsing
```powershell
# Delete cache and reparse
Remove-Item data/cv_profile.json
python src/main.py --test
```

### Check SerpAPI Budget
```powershell
# View usage
cat data/serp_usage.json
```

### Upgrade AI Model
```powershell
# Install better model
ollama pull llama3.2

# Update config
notepad config/config.json
# Change: "model": "llama3.2"
```

## ⚡ Troubleshooting

### Ollama Not Running
```powershell
ollama serve
```

### No Jobs Discovered
- Check SerpAPI key in `.env`
- Verify internet connection
- Check `logs/` for errors

### Low Match Scores
- Edit `data/cv_profile.json` - add more skills
- Lower threshold in `config.json`: `min_match_score: 0.5`

### Classification Wrong
- Usually correct anyway
- Check job description quality
- Review logs for evidence

## 📈 Performance Expectations

| Metric | Expected Value |
|--------|----------------|
| Test Suite | 7/7 pass in 2 min |
| CV Loading | < 1 second |
| Query Generation | 30-60 seconds |
| Job Discovery | 10-50 jobs per run |
| Match Rate | 30-50% of jobs |
| Storage | 5-25 relevant jobs |

## 🎯 Your Profile Summary

Based on `data/cv_profile.json`:

**Name**: Iheb Barrah  
**Role**: Flutter Developer (3 years)  
**Location**: Raunheim, Germany  
**Skills**: Flutter, Dart, Firebase, Mobile Dev  
**Looking For**: Flutter/Mobile/Frontend roles  
**Preferences**: Remote, Full-time/Contract  

## 📚 Documentation

| Doc | Purpose |
|-----|---------|
| `README.md` | Main overview |
| `docs/END_TO_END_INTEGRATION.md` | Complete guide |
| `docs/CV_ADAPTIVE_SEARCH.md` | Search feature |
| `docs/CV_PARSER_FIX.md` | CV issues fix |
| `docs/BEFORE_AFTER.md` | Feature comparison |

## ✨ Tips

1. **Run test first**: `python test_end_to_end.py`
2. **Check logs**: They tell you everything
3. **Monitor matches**: Aim for ≥60% score
4. **Update profile**: More details = better matches
5. **Upgrade model**: llama3.2 > tinyllama

## 🎉 Success Indicators

✅ Test suite passes (7/7)  
✅ CV profile loads without errors  
✅ Adaptive queries generated  
✅ Jobs discovered and scraped  
✅ Match scores ≥60% for relevant jobs  
✅ Results appear in Google Sheets  

---

**Quick Help**:
- Test: `python test_end_to_end.py`
- Run: `python src/main.py --test`
- Logs: `Get-Content logs/agent_*.log -Tail 50`
