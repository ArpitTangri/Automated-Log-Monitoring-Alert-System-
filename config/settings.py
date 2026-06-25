import os
from dataclasses import dataclass

@dataclass
class DatabaseConfig:
    host: str = "localhost"
    port: int = 3306
    user: str = "root"
    password: str = "password"
    database: str = "log_monitor"

@dataclass
class AlertConfig:
    email_enabled: bool = False
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    sender_email: str = ""
    sender_password: str = ""
    recipient_emails: list = None

    def __post_init__(self):
        if self.recipient_emails is None:
            self.recipient_emails = []

@dataclass
class LogMonitorConfig:
    log_file_path: str = "logs/app.log"
    poll_interval: float = 1.0
    error_patterns: list = None

    def __post_init__(self):
        if self.error_patterns is None:
            self.error_patterns = ["ERROR", "WARNING", "Exception", "CRITICAL", "FATAL"]

@dataclass
class Settings:
    database: DatabaseConfig = None
    alerts: AlertConfig = None
    monitor: LogMonitorConfig = None

    def __post_init__(self):
        if self.database is None:
            self.database = DatabaseConfig()
        if self.alerts is None:
            self.alerts = AlertConfig()
        if self.monitor is None:
            self.monitor = LogMonitorConfig()

# Global settings instance
settings = Settings()