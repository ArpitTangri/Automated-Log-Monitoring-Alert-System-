# src/simulator/continuous_simulator.py
import threading
import time
from typing import Optional
from .log_generator import LogGenerator


class ContinuousSimulator:
    """Generates logs continuously in a background thread."""

    def __init__(self, log_file: Optional[str] = None, rate: float = 1.0):
        """
        Initialize the continuous simulator.

        Args:
            log_file: Path to output log file. If None, logs are generated but not written to file.
            rate: Logs per second to generate. Default is 1.0 (one log per second).
        """
        self.log_file = log_file
        self.rate = rate
        self.generator = LogGenerator()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    def _generate_loop(self):
        """Background loop that generates logs at the configured rate."""
        interval = 1.0 / self.rate if self.rate > 0 else 1.0

        while self._running:
            log_line = self.generator.generate_log_line()

            if self.log_file:
                try:
                    with open(self.log_file, 'a') as f:
                        f.write(log_line)
                except Exception as e:
                    print(f"Error writing to log file: {e}")

            time.sleep(interval)

    def start(self):
        """Start the continuous log generation in a background thread."""
        with self._lock:
            if self._running:
                return

            self._running = True
            self._thread = threading.Thread(target=self._generate_loop, daemon=True)
            self._thread.start()

    def stop(self):
        """Stop the continuous log generation."""
        with self._lock:
            self._running = False

            if self._thread:
                self._thread.join(timeout=5.0)
                self._thread = None

    def is_running(self) -> bool:
        """Check if the simulator is currently running."""
        with self._lock:
            return self._running

    def generate_single(self) -> str:
        """Generate a single log line without writing to file."""
        return self.generator.generate_log_line()
