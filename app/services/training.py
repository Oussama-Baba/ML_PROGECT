"""Run model training in a background thread so the admin page stays responsive."""
import threading
from datetime import datetime

from ml.pipeline import train_all

status = {"running": False, "step": "", "started": None, "finished": None, "error": None}
_lock = threading.Lock()


def start_training() -> bool:
    with _lock:
        if status["running"]:
            return False
        status.update(running=True, step="Starting", started=datetime.now().isoformat(timespec="seconds"),
                      finished=None, error=None)

    def job():
        try:
            train_all(progress=lambda m: status.update(step=m))
        except Exception as exc:  # noqa: BLE001 - shown to the admin
            status["error"] = str(exc)
        finally:
            status.update(running=False, finished=datetime.now().isoformat(timespec="seconds"))

    threading.Thread(target=job, daemon=True).start()
    return True
