"""Orchestrateur : bronze -> silver -> gold, avec journalisation.

Usage : python src/etl/run_pipeline.py
Écrit un résumé (début, fin, volumes, rejets) dans logs/pipeline_<horodatage>.log
"""

import datetime
import logging
import os
import sys

sys.path.append(os.path.dirname(__file__))
import bronze  # noqa: E402
import gold  # noqa: E402
import silver  # noqa: E402

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs")


def _setup_logging() -> str:
    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(LOG_DIR, f"pipeline_{timestamp}.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(log_path), logging.StreamHandler()],
    )
    return log_path


def run() -> None:
    log_path = _setup_logging()
    logger = logging.getLogger("run_pipeline")
    start = datetime.datetime.now()
    logger.info("=== Début du pipeline ===")

    bronze_summary = bronze.run()
    logger.info("Bronze terminé : %s", bronze_summary)

    silver_summary = silver.run()
    logger.info("Silver terminé : %s", silver_summary)

    gold_summary = gold.run()
    logger.info("Gold terminé : %s", gold_summary)

    end = datetime.datetime.now()
    logger.info("=== Fin du pipeline (durée : %s) ===", end - start)
    logger.info("Journal complet : %s", log_path)


if __name__ == "__main__":
    run()
