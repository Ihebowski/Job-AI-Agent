"""
Monitoring and Health Check System
Provides web dashboard, health endpoints, and alerting.
"""

import os
from datetime import datetime
from typing import Dict

from flask import Flask, jsonify, render_template_string
from loguru import logger

try:
    from telegram import Bot
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False


class HealthMonitor:
    """Health monitoring and alerting system."""
    
    def __init__(self, agent):
        self.agent = agent
        self.start_time = datetime.now()
        self.telegram_bot = None
        
        # Initialize Telegram bot if configured
        if TELEGRAM_AVAILABLE and os.getenv('TELEGRAM_BOT_TOKEN'):
            try:
                self.telegram_bot = Bot(token=os.getenv('TELEGRAM_BOT_TOKEN'))
                logger.info("Telegram bot initialized")
            except Exception as e:
                logger.warning(f"Telegram bot initialization failed: {e}")
    
    def get_health_status(self) -> Dict:
        """Get current health status."""
        uptime = (datetime.now() - self.start_time).total_seconds()
        serp_status = self.agent.serp_manager.get_status()
        
        return {
            'status': 'healthy',
            'uptime_seconds': uptime,
            'uptime_hours': uptime / 3600,
            'stats': self.agent.stats,
            'serp_quota': {
                'day_used': serp_status['day_used'],
                'day_limit': serp_status['day_limit'],
                'day_remaining': serp_status['day_remaining'],
                'month_used': serp_status['month_used'],
                'month_limit': serp_status['month_limit'],
                'month_remaining': serp_status['month_remaining']
            },
            'timestamp': datetime.now().isoformat()
        }
    
    def send_telegram_alert(self, message: str):
        """Send alert via Telegram."""
        if not self.telegram_bot:
            return
        
        try:
            chat_id = os.getenv('TELEGRAM_CHAT_ID')
            if chat_id:
                self.telegram_bot.send_message(chat_id=chat_id, text=message)
                logger.info(f"Telegram alert sent: {message[:50]}...")
        except Exception as e:
            logger.error(f"Failed to send Telegram alert: {e}")
    
    def check_and_alert(self):
        """Check conditions and send alerts if needed."""
        serp_status = self.agent.serp_manager.get_status()
        
        # Alert on quota exhaustion
        if serp_status['month_remaining'] <= 10:
            self.send_telegram_alert(
                f"⚠️ SerpAPI quota low: {serp_status['month_remaining']} requests remaining this month"
            )
        
        # Alert on high error rate
        total_processed = self.agent.stats['scraped'] + self.agent.stats['errors']
        if total_processed > 20:
            error_rate = self.agent.stats['errors'] / total_processed
            if error_rate > 0.3:
                self.send_telegram_alert(
                    f"⚠️ High error rate: {error_rate*100:.1f}% ({self.agent.stats['errors']}/{total_processed})"
                )


