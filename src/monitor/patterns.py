# src/monitor/patterns.py
import re
from typing import List, Dict, Pattern, Optional
from dataclasses import dataclass
from enum import Enum


class AlertLevel(Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


@dataclass
class PatternRule:
    name: str
    pattern: Pattern
    alert_level: AlertLevel
    description: str
    category: str


class PatternDetector:
    def __init__(self):
        self._rules: List[PatternRule] = []
        self._compile_patterns()

    def _compile_patterns(self):
        # Error patterns
        self._rules.append(PatternRule(
            name="exception",
            pattern=re.compile(r'(?i)(exception|error|traceback|stack trace|fatal)'),
            alert_level=AlertLevel.HIGH,
            description="Application exception or error",
            category="errors"
        ))

        self._rules.append(PatternRule(
            name="critical_error",
            pattern=re.compile(r'(?i)(critical|fatal|crash|panic)'),
            alert_level=AlertLevel.CRITICAL,
            description="Critical system error",
            category="errors"
        ))

        self._rules.append(PatternRule(
            name="null_pointer",
            pattern=re.compile(r'(?i)(null.*pointer|npe|nil.*reference|undefined.*property)'),
            alert_level=AlertLevel.HIGH,
            description="Null pointer or nil reference error",
            category="errors"
        ))

        self._rules.append(PatternRule(
            name="timeout_error",
            pattern=re.compile(r'(?i)(timeout|timed?\s*out|connection.*refused|deadline.*exceeded)'),
            alert_level=AlertLevel.MEDIUM,
            description="Timeout or connection error",
            category="errors"
        ))

        # Warning patterns
        self._rules.append(PatternRule(
            name="memory_warning",
            pattern=re.compile(r'(?i)(high\s*memory|memory\s*warning|low\s*memory|out\s*of\s*memory|oom|heap\s*overflow)'),
            alert_level=AlertLevel.HIGH,
            description="Memory resource warning",
            category="warnings"
        ))

        self._rules.append(PatternRule(
            name="cpu_warning",
            pattern=re.compile(r'(?i)(high\s*cpu|cpu\s*spike|cpu\s*usage|load\s*average)'),
            alert_level=AlertLevel.MEDIUM,
            description="CPU resource warning",
            category="warnings"
        ))

        self._rules.append(PatternRule(
            name="deprecation_warning",
            pattern=re.compile(r'(?i)(deprecated|deprecation|will\s*be\s*removed|end\s*of\s*life)'),
            alert_level=AlertLevel.LOW,
            description="Deprecated feature usage",
            category="warnings"
        ))

        # Security/suspicious activity patterns
        self._rules.append(PatternRule(
            name="authentication_failure",
            pattern=re.compile(r'(?i)(authentication\s*fail|login\s*fail|invalid\s*credential|unauthorized|access\s*denied|permission\s*denied)'),
            alert_level=AlertLevel.HIGH,
            description="Authentication or authorization failure",
            category="security"
        ))

        self._rules.append(PatternRule(
            name="sql_injection",
            pattern=re.compile(r"(?i)(sql\s*injection|'.*or.*'.*=|union\s*select|1\s*=\s*1)"),
            alert_level=AlertLevel.CRITICAL,
            description="Potential SQL injection attempt",
            category="security"
        ))

        self._rules.append(PatternRule(
            name="xss_attempt",
            pattern=re.compile(r'(?i)(<script|javascript:|onerror=|onclick=|<img.*src=)', re.IGNORECASE),
            alert_level=AlertLevel.CRITICAL,
            description="Potential XSS attack attempt",
            category="security"
        ))

        self._rules.append(PatternRule(
            name="path_traversal",
            pattern=re.compile(r'(?i)(\.\./|\.\.\\|%2e%2e|directory\s*traversal)'),
            alert_level=AlertLevel.CRITICAL,
            description="Potential path traversal attack",
            category="security"
        ))

        self._rules.append(PatternRule(
            name="brute_force",
            pattern=re.compile(r'(?i)(too\s*many\s*attempts|rate\s*limit|brute\s*force|repeated\s*failures)'),
            alert_level=AlertLevel.HIGH,
            description="Potential brute force attack",
            category="security"
        ))

        self._rules.append(PatternRule(
            name="suspicious_ip",
            pattern=re.compile(r'(?i)(blocked\s*ip|blacklisted|malicious|suspicious\s*ip|threat\s*detected)'),
            alert_level=AlertLevel.CRITICAL,
            description="Suspicious IP or threat detected",
            category="security"
        ))

        self._rules.append(PatternRule(
            name="data_exfiltration",
            pattern=re.compile(r'(?i)(large\s*data\s*transfer|mass\s*download|data\s*exfiltration|unusual\s*traffic)'),
            alert_level=AlertLevel.HIGH,
            description="Potential data exfiltration",
            category="security"
        ))

        # Performance patterns
        self._rules.append(PatternRule(
            name="slow_query",
            pattern=re.compile(r'(?i)(slow\s*query|query\s*timeout|long\s*running\s*query|performance\s*issue)'),
            alert_level=AlertLevel.MEDIUM,
            description="Database performance issue",
            category="performance"
        ))

        self._rules.append(PatternRule(
            name="latency_spike",
            pattern=re.compile(r'(?i)(high\s*latency|latency\s*spike|response\s*time\s*high|slow\s*response)'),
            alert_level=AlertLevel.MEDIUM,
            description="Service latency issue",
            category="performance"
        ))

        # System patterns
        self._rules.append(PatternRule(
            name="disk_space_low",
            pattern=re.compile(r'(?i)(disk\s*space|storage\s*low|no\s*space|disk\s*full|partition\s*full)'),
            alert_level=AlertLevel.HIGH,
            description="Low disk space warning",
            category="system"
        ))

        self._rules.append(PatternRule(
            name="service_down",
            pattern=re.compile(r'(?i)(service\s*down|server\s*down|host\s*unreachable|connection\s*lost|instance\s*fail)'),
            alert_level=AlertLevel.CRITICAL,
            description="Service or server unavailable",
            category="system"
        ))

        self._rules.append(PatternRule(
            name="health_check_fail",
            pattern=re.compile(r'(?i)(health\s*check\s*fail|liveness\s*fail|readiness\s*fail|unhealthy)'),
            alert_level=AlertLevel.HIGH,
            description="Health check failure",
            category="system"
        ))

    def detect(self, message: str) -> List[Dict]:
        """Detect patterns in a log message and return matching rules."""
        matches = []
        for rule in self._rules:
            if rule.pattern.search(message):
                matches.append({
                    'name': rule.name,
                    'alert_level': rule.alert_level.value,
                    'description': rule.description,
                    'category': rule.category
                })
        return matches

    def detect_batch(self, messages: List[str]) -> Dict[str, List[Dict]]:
        """Detect patterns across multiple log messages."""
        results = {}
        for i, message in enumerate(messages):
            detected = self.detect(message)
            if detected:
                results[f"line_{i}"] = detected
        return results

    def get_rules_by_category(self, category: str) -> List[PatternRule]:
        """Get all rules in a specific category."""
        return [r for r in self._rules if r.category == category]

    def get_rules_by_level(self, level: AlertLevel) -> List[PatternRule]:
        """Get all rules at or above a specific alert level."""
        return [r for r in self._rules if r.alert_level.value <= level.value]
