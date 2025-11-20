# Quick Reference - New AI Features

## Key Commands

### Parse Your CV
```powershell
python src/main.py --parse-cv
```
Analyzes your CV and caches profile information.

### Run Job Discovery (Job Boards)
```powershell
python src/main.py --discover
```
Searches job boards using queries generated from your CV.

### Process and Match Jobs
```powershell
python src/main.py --process --batch-size 50
```
Scrapes jobs and matches them against your profile.

### Full Automated Run
```powershell
python src/main.py --run
```
Complete cycle: parse CV → discover → process.

## Key Configuration Options

### Enable/Disable CV Matching
`config.json`:
```json
"cv_profile": {
  "enabled": true,  // Set to false to disable CV features
  "cv_path": "data/cv.pdf"
}
```

### AI Provider Selection
```json
"ai_integration": {
  "provider": "deepseek",  // or "ollama" for local
  "strategy_generation": {
    "enabled": true
  },
  "cv_parsing": {
    "enabled": true
  },
  "job_matching": {
    "enabled": true
  }
}
```

### Job Board Configuration
```json
"discovery": {
  "sources": {
    "job_boards": {
      "enabled": true,
      "boards": [
        {"name": "Indeed", "url": "https://de.indeed.com", "enabled": true},
        {"name": "StepStone", "url": "https://www.stepstone.de", "enabled": true}
      ]
    }
  }
}
```

### Match Score Threshold
```json
"job_preferences": {
  "min_match_score": 0.6,  // 0.0-1.0, lower = more jobs
  "allow_related_roles": true
}
```

## New Database Fields

Query matched jobs:
```sql
SELECT title, company, match_score, match_reason, recommended 
FROM jobs 
WHERE recommended = 1 
ORDER BY match_score DESC;
```

## File Structure

```
Job-AI-Agent/
├── data/
│   ├── cv.pdf                 # Your CV (add here)
│   ├── cv_profile.json        # Cached CV analysis
│   └── jobs.db                # Job database
├── src/
│   ├── ai_strategy_generator.py  # NEW: AI strategy creation
│   ├── cv_parser.py              # NEW: CV analysis
│   ├── job_matcher.py            # NEW: Job matching
│   ├── main.py                   # UPDATED: Main orchestrator
│   ├── scraper.py                # UPDATED: With AI strategies
│   └── discovery.py              # UPDATED: Job board support
├── strategies/                # Auto-generated scraping strategies
└── config/
    └── config.json           # UPDATED: New configuration options
```

## Typical Workflow

1. **Setup** (One time)
   ```powershell
   # Install dependencies
   pip install -r requirements.txt
   
   # Configure API keys in .env
   # Add your CV to data/cv.pdf
   ```

2. **Parse CV** (When CV changes)
   ```powershell
   python src/main.py --parse-cv
   ```

3. **Daily Job Search**
   ```powershell
   # Automated scheduling (every 24 hours)
   python src/main.py --run
   ```

4. **Review Results**
   - Check `data/jobs.db`
   - Filter by `recommended = 1`
   - Sort by `match_score DESC`

## Match Categories

- **excellent_match** (0.8+): Perfect fit, definitely apply
- **good_match** (0.6-0.8): Strong candidate, apply
- **potential_match** (0.4-0.6): Could work, review details
- **related_role** (variable): Transferable skills apply
- **weak_match** (<0.4): Not recommended

## Related Roles Feature

The system understands skill transfer:
- **Developer → IT Support**: Programming knowledge helps with technical issues
- **Backend Developer → DevOps**: Server and deployment experience
- **Software Engineer → Technical Support**: Debug and problem-solving skills

Enable in config:
```json
"job_preferences": {
  "acceptable_roles": [
    "IT Support",
    "Systems Administrator",
    "Technical Support"
  ],
  "allow_related_roles": true
}
```

## AI Cost Management

### Use Local Ollama (Free)
```json
"ai_integration": {
  "provider": "ollama"
}
```

### Limit AI Strategy Generation
```json
"strategy_generation": {
  "enabled": false  // Use only manual strategies
}
```

### Disable Job Explanations
```json
"job_matching": {
  "explain_matches": false  // Saves API calls
}
```

## Troubleshooting Quick Fixes

**No jobs found:**
```json
"min_match_score": 0.4  // Lower threshold
```

**Too many irrelevant jobs:**
```json
"min_match_score": 0.7  // Raise threshold
```

**CV not parsing:**
- Ensure file exists at `data/cv.pdf`
- Check AI API key in `.env`
- Try converting CV to plain text

**Strategy generation fails:**
- Check DeepSeek API key
- Switch to Ollama (local)
- Disable and use generic strategies

## Priority Job Sources

1. **Job Boards** (Priority 1)
   - Indeed, StepStone, LinkedIn
   - CV-based targeted search

2. **RSS Feeds** (Priority 2)
   - StackOverflow Jobs
   - Aggregator feeds

3. **Company Pages** (Priority 3, Disabled by default)
   - Individual company career pages

## Need Help?

Check full documentation:
- `AI_FEATURES_SETUP.md` - Detailed setup guide
- `GETTING_STARTED.md` - Original setup guide
- `README.md` - Project overview
