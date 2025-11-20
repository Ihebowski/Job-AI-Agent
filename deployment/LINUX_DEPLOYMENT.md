# Job AI Agent - Linux Deployment Guide

## Prerequisites
- Python 3.10+ installed
- systemd (standard on most Linux distributions)

## Setup

### 1. Create Virtual Environment
```bash
cd /path/to/Job-AI-Agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Environment
```bash
# Copy and edit .env file
cp .env.example .env
nano .env

# Add your credentials:
# - SERPAPI_KEY
# - GOOGLE_SHEET_ID
# - Place service_account.json in config/
```

### 3. Install as systemd Service

```bash
# Copy service file
sudo cp deployment/job-ai-agent.service /etc/systemd/system/

# Edit paths in service file
sudo nano /etc/systemd/system/job-ai-agent.service

# Update these lines:
# User=your_username
# WorkingDirectory=/path/to/Job-AI-Agent
# Environment="PATH=/path/to/Job-AI-Agent/.venv/bin"
# ExecStart=/path/to/Job-AI-Agent/.venv/bin/python src/main.py --continuous

# Reload systemd
sudo systemctl daemon-reload

# Enable service (start on boot)
sudo systemctl enable job-ai-agent

# Start service
sudo systemctl start job-ai-agent
```

### 4. Manage Service

```bash
# Check status
sudo systemctl status job-ai-agent

# View logs
sudo journalctl -u job-ai-agent -f

# Or view application logs
tail -f logs/agent_*.log

# Stop service
sudo systemctl stop job-ai-agent

# Restart service
sudo systemctl restart job-ai-agent

# Disable service
sudo systemctl disable job-ai-agent
```

## Monitoring

Access the dashboard at: http://localhost:8080/dashboard

Check health: http://localhost:8080/health

## Log Rotation

Create log rotation config:

```bash
sudo nano /etc/logrotate.d/job-ai-agent
```

Add:
```
/path/to/Job-AI-Agent/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    missingok
    create 0644 your_username your_username
}
```

## Firewall

If using the dashboard and accessing remotely:

```bash
# UFW
sudo ufw allow 8080/tcp

# firewalld
sudo firewall-cmd --add-port=8080/tcp --permanent
sudo firewall-cmd --reload
```

## Troubleshooting

### Service fails to start
```bash
# Check logs
sudo journalctl -u job-ai-agent -n 50

# Check permissions
ls -la /path/to/Job-AI-Agent
```

### Permission issues
```bash
# Ensure user has access
sudo chown -R your_username:your_username /path/to/Job-AI-Agent

# Check Python executable
which python3
/path/to/Job-AI-Agent/.venv/bin/python --version
```

### High CPU usage
- Check logs for infinite loops
- Reduce processing frequency
- Adjust MAX_WORKERS in .env

## Running without systemd

If you don't have systemd:

```bash
# Using screen
screen -S job-agent
source .venv/bin/activate
python src/main.py --continuous

# Detach: Ctrl+A, then D
# Reattach: screen -r job-agent
```

## Cron Alternative

If you prefer periodic runs instead of continuous:

```bash
# Edit crontab
crontab -e

# Add (runs every hour)
0 * * * * cd /path/to/Job-AI-Agent && .venv/bin/python src/main.py --test >> logs/cron.log 2>&1
```

## Security Considerations

```bash
# Restrict file permissions
chmod 600 .env config/service_account.json
chmod 700 data/ logs/

# Run as non-root user
# Never use sudo to run the agent
```
