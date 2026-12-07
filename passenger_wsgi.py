import os
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
VENV_PYTHON = PROJECT_DIR / "venv" / "bin" / "python3"

# Passenger запускает системный Python; перезапускаемся в виртуальном окружении
if VENV_PYTHON.exists() and not os.environ.get("RHETORIC_IN_VENV"):
    os.environ["RHETORIC_IN_VENV"] = "1"
    os.execl(str(VENV_PYTHON), str(VENV_PYTHON), *sys.argv)

sys.path.insert(0, str(PROJECT_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
