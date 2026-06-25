# Log Monitor System

Real-time log monitoring with pattern detection, alerting, and analytics.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Generate test logs
python main.py --generate 50

# Start monitoring (in another terminal)
python cli.py monitor -f logs/app.log

# Start API server
python cli.py server --port 8000
```

## Project Structure

```
├── src/
│   ├── monitor/     # LogWatcher, PatternDetector
│   ├── alerts/       # AlertManager, AlertRules
│   ├── analytics/    # LogAnalyzer, ReportGenerator
│   ├── api/          # FastAPI endpoints
│   ├── database/     # SQLAlchemy models
│   └── simulator/    # Log generation
├── cli.py            # Command-line interface
├── main.py           # Main entry point
└── config/           # Configuration settings
```

## CLI Commands

- `python cli.py monitor -f logs/app.log` - Monitor a log file
- `python cli.py simulate -o logs/app.log -r 5` - Generate fake logs
- `python cli.py server --port 8000` - Start API server
- `python cli.py report -t daily` - Generate reports

## API Endpoints

- `GET /` - API info
- `GET /health` - Health check
- `GET /logs?level=ERROR` - Query logs
- `GET /logs/stats` - Log statistics
- `GET /alerts` - Query alerts
- `GET /reports/summary` - Summary report
- `POST /alerts/{id}/resolve` - Resolve alert