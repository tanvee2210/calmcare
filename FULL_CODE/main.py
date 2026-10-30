#!/usr/bin/env python3
"""
CalmCare - Official Hackathon Entry Point (TalentAP Mega Hackathon 2026)
Problem Statement: H2 - Discharge Summary to Patient-Understandable Care Plan
Team ID: T1067 | Problem ID: H2 | Project: CalmCare

Single obvious entry point inside FULL_CODE/ per Rule 2:
  python main.py serve     - Start FastAPI backend server on port 8000
  python main.py pipeline  - Run H2 clinical extraction benchmark pipeline
  python main.py test      - Run all unit and integration test suites
  python main.py seed      - Initialize SQLite database and seed demo data
"""

import sys
import os
import argparse
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
BACKEND_DIR = HERE / "backend"
PIPELINE_DIR = HERE / "pipeline"

def run_seed():
    """Initializes schema and seeds demo accounts."""
    sys.path.insert(0, str(HERE / "db"))
    import seed
    seed.init_and_seed()

def run_serve(host: str = "127.0.0.1", port: int = 8000, reload: bool = True):
    """Starts the FastAPI backend application."""
    os.environ["PYTHONPATH"] = str(BACKEND_DIR)
    sys.path.insert(0, str(BACKEND_DIR))
    import uvicorn
    print(f"Starting CalmCare backend server on http://{host}:{port}...")
    uvicorn.run("app.main:app", host=host, port=port, reload=reload)

def run_pipeline():
    """Runs the H2 benchmark extraction and prediction generation pipeline."""
    script = PIPELINE_DIR / "scripts" / "make_submission.py"
    if script.exists():
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PIPELINE_DIR / "src")
        ret = subprocess.run([sys.executable, str(script)], env=env)
        return ret.returncode
    else:
        print(f"Pipeline script not found at {script}")
        return 1

def run_tests():
    """Executes the full test suite across backend and pipeline."""
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{BACKEND_DIR}{os.pathsep}{PIPELINE_DIR / 'src'}"
    
    print("\n=== Running Backend Tests ===")
    res1 = subprocess.run(
        [sys.executable, "-m", "pytest", str(BACKEND_DIR / "tests")],
        env=env
    )

    print("\n=== Running Pipeline Tests ===")
    res2 = subprocess.run(
        [sys.executable, "-m", "pytest", str(PIPELINE_DIR / "tests")],
        env=env
    )

    return res1.returncode or res2.returncode

def main():
    parser = argparse.ArgumentParser(
        description="CalmCare Unified CLI & System Entry Point (Rule 2)"
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Serve command
    serve_parser = subparsers.add_parser("serve", help="Run CalmCare backend server")
    serve_parser.add_argument("--host", default="127.0.0.1", help="Host interface")
    serve_parser.add_argument("--port", type=int, default=8000, help="Port number")
    serve_parser.add_argument("--no-reload", action="store_true", help="Disable reload")

    # Pipeline command
    subparsers.add_parser("pipeline", help="Run H2 care plan pipeline")

    # Test command
    subparsers.add_parser("test", help="Run test suites")

    # Seed command
    subparsers.add_parser("seed", help="Initialize and seed SQLite database")

    args = parser.parse_args()

    if args.command == "serve":
        run_serve(host=args.host, port=args.port, reload=not args.no_reload)
    elif args.command == "pipeline":
        sys.exit(run_pipeline())
    elif args.command == "test":
        sys.exit(run_tests())
    elif args.command == "seed":
        run_seed()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
