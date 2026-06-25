# src/alerts/manager.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Dict
from enum import Enum

class AlertSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertManager:
    def __init__(self, config=None):
        self.config = config
        self._alert_history: List[Dict] = []
        self._suppression_window = 300  # 5 min suppression
        self._last_alerts: Dict[str, datetime] = {}

    def _should_suppress(self, alert_type: str) -> bool:
        if alert_type not in self._last_alerts:
            return False
        elapsed = (datetime.now() - self._last_alerts[alert_type]).seconds
        return elapsed < self._suppression_window

    def _mark_alert_sent(self, alert_type: str):
        self._last_alerts[alert_type] = datetime.now()

    def send_console_alert(self, message: str, severity: AlertSeverity, alert_type: str):
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        severity_str = severity.value.upper()
        symbols = {
            'critical': '[CRIT]',
            'high': '[HIGH]',
            'medium': '[WARN]',
            'low': '[INFO]'
        }
        symbol = symbols.get(severity.value, '[ALERT]')
        try:
            print(f"\n{symbol} [{timestamp}] [{severity_str}] {alert_type}")
            print(f"   {message}\n", flush=True)
        except UnicodeEncodeError:
            # Windows console can't always render non-ASCII — fall back to safe text
            safe = (message or '').encode('ascii', 'replace').decode('ascii')
            print(f"\n{symbol} [{timestamp}] [{severity_str}] {alert_type}")
            print(f"   {safe}\n", flush=True)

    def send_email_alert(self, subject: str, body: str) -> bool:
        if not self.config or not self.config.email_enabled:
            return False

        try:
            msg = MIMEMultipart()
            msg['From'] = self.config.sender_email
            msg['To'] = ', '.join(self.config.recipient_emails)
            msg['Subject'] = f"[LogMonitor] {subject}"

            msg.attach(MIMEText(body, 'plain'))

            server = smtplib.SMTP(self.config.smtp_host, self.config.smtp_port)
            server.starttls()
            server.login(self.config.sender_email, self.config.sender_password)
            server.send_message(msg)
            server.quit()
            return True
        except Exception as e:
            print(f"Email alert failed: {e}")
            return False

    def trigger_alert(self, alert_type: str, message: str, severity: AlertSeverity,
                      source: str = "system", details: Dict = None, store_db=None):
        if self._should_suppress(alert_type):
            print(f"[Suppressed] {alert_type}: {message}")
            return

        self._mark_alert_sent(alert_type)

        # Console alert
        self.send_console_alert(message, severity, alert_type)

        # Email alert for high severity
        if severity in [AlertSeverity.HIGH, AlertSeverity.CRITICAL]:
            email_body = f"""
Alert Type: {alert_type}
Severity: {severity.value.upper()}
Source: {source}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Message:
{message}

Details:
{details or 'N/A'}
"""
            self.send_email_alert(f"{severity.value.upper()}: {alert_type}", email_body)

        # Store in database
        if store_db:
            from src.database import AlertRecord
            from src.database.connection import session_scope
            with session_scope() as session:
                alert = AlertRecord(
                    alert_type=alert_type,
                    message=message,
                    severity=severity.value
                )
                session.add(alert)

        self._alert_history.append({
            'timestamp': datetime.now(),
            'type': alert_type,
            'message': message,
            'severity': severity
        })
