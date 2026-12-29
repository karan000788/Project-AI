"""Starts the BookAnything API with uvicorn.

Usage:
    python run.py --reload
    python run.py --host 0.0.0.0
"""

import argparse

import uvicorn

from app.config import get_settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the BookAnything API server.")
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Restart the server when code changes (development).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind address.")
    args = parser.parse_args()

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=settings.port,
        reload=args.reload,
        log_level=settings.log_level,
    )


if __name__ == "__main__":
    main()
