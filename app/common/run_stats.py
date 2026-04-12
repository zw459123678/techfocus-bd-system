from contextlib import nullcontext
from threading import Lock
from typing import Dict


LOCK_KEY = '_lock'


def attach_run_stats_lock(run_stats: Dict) -> Dict:
    run_stats.setdefault(LOCK_KEY, Lock())
    return run_stats


def increment_run_stat(run_stats: Dict, key: str, delta: int = 1) -> int:
    lock = run_stats.get(LOCK_KEY)
    context = lock if lock is not None else nullcontext()
    with context:
        run_stats[key] = run_stats.get(key, 0) + delta
        return run_stats[key]
