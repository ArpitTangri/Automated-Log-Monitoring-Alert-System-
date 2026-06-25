# Automated Log Monitoring & Alert System

A comprehensive real-time log monitoring solution that provides pattern detection, alerting, and analytics capabilities. Built with Python, this system continuously monitors log files, detects anomalies, triggers alerts based on configurable rules, and provides actionable insights through a rich command-line interface and RESTful API.

## 🚀 Features

- **Real-time Log Monitoring**: Continuously watches log files for new entries with configurable polling intervals
- **Intelligent Pattern Detection**: Regex-based pattern matching for identifying critical events and anomalies
- **Flexible Alerting System**: Configurable alert rules with severity levels, deduplication, and multiple notification channels
- **Comprehensive Analytics**: Log aggregation, statistics, trending, and reporting capabilities
- **RESTful API**: Full-featured API for querying logs, alerts, and generating reports
- **Log Simulation**: Built-in log generator for testing and development
- **Database Persistence**: SQLite storage for log entries, alerts, and system metrics
- **Cross-platform Compatibility**: Works on Windows, macOS, and Linux
- **Extensible Architecture**: Modular design makes it easy to add new detectors, alert types, and integrations

## �️ Architecture

```
Automatic Log Monitoring & Alert System

A comprehensive real-time log monitoring solution that provides pattern detection, alerting, and analytics capabilities. Built with Python, this system continuously monitors log files, detects anomalies, triggers alerts based on configurable rules, and provides actionable insights through a rich command-line interface and RESTful API.

## 🚀 Features

- **Real-time Log Monitoring**: Continuously watches log files for new entries with configurable polling intervals
- **Intelligent Pattern Detection**: Regex-based pattern matching for identifying critical events and anomalies
- **Flexible Alerting System**: Configurable alert rules with severity levels, deduplication, and multiple notification channels
- **Comprehensive Analytics**: Log aggregation, statistics, trending, and reporting capabilities
- **RESTful API**: Full-featured API for querying logs, alerts, and generating reports
- **Log Simulation**: Built-in log generator for testing and development
- **Database Persistence**: SQLite storage for log entries, alerts, and system metrics
- **Cross-platform Compatibility**: Works on Windows, macOS, and Linux
- **Extensible Architecture**: Modular design makes it easy to add new detectors, alert types, and integrations

## 🏗️ Architecture

```
Automated Log Monitoring & Alert System
├── cli.py                 # Command-line interface entry point
├── main.py                # Main system orchestrator
├── src/                   # Source code modules
│   ├── api/               # FastAPI endpoints and routers
│   ├── alerts/            # Alert management and rule engine
│   ├── analytics/         # Log analysis and reporting
│   ├── database/          # SQLAlchemy models and connection handling
│   ├── monitor/           # Log watching and pattern detection
│   └── simulator/         # Log generation for testing
├── config/                # Configuration settings
├── logs/                  # Generated log files (auto-created)
├── reports/               # Generated reports (auto-created)
└── requirements.txt       # Python dependencies
```

## 🛠️ Technology Stack

- **Language**: Python 3.8+
- **Framework**: 
  - Core: Custom-built monitoring engine
  - API: FastAPI for high-performance REST endpoints
  - CLI: Argparse-based command-line interface
- **Database**: SQLite with SQLAlchemy ORM
- **Concurrency**: Threading for simultaneous monitoring, simulation, and API serving
- **Configuration**: Python-dotenv for environment-based configuration
- **Testing**: Built-in log simulator for test data generation

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher
- pip package manager
- (Optional) Virtual environment tool (venv, virtualenv, or conda)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/automated-log-monitoring-alert-system.git
   cd automated-log-monitoring-alert-system
   ```

2. **Create and activate a virtual environment (recommended)**
   ```bash
   # Using venv
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Or using conda
   conda create -n log-monitor python=3.9
   conda activate log-monitor
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the system**
   ```bash
   # Create necessary directories
   mkdir -p logs reports
   
   # Run initial database setup (done automatically on first run)
   python main.py --generate 10
   ```

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher
- pip package manager
- (Optional) Virtual environment tool (venv, virtualenv, or conda)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/automated-log-monitoring-alert-system.git
   cd automated-log-monitoring-alert-system
   ```

2. **Create and activate a virtual environment (recommended)**
   ```bash
   # Using venv
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   
   # Or using conda
   conda create -n log-monitor python=3.9
   conda activate log-monitor
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the system**
   ```bash
   # Create necessary directories
   mkdir -p logs reports
   
   # Run initial database setup (done automatically on first run)
   python main.py --generate 10
   ```

### Usage Examples

#### 1. Generate Sample Logs
```bash
# Generate 50 sample log entries
python main.py --generate 50

# Generate logs to a custom file
python main.py --generate 100 --log-file /var/log/custom-app.log
```

#### 2. Monitor Log Files
```bash
# Monitor default log file (logs/app.log)
python cli.py monitor

# Monitor custom log file with specific poll interval
python cli.py monitor -f /var/log/application.log -p 2.0
```

#### 3. Simulate Continuous Log Generation
```bash
# Generate logs at 5 lines per second
python cli.py simulate -r 5

