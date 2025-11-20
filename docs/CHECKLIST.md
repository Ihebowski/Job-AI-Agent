# ✅ IMMEDIATE ACTION CHECKLIST

Copy this checklist and work through it step by step.

---

## Phase 1: Setup (15 minutes)

### [ ] 1. Install Python Dependencies

```powershell
# Open PowerShell in this directory
cd C:\Users\ihebb\Documents\Projects\Job-AI-Agent

# Run setup script
.\setup.ps1

# Or manually:
python -m venv .venv
& .venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install chromium
```

**Expected result**: No errors, all packages installed

---

### [ ] 2. Get SerpAPI Key

**Option A: Free Tier (100 searches/month)**
1. Go to https://serpapi.com/users/sign_up
2. Sign up (email + password)
3. Go to Dashboard
4. Copy API key

**Option B: Paid Tier ($50/month for 5,000 searches)**
1. Same as above
2. Upgrade plan
3. Recommended: Start with 1,000 searches/month ($10)

**Your SerpAPI Key**: `_________________________________`

---

### [ ] 3. Setup Google Sheets (Optional but Recommended)

**A. Create Service Account**
1. Go to https://console.cloud.google.com/
2. Create new project: "Job AI Agent"
3. Enable API: Search "Google Sheets API" → Enable
4. Go to "Credentials"
5. Create Credentials → Service Account
6. Name: "job-agent"
7. Grant role: "Editor"
8. Click on created service account
9. Keys tab → Add Key → JSON
10. Download file → rename to `service_account.json`
11. Move to: `Job-AI-Agent/config/service_account.json`

**B. Create Google Sheet**
1. Go to https://sheets.google.com
2. Create new sheet: "Job AI - Listings"
3. Copy Sheet ID from URL:
   `https://docs.google.com/spreadsheets/d/SHEET_ID_HERE/edit`

**C. Share Sheet**
1. Open `config/service_account.json`
2. Copy the `client_email` value
3. In Google Sheet: Share → Add that email → Editor
4. Done!

**Your Sheet ID**: `_________________________________`

---

### [ ] 4. Configure Environment

**Edit `.env` file** (copy from `.env.example` if needed):

```bash
# Required
SERPAPI_KEY=paste_your_key_here

# Recommended
GOOGLE_SHEET_ID=paste_your_sheet_id_here
GOOGLE_SERVICE_ACCOUNT_FILE=config/service_account.json

# Limits (adjust as needed)
MAX_SERP_MONTH=250
MAX_SERP_DAY=8
SERP_DELAY_HOURS=3

# Resources
MAX_WORKERS=3
```

**Verification**:
- [ ] SERPAPI_KEY filled in
- [ ] GOOGLE_SHEET_ID filled in (if using)
- [ ] config/service_account.json exists (if using)

---

## Phase 2: Test (10 minutes)

### [ ] 5. Test Components

```powershell
& .venv\Scripts\Activate.ps1
python test_components.py
```

**Expected result**: Most tests pass (some warnings OK)

**If errors**:
- "Import not resolved" → Ignore (VS Code lint warnings)
- "SERPAPI_KEY not found" → Check .env file
- "Service account not found" → Check config/ folder

---

### [ ] 6. Test Single Run

```powershell
python src\main.py --test
```

**Expected output**:
```
=== Starting Discovery Cycle ===
Found X new URLs
=== Starting Processing Cycle ===
✓ Processed: Job Title [EnglishOnly]
...
```

**Verification**:
- [ ] No critical errors in output
- [ ] At least 1 job discovered
- [ ] At least 1 job scraped
- [ ] Google Sheet updated (if configured)

---

### [ ] 7. Check Dashboard

```powershell
# While main.py is running, open:
start http://localhost:8080/dashboard
```

**Verification**:
- [ ] Dashboard loads
- [ ] Stats visible
- [ ] SerpAPI quota showing

---

## Phase 3: Configure (10 minutes)

### [ ] 8. Add Target Companies

**Edit `config/config.json`**:

