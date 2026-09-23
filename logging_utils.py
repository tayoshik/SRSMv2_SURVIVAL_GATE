"""
SRSM v2.0 Logging Utilities Module

Utilities for logging training progress and statistics.
"""

import json
from pathlib import Path
from datetime import datetime


class TrainingLogger:
    """Logger for training metrics."""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / f"train_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
        self.metrics = []
    
    def log(self, iter_num: int, metrics: dict):
        """Log training metrics."""
        entry = {'iter': iter_num, 'timestamp': datetime.now().isoformat(), **metrics}
        self.metrics.append(entry)
        
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')
    
    def save_summary(self):
        """Save training summary."""
        summary_file = self.log_dir / "summary.json"
        with open(summary_file, 'w') as f:
            json.dumps({'num_entries': len(self.metrics), 'log_file': str(self.log_file)}, f, indent=2)


if __name__ == "__main__":
    print("Logging utilities module loaded successfully")
