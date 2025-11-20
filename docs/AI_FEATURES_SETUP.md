# AI-Powered Job Agent - New Features Setup Guide

## Overview of New Features

Your Job AI Agent has been significantly enhanced with the following capabilities:

### 1. **AI-Powered Scraping Strategy Generation**
- Automatically generates custom scraping strategies for new websites using DeepSeek AI
- No need to manually create strategy files for each job board
- Learns from website structure and creates optimal CSS selectors

### 2. **CV/Resume Analysis**
- Parses your CV (PDF, DOCX, or TXT) using AI
- Extracts skills, experience, education, and job preferences
- Generates targeted job search queries based on your profile

### 3. **Intelligent Job Matching**
- Matches job listings against your CV profile
- Supports primary roles (exact matches) and acceptable roles (related positions)
- Allows flexibility for career shifts (e.g., developer → IT support)
- Provides match scores and explanations

### 4. **Job Board Integration**
- Searches major job boards: Indeed, StepStone, LinkedIn, etc.
- Uses your CV to generate relevant search queries
- Prioritizes job boards over individual company sites

## Setup Instructions

### Step 1: Install New Dependencies

```powershell
pip install PyPDF2 python-docx
```

### Step 2: Configure DeepSeek API

You have two options for AI integration:

#### Option A: DeepSeek Cloud API (Recommended)
1. Sign up at https://platform.deepseek.com/
2. Get your API key
3. Add to `.env` file:
```
DEEPSEEK_API_KEY=your_api_key_here
```

#### Option B: Local Ollama (Free, No API Key)
1. Install Ollama: https://ollama.ai/
2. Pull DeepSeek model:
```powershell
ollama pull deepseek-r1:8b
```
3. Update `config.json`:
```json
"ai_integration": {
  "provider": "ollama",
  "ollama": {
    "enabled": true,
    "base_url": "http://localhost:11434",
    "model": "deepseek-r1:8b"
  }
}
```

### Step 3: Add Your CV

1. Place your CV in the `data/` folder
2. Supported formats: PDF, DOCX, TXT
3. Update `config.json`:
```json
"cv_profile": {
  "enabled": true,
  "cv_path": "data/cv.pdf"
}
```

### Step 4: Configure Job Preferences

Edit `config.json` to set your job preferences:

```json
"cv_profile": {
  "job_preferences": {
    "primary_roles": [
      "Software Developer",
      "Backend Developer",
      "Python Developer"
    ],
    "acceptable_roles": [
      "IT Support",
      "Systems Administrator",
      "DevOps Engineer"
    ],
    "min_match_score": 0.6,
    "allow_related_roles": true
  }
}
```

## Configuration Changes

### Enabled by Default:
- ✅ Job board searching (Indeed, StepStone, etc.)
- ✅ AI strategy generation
- ✅ CV parsing and matching

### Disabled by Default:
- ❌ Individual company page crawling (now lower priority)
- ❌ Target companies list (empty by default)

You can re-enable company crawling in `config.json` if needed.

## How It Works

### 1. First Run - CV Analysis
```powershell
python src/main.py --parse-cv
```
This will:
- Parse your CV using AI
- Extract skills, experience, and preferences
- Cache the profile in `data/cv_profile.json`
- Generate search queries

### 2. Discovery - Job Board Search
```powershell
python src/main.py --discover
```
This will:
- Use your CV to generate targeted search queries
- Search job boards (Indeed, StepStone, etc.)
- Find jobs matching your skills and experience
- Queue URLs for processing

### 3. Processing - Smart Scraping
```powershell
python src/main.py --process
```
This will:
- Scrape queued job URLs
- For unknown sites, AI generates a custom scraping strategy
- Extract job details using optimal selectors
- Match jobs against your CV profile
- Store matched jobs with relevance scores

### 4. Full Cycle
```powershell
python src/main.py --run
```
Runs all steps: CV parsing → Discovery → Processing

## New Database Fields

Jobs are now stored with additional fields:
- `match_score`: 0.0 to 1.0 (how well you match the job)
- `match_reason`: Why it's a good match
- `recommended`: Boolean (should you apply?)

## Search Query Examples

Based on your CV, the system generates queries like:
- "Python Developer jobs Germany"
- "Backend Developer remote"
- "IT Support jobs Germany" (if acceptable_roles includes it)
- "Django developer jobs Germany" (based on skills)

## Flexibility for Related Roles

The matcher understands transferable skills:
- Developer skills → IT Support positions
- Backend Developer → DevOps roles
- Software Engineer → Technical Support

Set `allow_related_roles: true` and add acceptable roles to enable this.

## Monitoring Matches

High-value matches are logged with ★:
```
★ MATCH: Senior Python Developer (score: 0.85) - strong title match, many matching skills
```

## Tips for Best Results

1. **CV Quality**: Include detailed skills, experience, and job titles
2. **Search Queries**: System generates them, but you can add custom ones in config
3. **Match Threshold**: Lower `min_match_score` to see more jobs (0.4-0.6 recommended)
4. **Job Boards**: Enable/disable specific boards in config
5. **API Costs**: DeepSeek API is very affordable (~$0.001 per job analyzed)

## Example Workflow

```powershell
# 1. First time setup
python src/main.py --parse-cv

# 2. Find jobs (runs once per day typically)
python src/main.py --discover

# 3. Process and match jobs
python src/main.py --process --batch-size 50

# 4. View results
# Check database: data/jobs.db
# Or Google Sheets if configured
```

## Troubleshooting

### CV Not Parsing
- Check file format (PDF, DOCX, TXT only)
- Ensure file exists at configured path
- Check logs for AI API errors

### No Jobs Found
- Verify SERPAPI_KEY is set
- Check quota limits
- Try lowering match threshold

### AI Strategy Generation Failing
- Check DeepSeek API key
- Try local Ollama instead
- Check logs for API errors

### Poor Match Quality
- Update CV with more details
- Add more skills in CV
- Adjust acceptable_roles list
- Lower min_match_score

## API Costs Estimate

### DeepSeek API (Cloud)
- CV parsing: ~$0.01 per CV
- Strategy generation: ~$0.005 per website
- Job matching: ~$0.001 per job (if explanations enabled)

**Monthly estimate**: $5-15 for active job hunting (500-1000 jobs)

### Ollama (Local)
- Free
- Requires GPU (recommended) or CPU (slower)
- No internet required after model download

## Next Steps

1. ✅ Install dependencies
2. ✅ Configure DeepSeek API or Ollama
3. ✅ Add your CV
4. ✅ Run CV parsing
5. ✅ Test discovery
6. ✅ Process jobs and review matches

For more details, see the project documentation files.
