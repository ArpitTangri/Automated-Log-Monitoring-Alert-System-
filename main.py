# main.py
"""
Log Monitor System - Main Entry Point

This module ties together all components of the log monitoring system:
- Log generation (simulator)
- Log watching and parsing (monitor)
- Alerting (alerts)
- Analytics (analytics)
- API endpoints (api)
"""

import sys
import os
import argparse
import signal
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import settings
from src.database.connection import init_database, create_tables
from src.database.models import Base
from src.monitor.watcher import LogWatcher
from src.alerts.manager import AlertManager, AlertSeverity
from src.alerts.rules import AlertRules
from src.analytics.analyzer import LogAnalyzer
from src.simulator.log_generator import LogGenerator
from src.simulator.continuous_simulator import ContinuousSimulator


class LogMonitorSystem:
    """Main system class that coordinates all components."""

    def __init__(self, log_file: str = None):
        self.log_file = log_file or settings.monitor.log_file_path
        self.running = False

        # Initialize components
        self.alert_manager = AlertManager(settings.alerts)
        self.alert_rules = AlertRules()
        self.analyzer = LogAnalyzer()
        self.watcher = None
        self.simulator = None

        # Ensure log directory exists
        Path(self.log_file).parent.mkdir(parents=True, exist_ok=True)

    def _setup_signal_handlers(self):
        """Set up signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            print("\nShutting down gracefully...")
            self.stop()

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def _on_log_entries(self, parsed_lines):
        """Callback for processing new log entries."""
        # Process with analyzer
        self.analyzer.process_batch(parsed_lines)

        # Check for alerts
        for entry in parsed_lines:
            level = entry.get('level', 'UNKNOWN')
            message = entry.get('message', '')

            matched_rules = self.alert_rules.check_log_for_alerts(level, message)

            for rule in matched_rules:
                self.alert_manager.trigger_alert(
                    alert_type=rule.alert_type,
                    message=f"{rule.description} - {message}",
                    severity=rule.thresholds[0].severity if rule.thresholds else AlertSeverity.MEDIUM,
                    source="log_monitor",
                    details={'level': level, 'message': message}
                )

            # Also evaluate rate-based rules
            current_metrics = {
                'error_count': sum(
                    1 for e in parsed_lines
                    if (e.get('level') or '').upper() in ('ERROR', 'CRITICAL', 'FATAL')
                ),
                'warning_count': sum(1 for e in parsed_lines if e.get('level') == 'WARNING'),
            }

            triggered = self.alert_rules.evaluate_rules(current_metrics)
            for rule in triggered:
                self.alert_manager.trigger_alert(
                    alert_type=rule.alert_type,
                    message=rule.description,
                    severity=rule.thresholds[0].severity if rule.thresholds else AlertSeverity.MEDIUM,
                    source="log_monitor"
                )

    def start(self, with_simulator: bool = False, rate: float = 1.0):
        """Start the log monitoring system."""
        self._setup_signal_handlers()

        # Initialize database
        print("Initializing database...")
        init_database()
        create_tables()

        # Create log watcher
        self.watcher = LogWatcher(
            self.log_file,
            poll_interval=settings.monitor.poll_interval
        )
        self.watcher.register_callback(self._on_log_entries)

        # Start simulator if requested
        if with_simulator:
            print(f"Starting log simulator at {rate} logs/second...")
            self.simulator = ContinuousSimulator(log_file=self.log_file, rate=rate)
            self.simulator.start()

        # Start watcher
        print(f"Starting log watcher on {self.log_file}...")
        self.running = True
        self.watcher.start()

    def stop(self):
        """Stop the log monitoring system."""
        self.running = False

        if self.simulator:
            print("Stopping simulator...")
            self.simulator.stop()

        if self.watcher:
            print("Stopping watcher...")
            self.watcher.stop()

        print("System stopped.")

    def generate_sample_logs(self, count: int = 100):
        """Generate sample logs to the log file."""
        print(f"Generating {count} sample logs...")
        generator = LogGenerator()
        lines = generator.generate_batch(count, self.log_file)
        print(f"Generated {len(lines)} logs to {self.log_file}")
        return lines


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Log Monitor System")
    parser.add_argument(
        '--log-file',
        default='logs/app.log',
        help='Path to log file (default: logs/app.log)'
    )
    parser.add_argument(
        '--simulate',
        action='store_true',
        help='Start with continuous log generation'
    )
    parser.add_argument(
        '--rate',
        type=float,
        default=1.0,
        help='Logs per second when simulating (default: 1.0)'
    )
    parser.add_argument(
        '--generate',
        type=int,
        metavar='N',
        help='Generate N sample logs and exit'
    )
    parser.add_argument(
        '--test',
        action='store_true',
        help='Run a quick test of the log generator'
    )

    args = parser.parse_args()

    system = LogMonitorSystem(log_file=args.log_file)

    if args.test:
        # Quick test of log generation
        print("Testing log generator...")
        generator = LogGenerator()
        for i in range(5):
            print(generator.generate_log_line().strip())
        return

    if args.generate:
        system.generate_sample_logs(args.generate)
        return

    if args.simulate:
        print(f"Starting in simulation mode at {args.rate} logs/second...")
        print("Press Ctrl+C to stop.")
        try:
            system.start(with_simulator=True, rate=args.rate)
        except KeyboardInterrupt:
            system.stop()
    else:
        print("Starting in watch mode...")
        print("Press Ctrl+C to stop.")
        try:
            system.start(with_simulator=False)
        except KeyboardInterrupt:
            system.stop()


if __name__ == "__main__":
    main()
