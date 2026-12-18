"""Run the full ETL: extract -> transform -> load.

Usage:
    python run_pipeline.py              # full pipeline
    python run_pipeline.py --skip-load  # only produce the cleaned CSV
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import load       # noqa: E402
import transform  # noqa: E402
from config import setup_logging  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Superstore ETL pipeline")
    parser.add_argument("--skip-load", action="store_true",
                        help="Stop after transform (no MySQL needed)")
    args = parser.parse_args()

    setup_logging()
    log = logging.getLogger("pipeline")

    log.info("Step 1/2: extract + transform")
    transform.main()

    if args.skip_load:
        log.info("--skip-load given, stopping before MySQL load")
        return

    log.info("Step 2/2: load")
    load.main()
    log.info("Pipeline finished successfully")


if __name__ == "__main__":
    main()