# Generate logs to custom file at 10 lines/sec
python cli.py simulate -o /tmp/test.log -r 10
```

#### 4. Start API Server
```bash
# Start API server on default port 8000
python cli.py server

# Start on custom host and port
python cli.py server --host 0.0.0.0 --port 8080
```

#### 5. Generate Reports
```bash
# Generate daily summary report
python cli.py report -t daily

# Generate weekly report
python cli.py report -t weekly
```

### API Endpoints

Once the API server is running, you can access:

- `GET /` - API information and available endpoints
- `GET /health` - Health check endpoint
- `GET /logs?level=ERROR&limit=100` - Query logs with filtering
- `GET /logs/stats` - Get log statistics and trends
- `GET /alerts?resolved=false` - Get active alerts
- `GET /reports/summary` - Get summary report
- `POST /alerts/{id}/resolve` - Resolve an alert
- `GET /metrics` - System metrics (if enabled endpoints

## 📖 Configuration

Configuration can be customized through environment variables or by modifying the `config/settings.py` file.

### Key Settings
```python
# Monitor settings
LOG_FILE_PATH = "logs/app.log"
POLL_INTERVAL = 1.0  # seconds

# Alert settings
ALERT_COOLDOWN = 300  # seconds between similar alerts
ALERT_DEDUPLICATION_WINDOW = 60  # seconds

# Simulation settings
DEFAULT_SIMULATION_RATE = 1.0  # logs per second

# API settings
API_HOST = "127.0.0.1"
API_PORT = 8000

# Database settings
DATABASE_URL = "sqlite:///logs.db"
```

### Environment Variables
You can override settings using environment variables:
```bash
export LOG_FILE_PATH="/var/log/myapp.log"
export POLL_INTERVAL=2.0
export API_HOST="0.0.0.0"
```

## 🧩 Components

### Core Modules

#### Monitor (`src/monitor/`)
- `LogWatcher`: Watches file system for changes using polling
- `PatternDetector`: Regex-based pattern matching engine
- Log normalization and parsing utilities

#### Alerts (`src/alerts/`)
- `AlertManager`: Handles alert creation, deduplication, and storage
- `AlertRules`: Configurable rule engine for alert generation
- `AlertSeverity`: Enum for alert levels (INFO, LOW, MEDIUM, HIGH, CRITICAL)

#### Analytics (`src/analytics/`)
- `LogAnalyzer`: Processes log entries for statistics and trends
- `ReportGenerator`: Creates summary reports (daily, weekly, custom)

#### API (`src/api/`)
- FastAPI application with routers for logs, alerts, and reports
- Automatic OpenAPI/Swagger documentation at `/docs`

#### Simulator (`src/simulator/`)
- `LogGenerator`: Creates realistic log entries with various levels
- `ContinuousSimulator`: Generates logs at a specified rate

#### Database (`src/database/`)
- SQLAlchemy models for `LogEntry`, `Alert`, and system metadata
- Connection handling and session management

## 📊 Sample Output

### Log Entry Format
```
2024-01-15 10:30:45,123 - INFO - User john.doe logged in successfully from 192.168.1.100
2024-01-15 10:31:22,456 - ERROR - Database connection failed: Connection timeout
2024-01-15 10:32:01,789 - WARN - High memory usage detected: 85%
```

### Alert Types
- Pattern-based alerts (matched regex patterns)
- Rate-based alerts (error frequency thresholds)
- Custom alerts from external integrations

## 🔧 Development

### Running Tests
```bash
# Run the built-in test suite
python main.py --test

# Run with pytest (if you add tests)
pytest tests/
```

### Code Style
- Follows PEP 8 guidelines
- Type hints where beneficial
- Modular, testable components

### Adding New Features
1. **New Pattern Detector**: Add regex patterns to `src/monitor/patterns.py`
2. **New Alert Type**: Extend `AlertRules` in `src/alerts/rules.py`
3. **New API Endpoint**: Add router in `src/api/` and register in `src/api/app.py`
4. **New Log Format**: Enhance parser in `src/monitor/parser.py`

## 📈 Performance

- **Memory Efficient**: Designed for long-running processes with minimal memory footprint
- **Scalable**: Can handle high-volume log streams through configurable batching
- **Low Overhead**: Monitoring adds minimal CPU usage when idle
- **Persistent Storage**: SQLite efficiently handles years of log data

## 🛡️ Security

- No hardcoded credentials or secrets
- Alert data stored locally unless explicitly configured otherwise
- API can be bound to localhost only for internal use
- Input validation on all API endpoints
- Safe file system operations with path validation

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Please ensure your code follows the existing style and includes appropriate tests.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Python community for excellent standard library and packages
- FastAPI team for high-performance API framework
- SQLite team for reliable embedded database
- Regex community for pattern matching excellence
- Open source logging frameworks for inspiration
- All contributors who have helped improve this system

## 📞 Support

For questions, issues, or feature requests:
- Open an issue on GitHub
- Contact the maintainers through the repository
- Check the documentation for troubleshooting tips

---

*Built with ❤️ for DevOps, SRE, and engineering teams who need reliable log monitoring and alerting.*