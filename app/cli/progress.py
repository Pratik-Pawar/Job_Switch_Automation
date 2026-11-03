"""Thread-safe progress tracking and terminal progress-bar rendering."""

from threading import Lock


_counter_lock = Lock()
_completed_jobs = 0


def reset_progress() -> None:
    """Reset the process-wide completed-job counter for a new assessment run."""
    global _completed_jobs
    with _counter_lock:
        _completed_jobs = 0


def increment_completed_jobs() -> int:
    """Atomically increment and return the process-wide completion counter."""
    global _completed_jobs
    with _counter_lock:
        _completed_jobs += 1
        return _completed_jobs


def get_completed_jobs() -> int:
    """Return a thread-safe snapshot of the process-wide completion counter."""
    with _counter_lock:
        return _completed_jobs


def render_progress(completed: int, total: int, width: int = 30) -> str:
    """Render a single-line terminal progress bar."""
    fraction = 1.0 if total == 0 else min(completed / total, 1.0)
    filled = int(width * fraction)
    bar = "#" * filled + "-" * (width - filled)
    return f"[{bar}] {completed}/{total} jobs ({fraction:.0%})"
