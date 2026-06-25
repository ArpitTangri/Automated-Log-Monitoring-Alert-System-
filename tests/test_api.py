# tests/test_api.py
import unittest
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.api.endpoints import app
from fastapi.testclient import TestClient


class TestAPIEndpoints(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures."""
        self.client = TestClient(app)

    def test_root_endpoint(self):
        """Test the root endpoint returns correct information."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("message", data)
        self.assertIn("version", data)
        self.assertEqual(data["status"], "running")

    def test_health_endpoint(self):
        """Test the health check endpoint."""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("timestamp", data)

    def test_get_logs_endpoint(self):
        """Test getting logs with default parameters."""
        response = self.client.get("/logs")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("total", data)
        self.assertIn("limit", data)
        self.assertIn("offset", data)
        self.assertIn("logs", data)

    def test_get_logs_with_level_filter(self):
        """Test filtering logs by level."""
        response = self.client.get("/logs?level=ERROR")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        for log in data.get("logs", []):
            if log:
                self.assertEqual(log.get("level"), "ERROR")

    def test_get_logs_with_limit(self):
        """Test limiting number of logs returned."""
        response = self.client.get("/logs?limit=10")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertLessEqual(len(data.get("logs", [])), 10)

    def test_get_logs_with_offset(self):
        """Test offset parameter."""
        response = self.client.get("/logs?offset=5")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["offset"], 5)

    def test_get_log_stats_endpoint(self):
        """Test log statistics endpoint."""
        response = self.client.get("/logs/stats")
        self.assertEqual(response.status_code, 200)

        # When analytics is not initialized, returns error
        data = response.json()
        self.assertIn("error_rate_percent", data)

    def test_get_alerts_endpoint(self):
        """Test getting alerts."""
        response = self.client.get("/alerts")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("total", data)
        self.assertIn("alerts", data)

    def test_get_alerts_with_severity_filter(self):
        """Test filtering alerts by severity."""
        response = self.client.get("/alerts?severity=high")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("total", data)
        self.assertIn("alerts", data)

    def test_get_summary_report_endpoint(self):
        """Test summary report endpoint."""
        response = self.client.get("/reports/summary")
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertIn("total_logs", data)
        self.assertIn("by_level", data)

    def test_resolve_alert_not_found(self):
        """Test resolving a non-existent alert."""
        response = self.client.post("/alerts/99999/resolve")
        self.assertEqual(response.status_code, 404)


class TestAPIModels(unittest.TestCase):
    """Test API data models and responses."""

    def setUp(self):
        """Set up test fixtures."""
        self.client = TestClient(app)

    def test_logs_response_structure(self):
        """Test the structure of logs response."""
        response = self.client.get("/logs")
        data = response.json()

        self.assertIsInstance(data["total"], int)
        self.assertIsInstance(data["limit"], int)
        self.assertIsInstance(data["offset"], int)
        self.assertIsInstance(data["logs"], list)

    def test_health_response_structure(self):
        """Test the structure of health response."""
        response = self.client.get("/health")
        data = response.json()

        self.assertIsInstance(data["status"], str)
        self.assertIsInstance(data["timestamp"], str)


if __name__ == '__main__':
    unittest.main()
