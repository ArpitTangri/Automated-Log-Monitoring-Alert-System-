# src/simulator/log_generator.py
import random
import datetime
from typing import List

class LogGenerator:
    def __init__(self):
        self.levels = ['INFO', 'WARNING', 'ERROR', 'DEBUG']
        self.weights = [60, 25, 10, 5]

        self.messages = {
            'INFO': [
                "User logged in successfully",
                "Request processed in {ms}ms",
                "Database query executed",
                "Cache hit for key: {key}",
                "API endpoint called: /api/{endpoint}",
                "Connection established",
                "Session created for user {user}",
                "File uploaded: {filename}",
                "Background job completed",
            ],
            'WARNING': [
                "High memory usage detected: {percent}%",
                "Slow query detected: {ms}ms",
                "Rate limit approaching for IP {ip}",
                "Deprecated API endpoint accessed",
                "Session near expiration",
                "Database connection pool low",
                "Cache miss rate increasing",
            ],
            'ERROR': [
                "Connection timeout after {ms}ms",
                "Failed to process request: {reason}",
                "Database connection failed",
                "Invalid input received: {input}",
                "NullPointerException at line {line}",
                "Authentication failed for user {user}",
                "API rate limit exceeded",
                "Disk space low: {percent}% remaining",
            ],
            'DEBUG': [
                "Entering function: {func}",
                "Variable state: {var}={value}",
                "Loop iteration {n}",
                "Condition evaluated: {cond}",
            ]
        }

    def _fill_template(self, template: str) -> str:
        replacements = {
            '{ms}': str(random.randint(10, 5000)),
            '{key}': ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=8)),
            '{endpoint}': random.choice(['users', 'orders', 'products', 'search', 'auth']),
            '{user}': f'user_{random.randint(1000, 9999)}',
            '{filename}': f'file_{random.randint(1, 100)}.pdf',
            '{percent}': str(random.randint(50, 95)),
            '{reason}': random.choice(['timeout', 'invalid data', 'network error']),
            '{input}': random.choice(['null', 'empty string', 'invalid format']),
            '{line}': str(random.randint(10, 1000)),
            '{ip}': f'{random.randint(1,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}',
            '{func}': random.choice(['processRequest', 'validateUser', 'calculateTotal']),
            '{var}': random.choice(['count', 'total', 'result', 'status']),
            '{value}': str(random.randint(0, 100)),
            '{cond}': random.choice(['true', 'false']),
            '{n}': str(random.randint(1, 1000)),
        }
        result = template
        for key, val in replacements.items():
            result = result.replace(key, val)
        return result

    def generate_log_line(self) -> str:
        level = random.choices(self.levels, weights=self.weights)[0]
        template = random.choice(self.messages[level])
        message = self._fill_template(template)
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"[{timestamp}] [{level}] {message}\n"

    def generate_batch(self, count: int, output_file: str = None):
        lines = []
        for _ in range(count):
            lines.append(self.generate_log_line())

        if output_file:
            with open(output_file, 'a') as f:
                f.writelines(lines)

        return lines
