import logging
import os
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(BASE, "data", "raw")
LOG_FILE = os.path.join(BASE, "pipeline.log")
EXPECTED_CITIES = 40

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)

STEPS = [
    ("1. Extract (API to raw JSON)", "extract_airquality.py"),
    ("2. Clean (PySpark to Parquet)", "clean_airquality.py"),
    ("3. Summarise (PySpark to CSV)", "summarize_airquality.py"),
    ("4. Dashboard (HTML page)", "build_dashboard.py"),
]


def run_step(name, script):
    logging.info("START %s", name)
    start = time.time()
    result = subprocess.run(
        [sys.executable, os.path.join(BASE, script)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    seconds = time.time() - start
    for line in result.stdout.splitlines():
        if line.strip():
            logging.info("    %s", line)
    if result.returncode != 0:
        logging.error("FAILED %s after %.0f seconds", name, seconds)
        for line in result.stderr.splitlines()[-15:]:
            logging.error("    %s", line)
        return False
    logging.info("DONE %s in %.0f seconds", name, seconds)
    return True


def raw_data_is_complete():
    found = len([f for f in os.listdir(RAW_DIR) if f.endswith(".json")])
    if found != EXPECTED_CITIES:
        logging.error("Quality check failed: expected %s raw files, found %s", EXPECTED_CITIES, found)
        return False
    logging.info("Quality check passed: %s raw files", found)
    return True


if __name__ == "__main__":
    logging.info("PIPELINE STARTED")
    t0 = time.time()
    for name, script in STEPS:
        if not run_step(name, script):
            logging.error("PIPELINE STOPPED. Fix the failed step and run again.")
            sys.exit(1)
        if script == "extract_airquality.py" and not raw_data_is_complete():
            logging.error("PIPELINE STOPPED. Some cities did not download.")
            sys.exit(1)
    logging.info("PIPELINE FINISHED in %.0f seconds", time.time() - t0)