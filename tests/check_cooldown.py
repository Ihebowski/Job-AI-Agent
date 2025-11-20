"""Check SerpAPI cooldown status."""

from datetime import datetime, timedelta
import json

data = json.load(open('data/serp_usage.json'))
last = datetime.fromtimestamp(data['last_request'])
cooldown_end = last + timedelta(hours=3)
remaining = (cooldown_end - datetime.now()).total_seconds() / 3600

print(f'Last request: {last.strftime("%Y-%m-%d %H:%M:%S")}')
print(f'Cooldown ends: {cooldown_end.strftime("%Y-%m-%d %H:%M:%S")}')
print(f'Time remaining: {remaining:.1f} hours ({remaining*60:.0f} minutes)')
print(f'\nDaily usage: {data["day"]}/8')
print(f'Monthly usage: {data["month"]}/250')
