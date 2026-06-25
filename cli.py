import argparse
import sys
import time
import os
from datetime import datetime

def cmd_monitor(args):
    from src.monitor import LogWatcher, PatternDetector
    from src.alerts import AlertManager, AlertSeverity
    from src.analytics import LogAnalyzer
    from src.database import LogEntry
    from src.database.connection import init_database, session_scope, create_tables

    create_tables()

    watcher = LogWatcher(args.log_file, poll_interval=args.poll)
    detector = PatternDetector()
    alert_manager = AlertManager()
    analyzer = LogAnalyzer()

    def on_new_logs(parsed_lines):
        for line in parsed_lines:
            level = line.get('level', 'UNKNOWN')

            with session_scope() as session:
                log_entry = LogEntry(
                    timestamp=line.get('timestamp'),
                    level=level,
                    message=line.get('message', ''),
                    source=args.log_file,
                    line_number=line.get('line_number')
                )
                session.add(log_entry)

            analyzer.process_log_entry(line)

            matches = detector.detect(line.get('message', ''))
            if matches:
                for pattern_name, pattern_info in matches.items():
                    severity = AlertSeverity.HIGH if level == 'ERROR' else AlertSeverity.MEDIUM
                    alert_manager.trigger_alert(
                        alert_type=pattern_name,
                        message=line.get('message', ''),
                        severity=severity,
                        source=args.log_file,
                        store_db=True
                    )

    watcher.register_callback(on_new_logs)
    print(f"Monitoring {args.log_file}...")
    print("Press Ctrl+C to stop")

    try:
        watcher.start()
    except KeyboardInterrupt:
        watcher.stop()
        print("\nStopped.")

def cmd_simulate(args):
    from src.simulator import ContinuousSimulator
    simulator = ContinuousSimulator(log_file=args.output, rate=args.rate)
    print(f"Generating logs at {args.rate} lines/sec to {args.output}")
    print("Press Ctrl+C to stop")

    try:
        simulator.start()
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        simulator.stop()
        print("\nStopped simulation.")

def cmd_server(args):
    import uvicorn
    from src.api import app
    print(f"Starting API server on {args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port)

def cmd_report(args):
    from src.analytics import ReportGenerator
    from src.database.connection import get_session
    from src.database import LogEntry
    from datetime import timedelta

    session = get_session()
    generator = ReportGenerator(session)

    if args.type == 'daily':
        report = generator.generate_daily_summary()
    else:
        report = generator.generate_weekly_report()

    print(report)
    session.close()

def main():
    parser = argparse.ArgumentParser(description='Log Monitor System')
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Monitor command
    monitor_parser = subparsers.add_parser('monitor', help='Monitor a log file')
    monitor_parser.add_argument('-f', '--file', dest='log_file', default='logs/app.log', help='Log file path')
    monitor_parser.add_argument('-p', '--poll', dest='poll', type=float, default=1.0, help='Poll interval (seconds)')
    monitor_parser.set_defaults(func=cmd_monitor)

    # Simulate command
    simulate_parser = subparsers.add_parser('simulate', help='Generate fake logs')
    simulate_parser.add_argument('-o', '--output', dest='output', default='logs/app.log', help='Output file')
    simulate_parser.add_argument('-r', '--rate', dest='rate', type=int, default=5, help='Lines per second')
    simulate_parser.set_defaults(func=cmd_simulate)

    # Server command
    server_parser = subparsers.add_parser('server', help='Start API server')
    server_parser.add_argument('--host', default='127.0.0.1', help='Host')
    server_parser.add_argument('--port', type=int, default=8000, help='Port')
    server_parser.set_defaults(func=cmd_server)

    # Report command
    report_parser = subparsers.add_parser('report', help='Generate reports')
    report_parser.add_argument('-t', '--type', dest='type', choices=['daily', 'weekly'], default='daily', help='Report type')
    report_parser.set_defaults(func=cmd_report)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    os.makedirs('logs', exist_ok=True)
    os.makedirs('reports', exist_ok=True)

    args.func(args)

if __name__ == '__main__':
    main()
