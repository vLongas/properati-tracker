"""CLI entry point: launch the Streamlit dashboard."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    """Spawn streamlit run for the dashboard app."""
    app_path = Path(__file__).parent.parent / "dashboard" / "app.py"
    port = os.getenv("DASHBOARD_PORT", "8501")
    cmd = [
        sys.executable, "-m", "streamlit", "run", str(app_path),
        "--server.port", port,
    ]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
