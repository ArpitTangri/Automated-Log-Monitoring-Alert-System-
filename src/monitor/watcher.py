# src/monitor/watcher.py
import os
import time
import re
from datetime import datetime
from typing import Callable, List, Optional
from pathlib import Path

class LogWatcher:
    def __init__(self, log_file: str, poll_interval: float = 1.0):
        self.log_file = Path(log_file)
        self.poll_interval = poll_interval
        self._last_position = 0
        self._running = False
        self._callbacks: List[Callable] = []

    def _get_last_line_number(self) -> int:
        if not self.log_file.exists():
            return 0
        with open(self.log_file, 'r', encoding='utf-8', errors='ignore') as f:
            return sum(1 for _ in f)

    def _read_new_lines(self):
        if not self.log_file.exists():
            return []

        with open(self.log_file, 'r', encoding='utf-8', errors='ignore') as f:
            f.seek(self._last_position)
            lines = f.readlines()
            self._last_position = f.tell()

        return lines

    def _parse_log_line(self, line: str, line_num: int) -> Optional[dict]:
        pattern = r'\[(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\]\s*\[(\w+)\]\s*(.*)'
        match = re.match(pattern, line.strip())

        if match:
            timestamp_str, level, message = match.groups()
            try:
                timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
            except:
                timestamp = datetime.now()
            return {
                'timestamp': timestamp,
                'level': level.upper(),
                'message': message.strip(),
                'line_number': line_num
            }

        # Fallback for non-standard format
        return {
            'timestamp': datetime.now(),
            'level': self._detect_level(line),
            'message': line.strip(),
            'line_number': line_num
        }

    def _detect_level(self, line: str) -> str:
        line_upper = line.upper()
        if 'ERROR' in line_upper or 'CRITICAL' in line_upper or 'FATAL' in line_upper:
            return 'ERROR'
        elif 'WARNING' in line_upper or 'WARN' in line_upper:
            return 'WARNING'
        elif 'INFO' in line_upper:
            return 'INFO'
        elif 'DEBUG' in line_upper:
            return 'DEBUG'
        return 'UNKNOWN'

    def register_callback(self, callback: Callable):
        self._callbacks.append(callback)

    def _notify_callbacks(self, parsed_lines: List[dict]):
        for callback in self._callbacks:
            try:
                callback(parsed_lines)
            except Exception as e:
                print(f"Callback error: {e}")

    def start(self):
        self._running = True
        self._last_position = 0
        if self.log_file.exists():
            with open(self.log_file, 'r', encoding='utf-8', errors='ignore') as f:
                self._last_position = f.seek(0, 2)

        line_num = self._get_last_line_number()

        while self._running:
            new_lines = self._read_new_lines()
            if new_lines:
                parsed = []
                for line in new_lines:
                    if line.strip():
                        parsed.append(self._parse_log_line(line, line_num))
                        line_num += 1
                if parsed:
                    self._notify_callbacks(parsed)
            time.sleep(self.poll_interval)

    def stop(self):
        self._running = False
