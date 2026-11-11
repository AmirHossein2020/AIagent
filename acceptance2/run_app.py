"""Run one real-provider generation from an app directory.

Usage: from acceptance2/<app>, run
    ../../venv/Scripts/python.exe ../run_app.py "<request>"

The repository root is put on sys.path explicitly so the run does not need a
PYTHONPATH that would shadow Django's generated `config` package.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.orchestrator import Orchestrator  # noqa: E402


def main():
    prompt = " ".join(sys.argv[1:]).strip()
    if not prompt:
        print("A project request is required.")
        return 2
    return 0 if Orchestrator().build_project(prompt) else 1


if __name__ == "__main__":
    sys.exit(main())