def create_dashboard_app(agent):
    """Create Flask app for web dashboard."""
    app = Flask(__name__)
    monitor = HealthMonitor(agent)
    
    @app.route('/health')
    def health():
        """Health check endpoint."""
        return jsonify(monitor.get_health_status())
    
    @app.route('/stats')
    def stats():
        """Statistics endpoint."""
        return jsonify(agent.stats)
    
    @app.route('/serp')
    def serp_status():
        """SerpAPI quota status."""
        return jsonify(agent.serp_manager.get_status())
    
    @app.route('/dashboard')
    def dashboard():
        """Web dashboard."""
        health = monitor.get_health_status()
        
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Job AI Agent Dashboard</title>
            <meta http-equiv="refresh" content="60">
            <style>
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: #333;
                }
                .container {
                    max-width: 1200px;
                    margin: 0 auto;
                    background: white;
                    border-radius: 12px;
                    padding: 30px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                }
                h1 {
                    color: #667eea;
                    border-bottom: 3px solid #667eea;
                    padding-bottom: 10px;
                }
                .grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                    gap: 20px;
                    margin-top: 30px;
                }
                .card {
                    background: #f8f9fa;
                    border-radius: 8px;
                    padding: 20px;
                    border-left: 4px solid #667eea;
                }
                .card h3 {
                    margin-top: 0;
                    color: #667eea;
                }
                .metric {
                    font-size: 32px;
                    font-weight: bold;
                    color: #333;
                }
                .label {
                    font-size: 14px;
                    color: #666;
                    margin-top: 5px;
                }
                .status {
                    display: inline-block;
                    padding: 5px 15px;
                    border-radius: 20px;
                    background: #28a745;
                    color: white;
                    font-weight: bold;
                }
                .progress-bar {
                    background: #e9ecef;
                    border-radius: 10px;
                    height: 20px;
                    margin-top: 10px;
                    overflow: hidden;
                }
                .progress-fill {
                    background: linear-gradient(90deg, #667eea, #764ba2);
                    height: 100%;
                    transition: width 0.3s;
                }
                .footer {
                    margin-top: 30px;
                    text-align: center;
                    color: #666;
                    font-size: 12px;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🤖 Job AI Agent Dashboard</h1>
                <div style="margin-bottom: 20px;">
                    <span class="status">{{ status }}</span>
                    <span style="margin-left: 20px; color: #666;">
                        Uptime: {{ uptime_hours }}h | Last updated: {{ timestamp }}
                    </span>
                </div>
                
                <div class="grid">
                    <div class="card">
                        <h3>📊 Discovery</h3>
                        <div class="metric">{{ discovered }}</div>
                        <div class="label">URLs Discovered</div>
                    </div>
                    
                    <div class="card">
                        <h3>🔍 Scraped</h3>
                        <div class="metric">{{ scraped }}</div>
                        <div class="label">Jobs Scraped</div>
                    </div>
                    
                    <div class="card">
                        <h3>💾 Stored</h3>
                        <div class="metric">{{ stored }}</div>
                        <div class="label">Jobs in Database</div>
                    </div>
                    
                    <div class="card">
                        <h3>❌ Errors</h3>
                        <div class="metric" style="color: #dc3545;">{{ errors }}</div>
                        <div class="label">Processing Errors</div>
                    </div>
                </div>
                
                <div class="grid" style="margin-top: 30px;">
                    <div class="card">
                        <h3>🇬🇧 English Only</h3>
                        <div class="metric" style="color: #28a745;">{{ english_only }}</div>
                        <div class="label">Jobs</div>
                    </div>
                    
                    <div class="card">
                        <h3>🇩🇪 German Required</h3>
                        <div class="metric" style="color: #ffc107;">{{ german_required }}</div>
                        <div class="label">Jobs</div>
                    </div>
                    
                    <div class="card">
                        <h3>🌍 Both Languages</h3>
                        <div class="metric" style="color: #17a2b8;">{{ both }}</div>
                        <div class="label">Jobs</div>
                    </div>
                    
                    <div class="card">
                        <h3>❓ Unknown</h3>
                        <div class="metric" style="color: #6c757d;">{{ unknown }}</div>
                        <div class="label">Jobs</div>
                    </div>
                </div>
                
                <div style="margin-top: 40px;">
                    <h2 style="color: #667eea;">🔑 SerpAPI Quota</h2>
                    <div class="grid">
                        <div class="card">
                            <h3>Today</h3>
                            <div class="metric">{{ serp_day_used }}/{{ serp_day_limit }}</div>
                            <div class="progress-bar">
                                <div class="progress-fill" style="width: {{ serp_day_pct }}%"></div>
                            </div>
                            <div class="label">{{ serp_day_remaining }} remaining</div>
                        </div>
                        
                        <div class="card">
                            <h3>This Month</h3>
                            <div class="metric">{{ serp_month_used }}/{{ serp_month_limit }}</div>
                            <div class="progress-bar">
                                <div class="progress-fill" style="width: {{ serp_month_pct }}%"></div>
                            </div>
                            <div class="label">{{ serp_month_remaining }} remaining</div>
                        </div>
                    </div>
                </div>
                
                <div class="footer">
                    Job AI Agent • Auto-refreshes every 60 seconds • 
                    <a href="/health" style="color: #667eea;">API</a>
                </div>
            </div>
        </body>
        </html>
        """
        
        stats = health['stats']
        serp = health['serp_quota']
        
        # Calculate percentages
        serp_day_pct = (serp['day_used'] / serp['day_limit'] * 100) if serp['day_limit'] > 0 else 0
        serp_month_pct = (serp['month_used'] / serp['month_limit'] * 100) if serp['month_limit'] > 0 else 0
        
        return render_template_string(
            html,
            status=health['status'].upper(),
            uptime_hours=f"{health['uptime_hours']:.1f}",
            timestamp=health['timestamp'][:19],
            discovered=stats['discovered'],
            scraped=stats['scraped'],
            stored=stats['stored'],
            errors=stats['errors'],
            english_only=stats['english_only'],
            german_required=stats['german_required'],
            both=stats['both'],
            unknown=stats['unknown'],
            serp_day_used=serp['day_used'],
            serp_day_limit=serp['day_limit'],
            serp_day_remaining=serp['day_remaining'],
            serp_day_pct=serp_day_pct,
            serp_month_used=serp['month_used'],
            serp_month_limit=serp['month_limit'],
            serp_month_remaining=serp['month_remaining'],
            serp_month_pct=serp_month_pct
        )
    
    @app.route('/')
    def index():
        """Redirect to dashboard."""
        return dashboard()
    
    return app


if __name__ == "__main__":
    # For testing
    from main import JobAIAgent
    
    agent = JobAIAgent()
    app = create_dashboard_app(agent)
    
    port = int(os.getenv('HEALTH_CHECK_PORT', 8080))
    print(f"\nDashboard running at http://localhost:{port}/dashboard")
    app.run(host='0.0.0.0', port=port, debug=False)
