# tests/test_monitor.py
import unittest
import tempfile
import time
import os
from pathlib import Path

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.monitor.watcher import LogWatcher


class TestLogWatcher(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures."""
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log')
        self.temp_file_path = self.temp_file.name
        self.temp_file.close()

    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.temp_file_path):
            os.unlink(self.temp_file_path)

    def test_watcher_initialization(self):
        """Test that LogWatcher initializes correctly."""
        watcher = LogWatcher(self.temp_file_path, poll_interval=0.5)
        self.assertEqual(watcher.log_file, Path(self.temp_file_path))
        self.assertEqual(watcher.poll_interval, 0.5)
        self.assertFalse(watcher._running)

    def test_parse_log_line_standard_format(self):
        """Test parsing standard format log lines."""
        watcher = LogWatcher(self.temp_file_path)
        line = "[2024-01-15 10:30:45] [INFO] Test message"
        parsed = watcher._parse_log_line(line, 1)

        self.assertIsNotNone(parsed)
        self.assertEqual(parsed['level'], 'INFO')
        self.assertEqual(parsed['message'], 'Test message')
        self.assertEqual(parsed['line_number'], 1)

    def test_parse_log_line_error(self):
        """Test parsing ERROR level log lines."""
        watcher = LogWatcher(self.temp_file_path)
        line = "[2024-01-15 10:30:45] [ERROR] Connection failed"
        parsed = watcher._parse_log_line(line, 5)

        self.assertIsNotNone(parsed)
        self.assertEqual(parsed['level'], 'ERROR')
        self.assertIn('Connection failed', parsed['message'])

    def test_detect_level(self):
        """Test automatic level detection from log lines."""
        watcher = LogWatcher(self.temp_file_path)

        self.assertEqual(watcher._detect_level("This is an ERROR message"), 'ERROR')
        self.assertEqual(watcher._detect_level("This is a WARNING message"), 'WARNING')
        self.assertEqual(watcher._detect_level("This is an INFO message"), 'INFO')
        self.assertEqual(watcher._detect_level("This is a DEBUG message"), 'DEBUG')
        self.assertEqual(watcher._detect_level("Random text without level"), 'UNKNOWN')

    def test_read_new_lines(self):
        """Test reading new lines from log file."""
        with open(self.temp_file_path, 'w') as f:
            f.write("[2024-01-15 10:30:45] [INFO] First line\n")
            f.write("[2024-01-15 10:30:46] [INFO] Second line\n")

        watcher = LogWatcher(self.temp_file_path)
        watcher._last_position = 0

        lines = watcher._read_new_lines()
        self.assertEqual(len(lines), 2)
        self.assertIn('First line', lines[0])
        self.assertIn('Second line', lines[1])

    def test_callback_registration(self):
        """Test that callbacks can be registered and called."""
        watcher = LogWatcher(self.temp_file_path)

        callback_results = []

        def test_callback(parsed_lines):
            callback_results.extend(parsed_lines)

        watcher.register_callback(test_callback)

        self.assertEqual(len(watcher._callbacks), 1)
        self.assertEqual(watcher._callbacks[0], test_callback)


if __name__ == '__main__':
    unittest.main()
