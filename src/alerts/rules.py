# src/alerts/rules.py
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum

from .manager import AlertSeverity


class MetricCondition(Enum):
    ABOVE = "above"
    BELOW = "below"
    EQUALS = "equals"
    CONTAINS = "contains"


@dataclass
class AlertThreshold:
    """Defines a threshold for triggering alerts."""
    metric: str
    condition: MetricCondition
    value: float
    severity: AlertSeverity
    description: str = ""
    window_seconds: int = 60  # Time window for calculating metric


@dataclass
class AlertRule:
    """Defines an alert rule with thresholds and actions."""
    name: str
    alert_type: str
    description: str = ""
    enabled: bool = True
    thresholds: List[AlertThreshold] = field(default_factory=list)
    cooldown_seconds: int = 300  # Suppression after alert fires
    actions: List[str] = field(default_factory=list)  # 'console', 'email', 'db'
    last_triggered: Optional[datetime] = None


class AlertRules:
    """Manages alert rules and evaluates conditions."""

    # Default thresholds
    DEFAULT_ERROR_RATE_THRESHOLD = 10  # errors per minute
    DEFAULT_WARNING_RATE_THRESHOLD = 25  # warnings per minute
    DEFAULT_MEMORY_THRESHOLD = 85  # percent
    DEFAULT_CPU_THRESHOLD = 90  # percent

    def __init__(self):
        self._rules: Dict[str, AlertRule] = {}
        self._metrics_buffer: Dict[str, List[datetime]] = {}
        self._setup_default_rules()

    def _setup_default_rules(self):
        """Initialize default alert rules."""
        # Error rate rule
        self.add_rule(AlertRule(
            name="High Error Rate",
            alert_type="error_rate",
            description="Triggers when error rate exceeds threshold",
            thresholds=[
                AlertThreshold(
                    metric="error_count",
                    condition=MetricCondition.ABOVE,
                    value=self.DEFAULT_ERROR_RATE_THRESHOLD,
                    severity=AlertSeverity.HIGH,
                    description="Error rate exceeds 10/min",
                    window_seconds=60
                )
            ],
            cooldown_seconds=300,
            actions=['console', 'email', 'db']
        ))

        # Warning rate rule
        self.add_rule(AlertRule(
            name="High Warning Rate",
            alert_type="warning_rate",
            description="Triggers when warning rate exceeds threshold",
            thresholds=[
                AlertThreshold(
                    metric="warning_count",
                    condition=MetricCondition.ABOVE,
                    value=self.DEFAULT_WARNING_RATE_THRESHOLD,
                    severity=AlertSeverity.MEDIUM,
                    description="Warning rate exceeds 25/min",
                    window_seconds=60
                )
            ],
            cooldown_seconds=300,
            actions=['console', 'db']
        ))

        # Memory usage rule
        self.add_rule(AlertRule(
            name="High Memory Usage",
            alert_type="memory_usage",
            description="Triggers when memory usage exceeds threshold",
            thresholds=[
                AlertThreshold(
                    metric="memory_percent",
                    condition=MetricCondition.ABOVE,
                    value=self.DEFAULT_MEMORY_THRESHOLD,
                    severity=AlertSeverity.HIGH,
                    description="Memory usage exceeds 85%",
                    window_seconds=0
                )
            ],
            cooldown_seconds=600,
            actions=['console', 'email', 'db']
        ))

        # CPU usage rule
        self.add_rule(AlertRule(
            name="High CPU Usage",
            alert_type="cpu_usage",
            description="Triggers when CPU usage exceeds threshold",
            thresholds=[
                AlertThreshold(
                    metric="cpu_percent",
                    condition=MetricCondition.ABOVE,
                    value=self.DEFAULT_CPU_THRESHOLD,
                    severity=AlertSeverity.MEDIUM,
                    description="CPU usage exceeds 90%",
                    window_seconds=0
                )
            ],
            cooldown_seconds=600,
            actions=['console', 'db']
        ))

        # Critical error detection
        self.add_rule(AlertRule(
            name="Critical Error",
            alert_type="critical_error",
            description="Triggers on critical error messages",
            thresholds=[
                AlertThreshold(
                    metric="log_level",
                    condition=MetricCondition.EQUALS,
                    value=3,  # Assuming CRITICAL level
                    severity=AlertSeverity.CRITICAL,
                    description="Critical log level detected",
                    window_seconds=0
                )
            ],
            cooldown_seconds=60,
            actions=['console', 'email', 'db']
        ))

    def add_rule(self, rule: AlertRule):
        """Add an alert rule."""
        self._rules[rule.alert_type] = rule

    def remove_rule(self, alert_type: str):
        """Remove an alert rule by type."""
        if alert_type in self._rules:
            del self._rules[alert_type]

    def get_rule(self, alert_type: str) -> Optional[AlertRule]:
        """Get an alert rule by type."""
        return self._rules.get(alert_type)

    def enable_rule(self, alert_type: str, enabled: bool = True):
        """Enable or disable an alert rule."""
        if alert_type in self._rules:
            self._rules[alert_type].enabled = enabled

    def record_metric(self, metric: str, value: float, timestamp: datetime = None):
        """Record a metric value for threshold evaluation."""
        if timestamp is None:
            timestamp = datetime.now()

        if metric not in self._metrics_buffer:
            self._metrics_buffer[metric] = []

        self._metrics_buffer[metric].append(timestamp)

        # Clean old entries based on longest window
        self._cleanup_old_metrics(metric)

    def _cleanup_old_metrics(self, metric: str, max_window: int = 3600):
        """Remove metric entries older than max_window seconds."""
        if metric not in self._metrics_buffer:
            return

        cutoff = datetime.now() - timedelta(seconds=max_window)
        self._metrics_buffer[metric] = [
            ts for ts in self._metrics_buffer[metric]
            if ts > cutoff
        ]

    def get_metric_count(self, metric: str, window_seconds: int = 60) -> int:
        """Get count of metric occurrences within window."""
        if metric not in self._metrics_buffer:
            return 0

        cutoff = datetime.now() - timedelta(seconds=window_seconds)
        return sum(1 for ts in self._metrics_buffer[metric] if ts > cutoff)

    def evaluate_rules(self, current_metrics: Dict[str, float]) -> List[AlertRule]:
        """Evaluate all rules against current metrics and return triggered rules."""
        triggered = []

        for rule in self._rules.values():
            if not rule.enabled:
                continue

            # Check cooldown
            if rule.last_triggered:
                elapsed = (datetime.now() - rule.last_triggered).total_seconds()
                if elapsed < rule.cooldown_seconds:
                    continue

            # Check thresholds
            for threshold in rule.thresholds:
                metric_value = current_metrics.get(threshold.metric)

                if metric_value is None:
                    continue

                triggered_rule = self._evaluate_threshold(threshold, metric_value)
                if triggered_rule:
                    rule.last_triggered = datetime.now()
                    triggered.append(rule)
                    break

        return triggered

    def _evaluate_threshold(self, threshold: AlertThreshold, value: float) -> bool:
        """Evaluate a single threshold against a value."""
        if threshold.condition == MetricCondition.ABOVE:
            return value > threshold.value
        elif threshold.condition == MetricCondition.BELOW:
            return value < threshold.value
        elif threshold.condition == MetricCondition.EQUALS:
            return value == threshold.value
        elif threshold.condition == MetricCondition.CONTAINS:
            return threshold.value in str(value)

        return False

    def check_log_for_alerts(self, log_level: str, message: str) -> List[AlertRule]:
        """Check a log entry and return any matching alert rules."""
        matched = []

        # Map log levels to numeric values for comparison
        level_map = {
            'DEBUG': 0,
            'INFO': 1,
            'WARNING': 2,
            'ERROR': 3,
            'CRITICAL': 4
        }

        level_value = level_map.get(log_level.upper(), 0)

        for rule in self._rules.values():
            if not rule.enabled:
                continue

            # Check cooldown
            if rule.last_triggered:
                elapsed = (datetime.now() - rule.last_triggered).total_seconds()
                if elapsed < rule.cooldown_seconds:
                    continue

            for threshold in rule.thresholds:
                if threshold.condition == MetricCondition.EQUALS:
                    if threshold.metric == "log_level" and level_value == threshold.value:
                        rule.last_triggered = datetime.now()
                        matched.append(rule)
                        break
                elif threshold.condition == MetricCondition.CONTAINS:
                    if threshold.metric == "log_message" and threshold.value.lower() in message.lower():
                        rule.last_triggered = datetime.now()
                        matched.append(rule)
                        break

        return matched
