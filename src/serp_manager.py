"""
SerpAPI Quota Manager
Manages SerpAPI usage to stay within 250 requests/month limit.
Implements daily throttling, cooldown periods, and persistent tracking.
"""

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple
from loguru import logger


class SerpQuotaManager:
    """Manages SerpAPI quota with daily/monthly limits and cooldown."""
    
    def __init__(
        self,
        usage_file: str = "data/serp_usage.json",
        max_month: int = 250,
        max_day: int = 8,
        cooldown_hours: int = 3
    ):
        self.usage_file = Path(usage_file)
        self.max_month = max_month
        self.max_day = max_day
        self.cooldown_hours = cooldown_hours
        self.usage_data = self._load_usage()
        
    def _load_usage(self) -> Dict:
        """Load usage data from file or create new."""
        if self.usage_file.exists():
            try:
                with open(self.usage_file, 'r') as f:
                    data = json.load(f)
                    logger.info(f"Loaded SerpAPI usage: {data['month']}/{self.max_month} month, "
                               f"{data['day']}/{self.max_day} today")
                    return data
            except Exception as e:
                logger.error(f"Error loading usage file: {e}")
        
        # Default usage data
        return {
            "month": 0,
            "day": 0,
            "last_day": datetime.now().strftime("%Y-%m-%d"),
            "last_request": 0,
            "last_reset_month": datetime.now().strftime("%Y-%m")
        }
    
    def _save_usage(self):
        """Persist usage data to file."""
        try:
            self.usage_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.usage_file, 'w') as f:
                json.dump(self.usage_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving usage file: {e}")
    
    def _check_reset_counters(self):
        """Reset daily/monthly counters if needed."""
        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        current_month = now.strftime("%Y-%m")
        
        # Reset daily counter
        if self.usage_data["last_day"] != today:
            logger.info(f"New day: resetting daily counter from {self.usage_data['day']} to 0")
            self.usage_data["day"] = 0
            self.usage_data["last_day"] = today
            self._save_usage()
        
        # Reset monthly counter
        if self.usage_data["last_reset_month"] != current_month:
            logger.info(f"New month: resetting monthly counter from {self.usage_data['month']} to 0")
            self.usage_data["month"] = 0
            self.usage_data["last_reset_month"] = current_month
            self._save_usage()
    
    def can_make_request(self) -> Tuple[bool, str]:
        """
        Check if a SerpAPI request can be made.
        Returns (allowed, reason).
        """
        self._check_reset_counters()
        
        # Check monthly limit
        if self.usage_data["month"] >= self.max_month:
            return False, f"Monthly quota exhausted ({self.usage_data['month']}/{self.max_month})"
        
        # Check daily limit
        if self.usage_data["day"] >= self.max_day:
            return False, f"Daily quota exhausted ({self.usage_data['day']}/{self.max_day})"
        
        # Check cooldown
        if self.usage_data["last_request"] > 0:
            elapsed_hours = (time.time() - self.usage_data["last_request"]) / 3600
            if elapsed_hours < self.cooldown_hours:
                remaining = self.cooldown_hours - elapsed_hours
                return False, f"Cooldown active ({remaining:.1f}h remaining)"
        
        return True, "OK"
    
    def record_request(self):
        """Record that a SerpAPI request was made."""
        self._check_reset_counters()
        self.usage_data["month"] += 1
        self.usage_data["day"] += 1
        self.usage_data["last_request"] = time.time()
        self._save_usage()
        
        logger.info(f"SerpAPI request recorded: {self.usage_data['month']}/{self.max_month} month, "
                   f"{self.usage_data['day']}/{self.max_day} today")
    
    def get_status(self) -> Dict:
        """Get current quota status."""
        self._check_reset_counters()
        
        can_request, reason = self.can_make_request()
        
        # Calculate time until next allowed request
        next_available = "now"
        if not can_request and self.usage_data["last_request"] > 0:
            elapsed_hours = (time.time() - self.usage_data["last_request"]) / 3600
            if elapsed_hours < self.cooldown_hours:
                remaining_secs = (self.cooldown_hours - elapsed_hours) * 3600
                next_available = f"{remaining_secs/60:.0f} minutes"
        
        return {
            "can_make_request": can_request,
            "reason": reason,
            "month_used": self.usage_data["month"],
            "month_limit": self.max_month,
            "month_remaining": self.max_month - self.usage_data["month"],
            "day_used": self.usage_data["day"],
            "day_limit": self.max_day,
            "day_remaining": self.max_day - self.usage_data["day"],
            "next_available": next_available,
            "cooldown_hours": self.cooldown_hours
        }
    
    def get_remaining_budget(self) -> Tuple[int, int]:
        """Get remaining daily and monthly budget."""
        self._check_reset_counters()
        day_remaining = max(0, self.max_day - self.usage_data["day"])
        month_remaining = max(0, self.max_month - self.usage_data["month"])
        return day_remaining, month_remaining
    
    def adjust_daily_limit(self, new_limit: int):
        """Dynamically adjust daily limit (adaptive allocation)."""
        old_limit = self.max_day
        self.max_day = max(1, min(new_limit, 15))  # Keep between 1-15
        logger.info(f"Daily limit adjusted: {old_limit} -> {self.max_day}")
        

if __name__ == "__main__":
    # Test the manager
    logger.add("logs/serp_manager.log", rotation="1 day")
    
    manager = SerpQuotaManager()
    status = manager.get_status()
    
    print("\n=== SerpAPI Quota Status ===")
    print(f"Can make request: {status['can_make_request']}")
    print(f"Reason: {status['reason']}")
    print(f"Month: {status['month_used']}/{status['month_limit']} "
          f"({status['month_remaining']} remaining)")
    print(f"Today: {status['day_used']}/{status['day_limit']} "
          f"({status['day_remaining']} remaining)")
    print(f"Next available: {status['next_available']}")
    print(f"Cooldown: {status['cooldown_hours']} hours")
