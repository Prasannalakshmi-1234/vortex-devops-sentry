"""
Launches the ADK Web UI for Vortex DevOps Sentry.
Run: .venv\Scripts\python.exe launch_web.py

Then open your browser at: http://localhost:8000
"""
from google.adk.cli.cli_tools_click import main

if __name__ == "__main__":
    main(["web", "app"])
