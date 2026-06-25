# tests/test_alerts.py
import unittest
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.alerts.manager import AlertManager, AlertSeverity
from src.alerts.rules import AlertRules, AlertRule, AlertThreshold, MetricCondition


class TestAlertManager(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures."""
        self.manager = AlertManager()

    def test_manager_initialization(self):
        """Test that AlertManager initializes correctly."""
        self.assertEqual(len(self.manager._alert_history), 0)
        self.assertEqual(self.manager._suppression_window, 300)

    def test_console_alert(self):
        """Test that console alerts are printed without error."""
        # Should not raise any exceptions
        self.manager.send_console_alert(
            "Test alert message",
            AlertSeverity.MEDIUM,
            "test_alert"
        )
        # Alert history should contain the alert
        self.assertEqual(len(self.manager._alert_history), 1)
        self.assertEqual(self.manager._alert_history[0]['type'], "test_alert")
        self.assertEqual(self.manager._alert_history[0]['severity'], AlertSeverity.MEDIUM)

    def test_alert_suppression(self):
        """Test that duplicate alerts are suppressed within the time window."""
        alert_type = "suppressed_test"

        # First alert should not be suppressed
        self.manager.trigger_alert(
            alert_type=alert_type,
            message="First alert",
            severity=AlertSeverity.LOW,
            source="test"
        )

        # Second alert within suppression window should be suppressed
        result = self.manager._should_suppress(alert_type)
        self.assertTrue(result)

    def test_alert_history_tracking(self):
        """Test that alerts are added to history."""
        initial_count = len(self.manager._alert_history)

        self.manager.trigger_alert(
            alert_type="history_test",
            message="Test message",
            severity=AlertSeverity.HIGH,
            source="test"
        )

        self.assertEqual(len(self.manager._alert_history), initial_count + 1)
        latest = self.manager._alert_history[-1]
        self.assertEqual(latest['type'], "history_test")
        self.assertEqual(latest['message'], "Test message")


class TestAlertRules(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures."""
        self.rules = AlertRules()

    def test_rules_initialization(self):
        """Test that AlertRules initializes with default rules."""
        self.assertGreater(len(self.rules._rules), 0)

        # Check that default rules exist
        self.assertIn("error_rate", self.rules._rules)
        self.assertIn("warning_rate", self.rules._rules)
        self.assertIn("memory_usage", self.rules._rules)

    def test_add_and_remove_rule(self):
        """Test adding and removing custom rules."""
        new_rule = AlertRule(
            name="Custom Rule",
            alert_type="custom_rule",
            description="A custom test rule"
        )

        self.rules.add_rule(new_rule)
        self.assertIsNotNone(self.rules.get_rule("custom_rule"))

        self.rules.remove_rule("custom_rule")
        self.assertIsNone(self.rules.get_rule("custom_rule"))

    def test_enable_disable_rule(self):
        """Test enabling and disabling rules."""
        error_rule = self.rules.get_rule("error_rate")
        self.assertTrue(error_rule.enabled)

        self.rules.enable_rule("error_rate", enabled=False)
        self.assertFalse(error_rule.enabled)

        self.rules.enable_rule("error_rate", enabled=True)
        self.assertTrue(error_rule.enabled)

    def test_record_metric(self):
        """Test recording metrics."""
        initial_count = len(self.rules._metrics_buffer.get("test_metric", []))

        self.rules.record_metric("test_metric", 1.0)
        self.assertEqual(len(self.rules._metrics_buffer["test_metric"]), initial_count + 1)

    def test_get_metric_count(self):
        """Test getting metric counts within a window."""
        self.rules.record_metric("error_count", 1.0)
        self.rules.record_metric("error_count", 2.0)

        count = self.rules.get_metric_count("error_count", window_seconds=60)
        self.assertEqual(count, 2)

    def test_evaluate_rules(self):
        """Test rule evaluation."""
        current_metrics = {
            "error_count": 15,  # Above default threshold of 10
            "warning_count": 20,  # Below default threshold of 25
            "memory_percent": 90,  # Above default threshold of 85
            "cpu_percent": 50  # Below default threshold of 90
        }

        triggered = self.rules.evaluate_rules(current_metrics)

        # Should trigger error_rate (error_count > 10) and memory_usage (memory > 85)
        triggered_types = [rule.alert_type for rule in triggered]
        self.assertIn("error_rate", triggered_types)
        self.assertIn("memory_usage", triggered_types)

    def test_check_log_for_alerts(self):
        """Test checking logs against alert rules."""
        matched = self.rules.check_log_for_alerts("ERROR", "Something went wrong")
        # Should not match any rules just by having ERROR level
        self.assertEqual(len(matched), 0)


if __name__ == '__main__':
    unittest.main()
