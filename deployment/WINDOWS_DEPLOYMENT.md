# Job AI Agent - Windows Deployment with NSSM

## Prerequisites
- Python 3.10+ installed
- NSSM (Non-Sucking Service Manager)

## Install NSSM

1. Download NSSM from https://nssm.cc/download
2. Extract to a folder (e.g., `C:\nssm`)
3. Add to PATH or use full path

## Setup

### 1. Create Virtual Environment
```powershell
cd C:\Users\ihebb\Documents\Projects\Job-AI-Agent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Environment
```powershell
# Copy and edit .env file
copy .env.example .env
notepad .env

# Add your credentials:
# - SERPAPI_KEY
# - GOOGLE_SHEET_ID
# - Place service_account.json in config/
```

### 3. Install as Windows Service

```powershell
# Using NSSM
nssm install JobAIAgent "C:\Users\ihebb\Documents\Projects\Job-AI-Agent\.venv\Scripts\python.exe" "C:\Users\ihebb\Documents\Projects\Job-AI-Agent\src\main.py" "--continuous"

# Set working directory
nssm set JobAIAgent AppDirectory "C:\Users\ihebb\Documents\Projects\Job-AI-Agent"

# Set environment variables (if not in .env)
nssm set JobAIAgent AppEnvironmentExtra "PYTHONUNBUFFERED=1"

# Set restart policy
nssm set JobAIAgent AppExit Default Restart
nssm set JobAIAgent AppStopMethodConsole 10000
nssm set JobAIAgent AppStopMethodWindow 10000

# Set log files
nssm set JobAIAgent AppStdout "C:\Users\ihebb\Documents\Projects\Job-AI-Agent\logs\service.log"
nssm set JobAIAgent AppStderr "C:\Users\ihebb\Documents\Projects\Job-AI-Agent\logs\service.error.log"

# Start the service
nssm start JobAIAgent
```

### 4. Manage Service

```powershell
# Check status
nssm status JobAIAgent

# Stop service
nssm stop JobAIAgent

# Restart service
nssm restart JobAIAgent

# View logs
Get-Content -Path "logs\service.log" -Tail 50 -Wait

# Remove service (if needed)
nssm remove JobAIAgent confirm
```

## Alternative: Task Scheduler

If you prefer Task Scheduler instead of NSSM:

1. Open Task Scheduler
2. Create Basic Task
   - Name: Job AI Agent
   - Trigger: At system startup
   - Action: Start a program
   - Program: `C:\Users\ihebb\Documents\Projects\Job-AI-Agent\.venv\Scripts\python.exe`
   - Arguments: `src\main.py --continuous`
   - Start in: `C:\Users\ihebb\Documents\Projects\Job-AI-Agent`
3. Set to run whether user is logged on or not
4. Configure to restart on failure

## Monitoring

Access the dashboard at: http://localhost:8080/dashboard

Check health: http://localhost:8080/health

## Troubleshooting

### Service won't start
- Check logs in `logs/service.error.log`
- Verify Python path is correct
- Ensure all dependencies are installed
- Check .env file has correct values

### High memory usage
- Reduce MAX_WORKERS in .env
- Disable Playwright if not needed
- Check for memory leaks in logs

### SerpAPI quota exhausted
- Review data/serp_usage.json
- Adjust MAX_SERP_DAY in .env
- Focus on RSS/company pages for discovery

## Firewall

If using the dashboard, allow port 8080:

```powershell
New-NetFirewallRule -DisplayName "Job AI Agent Dashboard" -Direction Inbound -LocalPort 8080 -Protocol TCP -Action Allow
```
