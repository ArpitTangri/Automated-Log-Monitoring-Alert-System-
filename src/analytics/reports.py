# src/analytics/reports.py
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import defaultdict, Counter


class ReportGenerator:
    def __init__(self, analyzer=None):
        self.analyzer = analyzer
        self._error_cache = []
        self._daily_totals = defaultdict(lambda: {'errors': 0, 'warnings': 0, 'info': 0})

    def generate_daily_summary(self, date: Optional[datetime] = None) -> Dict:
        """Generate a daily summary report for a specific date."""
        if date is None:
            date = datetime.now()

        target_date = date.strftime('%Y-%m-%d')
        daily_stats = {'errors': 0, 'warnings': 0, 'info': 0}
        hourly_breakdown = []

        if self.analyzer:
            for hour, stats in sorted(self.analyzer._hourly_stats.items()):
                if hour.startswith(target_date):
                    for level, count in stats.items():
                        daily_stats[level] += count
                    hourly_breakdown.append({'hour': hour, 'stats': dict(stats), 'total': sum(stats.values())})

        return {
            'date': target_date,
            'total_logs': sum(daily_stats.values()),
            'stats': daily_stats,
            'error_rate': (daily_stats['errors'] / sum(daily_stats.values()) * 100) if sum(daily_stats.values()) > 0 else 0,
            'hourly_breakdown': hourly_breakdown
        }

    def get_top_errors(self, limit: int = 10, hours: int = 24) -> List[Dict]:
        """Get the top errors from the error cache or analyzer data."""
        now = datetime.now()
        cutoff = now - timedelta(hours=hours)
        errors = []

        if self.analyzer:
            for hour, stats in self.analyzer._hourly_stats.items():
                try:
                    hour_time = datetime.strptime(hour, '%Y-%m-%d %H:%M')
                    if hour_time >= cutoff:
                        error_count = stats.get('errors', 0)
                        if error_count > 0:
                            errors.append({
                                'hour': hour,
                                'count': error_count,
                                'severity': 'high' if error_count > 10 else 'medium' if error_count > 5 else 'low'
                            })
                except:
                    pass

        errors.sort(key=lambda x: x['count'], reverse=True)
        return errors[:limit]

    def generate_weekly_report(self) -> Dict:
        """Generate a weekly summary report."""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)

        daily_reports = []
        current_date = start_date

        while current_date <= end_date:
            daily_reports.append(self.generate_daily_summary(current_date))
            current_date += timedelta(days=1)

        total_errors = sum(d['stats']['errors'] for d in daily_reports)
        total_warnings = sum(d['stats']['warnings'] for d in daily_reports)
        total_info = sum(d['stats']['info'] for d in daily_reports)
        total_logs = total_errors + total_warnings + total_info

        return {
            'period': {'start': start_date.strftime('%Y-%m-%d'), 'end': end_date.strftime('%Y-%m-%d')},
            'totals': {
                'errors': total_errors,
                'warnings': total_warnings,
                'info': total_info,
                'logs': total_logs
            },
            'error_rate': (total_errors / total_logs * 100) if total_logs > 0 else 0,
            'daily_breakdown': daily_reports
        }

    def get_error_distribution(self) -> Dict[str, int]:
        """Get distribution of errors across hours."""
        distribution = defaultdict(int)

        if self.analyzer:
            for hour, stats in self.analyzer._hourly_stats.items():
                distribution[hour] = stats.get('errors', 0)

        return dict(distribution)

    def generate_traffic_report(self, threshold: int = 100) -> Dict:
        """Generate a traffic analysis report."""
        hourly_data = []
        spike_detected = False
        spike_info = None

        if self.analyzer:
            hourly_summary = self.analyzer.get_hourly_summary()
            for entry in hourly_summary:
                total = entry['total']
                hourly_data.append({
                    'hour': entry['hour'],
                    'count': total,
                    'is_spike': total > threshold
                })
                if total > threshold and not spike_detected:
                    spike_detected = True
                    spike_info = entry

        return {
            'total_hours': len(hourly_data),
            'spike_detected': spike_detected,
            'spike_info': spike_info,
            'hourly_data': hourly_data,
            'peak_hour': max(hourly_data, key=lambda x: x['count']) if hourly_data else None
        }