```json
"target_companies": [
  "google.com",
  "microsoft.com",
  "amazon.com",
  "sap.com",
  "zalando.com",
  "your-dream-company.com"
]
```

**Add companies you want to work for!**

---

### [ ] 9. Adjust Settings (Optional)

**If you want to save SerpAPI quota**, edit `.env`:
```
MAX_SERP_DAY=5
```

**If you have a powerful PC**, edit `.env`:
```
MAX_WORKERS=5
```

---

## Phase 4: Deploy (5-30 minutes)

### [ ] 10. Run Continuously

**Option A: Terminal (Quick Test)**
```powershell
python src\main.py --continuous
```
- Leave terminal open
- Ctrl+C to stop

**Option B: Windows Service (Recommended for 24/7)**

Follow: `deployment\WINDOWS_DEPLOYMENT.md`

Quick version:
1. Download NSSM: https://nssm.cc/download
2. Run:
```powershell
nssm install JobAIAgent "C:\Users\ihebb\Documents\Projects\Job-AI-Agent\.venv\Scripts\python.exe" "C:\Users\ihebb\Documents\Projects\Job-AI-Agent\src\main.py" "--continuous"
nssm set JobAIAgent AppDirectory "C:\Users\ihebb\Documents\Projects\Job-AI-Agent"
nssm start JobAIAgent
```

---

## Phase 5: Monitor & Iterate (Ongoing)

### [ ] 11. Daily Tasks (5 minutes)

1. **Check Dashboard**: http://localhost:8080/dashboard
2. **Review Jobs**: Open your Google Sheet
3. **Apply**: To English-only positions
4. **Monitor Quota**: Ensure not exhausting SerpAPI

### [ ] 12. Weekly Tasks (15 minutes)

1. **Add Companies**: Edit `config/config.json`
2. **Review "Unknown"**: Check jobs with unclear language
3. **Tune Classifier**: Add patterns to config if needed
4. **Check Logs**: `logs/agent_*.log` for errors

### [ ] 13. Monthly Tasks (30 minutes)

1. **Review SerpAPI Usage**: `data/serp_usage.json`
2. **Backup Database**: Copy `data/jobs.db`
3. **Analyze Results**: Which sources work best?
4. **Optimize**: Adjust intervals, add RSS feeds

---

## 🎯 Success Criteria

After completing this checklist, you should have:

✅ System running 24/7  
✅ Jobs appearing in Google Sheets  
✅ Dashboard accessible  
✅ English-only jobs identified  
✅ SerpAPI quota under control  
✅ < 10% error rate  

---

## 🆘 Troubleshooting

### Setup Issues

**"Python not found"**
- Install Python 3.10+ from python.org
- Add to PATH during installation

**"pip install fails"**
- Try: `python -m pip install --upgrade pip`
- Then: `pip install -r requirements.txt`

**"Playwright install fails"**
- Run as Administrator
- Or: `playwright install --with-deps chromium`

### Runtime Issues

**"No jobs found"**
- Normal at first! Discovery takes time
- Check target companies are correct
- Verify internet connection

**"SerpAPI quota exhausted"**
- Check: `cat data/serp_usage.json`
- Reduce: `MAX_SERP_DAY=5` in .env
- Reset if new month: Delete serp_usage.json

**"Google Sheets not updating"**
- Verify service account email has Editor access
- Check Sheet ID is correct
- Look for errors in logs

---

## 📞 Need Help?

1. **Quick fixes**: `QUICK_REFERENCE.md`
2. **Setup help**: `GETTING_STARTED.md`
3. **Understanding**: `ARCHITECTURE.md`
4. **Check logs**: `logs/agent_*.log`
5. **Test components**: `python test_components.py`

---

## ✨ You're Done!

When you complete this checklist:
- Your AI job agent is running 24/7
- Finding opportunities while you sleep
- Filtering for English-only positions
- Saving to your Google Sheet

**Next**: Check your Google Sheet tomorrow and apply to jobs! 🚀

---

**Current Progress**: _____ / 13 steps completed

**Started**: ________________  
**Completed**: ________________
