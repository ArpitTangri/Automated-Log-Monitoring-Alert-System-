# src/analytics/analyzer.py
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List, Optional
import re

class LogAnalyzer:
    def __init__(self, db_session=None):
        self.db = db_session
        self._metrics = defaultdict(list)
        self._hourly_stats = defaultdict(lambda: {'error': 0, 'warning': 0, 'info': 0, 'debug': 0, 'critical': 0})

    def process_log_entry(self, parsed_line: dict):
        level = parsed_line.get('level', 'UNKNOWN')
        timestamp = parsed_line.get('timestamp', datetime.now())
        hour_key = timestamp.strftime('%Y-%m-%d %H:00')

        bucket = self._hourly_stats[hour_key]
        level_lower = (level or 'unknown').lower()
        # Map WARNING/CRITICAL/etc. to buckets we track
        if level_lower in ('error', 'critical', 'fatal'):
            bucket['error'] += 1
            bucket['critical'] += 1 if level_lower in ('critical', 'fatal') else 0
        elif level_lower == 'warning':
            bucket['warning'] += 1
        elif level_lower == 'info':
            bucket['info'] += 1
        else:
            bucket['debug'] += 1

    def process_batch(self, entries: List[dict]):
        for entry in entries:
            self.process_log_entry(entry)

    def get_error_rate(self, minutes: int = 60) -> float:
        now = datetime.now()
        cutoff = now - timedelta(minutes=minutes)

        total_errors = 0
        total_logs = 0

        for hour_key, stats in self._hourly_stats.items():
            try:
                hour_time = datetime.strptime(hour_key, '%Y-%m-%d %H:%M')
                if hour_time >= cutoff:
                    total_errors += stats['errors']
                    total_logs += sum(stats.values())
            except:
                pass

        return (total_errors / total_logs * 100) if total_logs > 0 else 0

    def detect_traffic_spike(self, threshold: int = 100) -> Optional[Dict]:
        sorted_hours = sorted(self._hourly_stats.items(), key=lambda x: sum(x[1].values()), reverse=True)

        if sorted_hours:
            top_hour, stats = sorted_hours[0]
            total = sum(stats.values())
            if total > threshold:
                return {'hour': top_hour, 'count': total, 'stats': dict(stats)}
        return None

    def get_hourly_summary(self) -> List[Dict]:
        return [
            {'hour': hour, 'stats': dict(stats), 'total': sum(stats.values())}
            for hour, stats in sorted(self._hourly_stats.items())
        ]

    def reset_stats(self):
        self._hourly_stats.clear()
        self._metrics.clear()
